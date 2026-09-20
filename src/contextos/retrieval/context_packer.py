from __future__ import annotations

from dataclasses import dataclass

from contextos.config import RetrievalConfig
from contextos.domain.nodes import NodeType
from contextos.graph.ranking import Candidate
from contextos.tokens import TokenCounter


@dataclass
class PackedContext:
    selected: list[Candidate]
    estimated_tokens: int


def pack_candidates(
    candidates: list[Candidate],
    token_budget: int,
    config: RetrievalConfig,
    tokens: TokenCounter,
    token_aware: bool,
) -> PackedContext:
    ordered = sorted(candidates, key=lambda c: c.score, reverse=True)
    if not ordered:
        return PackedContext(selected=[], estimated_tokens=0)
    best = ordered[0].score or 1e-6
    floor = best * getattr(config, "min_relative_score", 0.52)
    ordered = [c for c in ordered if c.score >= floor or c.is_seed]
    max_selected = getattr(config, "max_selected", 12)

    if not token_aware:
        selected = []
        used = 0
        for cand in ordered[:max_selected]:
            cost = cand.token_cost or tokens.estimate(cand.node.embed_text())
            if used + cost > token_budget and selected:
                break
            selected.append(cand)
            used += cost
        return PackedContext(selected=selected, estimated_tokens=used)

    selected: list[Candidate] = []
    used = 0
    messages = 0
    per_conversation: dict[str, int] = {}

    for cand in ordered:
        if len(selected) >= max_selected:
            break
        node = cand.node
        cost = cand.token_cost or tokens.estimate(node.embed_text())
        if used + cost > token_budget and selected:
            continue
        if node.type == NodeType.MESSAGE:
            if messages >= config.max_messages:
                continue
        session = node.source_session_id or ""
        if session and node.type in {NodeType.MESSAGE, NodeType.CONVERSATION}:
            if per_conversation.get(session, 0) >= config.max_per_conversation:
                continue
        selected.append(cand)
        used += cost
        if node.type == NodeType.MESSAGE:
            messages += 1
        if session:
            per_conversation[session] = per_conversation.get(session, 0) + 1
        if used >= token_budget:
            break
    return PackedContext(selected=selected, estimated_tokens=used)


def render_context(query: str, selected: list[Candidate]) -> str:
    lines = [
        "# Engineering Continuity Context",
        f"Query: {query}",
        "",
        "Use this compact memory instead of prior conversation transcripts.",
        "",
    ]
    for cand in selected:
        node = cand.node
        lines.append(f"## {node.type.value}: {node.title}")
        lines.append(f"id: {node.id}")
        if node.source_session_id:
            lines.append(f"source_session: {node.source_session_id}")
        lines.append(node.content.strip())
        lines.append("")
    return "\n".join(lines).strip() + "\n"
