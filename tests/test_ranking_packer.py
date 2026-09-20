from contextos.config import RankingConfig, RetrievalConfig
from contextos.domain.nodes import Node, NodeType
from contextos.graph.ranking import Candidate, score_candidate
from contextos.retrieval.context_packer import pack_candidates
from contextos.tokens import TokenCounter


def test_superseded_decision_is_penalized_for_current_queries():
    current = Node(id="new", type=NodeType.DECISION, title="use internal cache", content="internal", project_id="p")
    old = Node(id="old", type=NodeType.DECISION, title="use redis", content="redis", project_id="p")
    tokens = TokenCounter()
    cfg = RankingConfig()
    a = score_candidate(Candidate(node=current, semantic_similarity=0.8, path_strength=0.7), cfg, "fix retry", tokens, {"old"})
    b = score_candidate(Candidate(node=old, semantic_similarity=0.8, path_strength=0.7), cfg, "fix retry", tokens, {"old"})
    assert a.score > b.score
    assert b.superseded


def test_packer_respects_budget():
    nodes = [
        Candidate(
            node=Node(
                id=f"n{i}",
                type=NodeType.DECISION,
                title="x" * 20,
                content="y" * 80,
                project_id="p",
            ),
            score=1.0 - i * 0.01,
            token_cost=50,
        )
        for i in range(10)
    ]
    packed = pack_candidates(nodes, token_budget=120, config=RetrievalConfig(), tokens=TokenCounter(), token_aware=True)
    assert packed.estimated_tokens <= 120
    assert 1 <= len(packed.selected) <= 3
