from __future__ import annotations

import time

from contextos.domain.context import ContextPackage, RetrievalTrace, TraceEntry
from contextos.domain.edges import RelationshipType
from contextos.domain.nodes import NodeType
from contextos.embeddings.similarity import similarity
from contextos.graph.graph import ContinuityGraph, PathState
from contextos.graph.ranking import Candidate, score_candidate
from contextos.graph.traversal import expand
from contextos.retrieval.context_packer import pack_candidates, render_context
from contextos.retrieval.keyword import KeywordRetriever
from contextos.retrieval.semantic import SemanticRetriever
from contextos.retrieval.strategies import resolve_strategy
from contextos.tokens import TokenCounter


def _reason(candidate: Candidate) -> str:
    bits = []
    bits.append(f"semantic similarity: {candidate.semantic_similarity:.2f}")
    if candidate.path_strength:
        bits.append(f"path strength: {candidate.path_strength:.2f}")
    if candidate.path:
        bits.append(f"path: {' -> '.join(candidate.path)}")
    if candidate.relations:
        bits.append("relations: " + ", ".join(candidate.relations))
    bits.append(f"same project: {True}")
    if candidate.file_overlap:
        bits.append("file overlap: true")
    if candidate.superseded:
        bits.append("superseded: true")
    bits.append(f"node type: {candidate.node.type.value}")
    bits.append(f"token cost: {candidate.token_cost}")
    return "; ".join(bits)


def retrieve_context(
    app,
    query: str,
    project_id: str,
    token_budget: int,
    strategy: str = "experiment_e",
) -> ContextPackage:
    started = time.perf_counter()
    flags = resolve_strategy(strategy)
    tokens = TokenCounter()
    graph_repo = app.graph_repo
    embed_repo = app.embed_repo
    config = app.config

    nodes_by_id = {n.id: n for n in graph_repo.list_nodes(project_id)}
    edges = graph_repo.list_edges(project_id)
    superseded = {
        e.target_node_id
        for e in edges
        if e.relationship_type == RelationshipType.SUPERSEDES
    }

    seed_scores: dict[str, float] = {}
    query_vector: list[float] = []
    if flags.use_vector:
        query_vector = app.embedder.embed_query(query)
        for node_id, sim in SemanticRetriever(embed_repo).seed_ids(
            project_id, query_vector, config.retrieval.vector_top_k
        ):
            seed_scores[node_id] = max(seed_scores.get(node_id, 0.0), sim)
    if flags.use_keyword:
        for node_id in KeywordRetriever(graph_repo).seed_ids(
            query, project_id, config.retrieval.keyword_top_k
        ):
            seed_scores.setdefault(node_id, 0.25)

    seed_ids = list(seed_scores.keys())
    reached = {}
    if flags.use_graph and seed_ids:
        graph = ContinuityGraph(graph_repo, config.graph.weights)
        expansion = expand(
            graph,
            seed_ids,
            max_hops=config.graph.max_hops,
            min_path_strength=config.graph.min_path_strength,
            path_decay=config.graph.path_decay,
        )
        reached = expansion.reached
    else:
        reached = {
            sid: PathState(node_id=sid, strength=1.0 if sid in seed_scores else 0.0, path=[sid], relations=[])
            for sid in seed_ids
        }

    vectors = embed_repo.load_project_vectors(project_id)
    ranking = config.ranking
    if not flags.use_temporal:
        ranking = type(ranking)(
            semantic=ranking.semantic,
            path=ranking.path,
            overlap=ranking.overlap,
            recency=ranking.recency,
            type_prior=ranking.type_prior,
            confidence=ranking.confidence,
            token=ranking.token,
            temporal=0.0,
        )

    candidates: list[Candidate] = []
    for node_id, state in reached.items():
        node = nodes_by_id.get(node_id)
        if node is None or node.type == NodeType.PROJECT:
            continue
        sem = 0.0
        if query_vector and node_id in vectors:
            sem = similarity(query_vector, vectors[node_id])
        elif node_id in seed_scores:
            sem = seed_scores[node_id]
        cand = Candidate(
            node=node,
            semantic_similarity=sem,
            path_strength=state.strength if flags.use_graph else (1.0 if node_id in seed_scores else 0.0),
            path=state.path,
            relations=state.relations,
            is_seed=node_id in seed_scores,
        )
        score_candidate(cand, ranking, query, tokens, superseded)
        candidates.append(cand)

    candidates.sort(key=lambda c: c.score, reverse=True)
    candidates = candidates[: config.retrieval.candidate_limit]
    packed = pack_candidates(
        candidates,
        token_budget,
        config.retrieval,
        tokens,
        token_aware=flags.token_aware,
    )

    selected_ids = {c.node.id for c in packed.selected}
    selected_edges = [
        edge
        for edge in edges
        if edge.source_node_id in selected_ids and edge.target_node_id in selected_ids
    ]
    context_text = render_context(query, packed.selected)
    estimated = tokens.estimate(context_text)

    entries = [
        TraceEntry(
            node_id=c.node.id,
            score=c.score,
            semantic_similarity=c.semantic_similarity,
            path_strength=c.path_strength,
            path=c.path,
            relations=c.relations,
            same_project=True,
            superseded=c.superseded,
            file_overlap=c.file_overlap,
            token_cost=c.token_cost,
            reason=_reason(c),
            features={
                "overlap": c.overlap,
                "recency": c.recency,
                "type_prior": c.type_prior,
                "temporal": c.temporal,
            },
        )
        for c in packed.selected
    ]
    model_name = getattr(app.provider, "model_name", "unknown")
    trace = RetrievalTrace(
        strategy=flags.name,
        seed_ids=seed_ids,
        candidates_considered=len(candidates),
        embedding_model=model_name,
        entries=entries,
    )
    package = ContextPackage(
        query=query,
        selected_nodes=[c.node for c in packed.selected],
        selected_edges=selected_edges,
        context_text=context_text,
        estimated_tokens=estimated,
        retrieval_trace=trace,
        project_id=project_id,
        strategy=flags.name,
    )
    latency_ms = (time.perf_counter() - started) * 1000
    app.telemetry.record(
        query=query,
        project_id=project_id,
        strategy=flags.name,
        token_budget=token_budget,
        estimated_tokens=estimated,
        latency_ms=latency_ms,
        node_count=len(package.selected_nodes),
        embedding_model=model_name,
        trace=trace.to_dict(),
    )
    return package
