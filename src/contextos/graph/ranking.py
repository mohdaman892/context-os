from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone

from contextos.config import RankingConfig
from contextos.domain.nodes import TYPE_PRIOR, Node, NodeType
from contextos.tokens import TokenCounter

HISTORICAL_CUES = re.compile(
    r"\b(originally|previously|used to|history|before we|old decision|at first|what was the)\b",
    re.I,
)


@dataclass
class Candidate:
    node: Node
    semantic_similarity: float = 0.0
    path_strength: float = 0.0
    path: list[str] = field(default_factory=list)
    relations: list[str] = field(default_factory=list)
    overlap: float = 0.0
    recency: float = 0.0
    type_prior: float = 0.0
    inverse_token: float = 0.0
    temporal: float = 0.0
    superseded: bool = False
    file_overlap: bool = False
    score: float = 0.0
    token_cost: int = 0
    is_seed: bool = False


def tokenize(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9_./-]+", text.lower()) if len(t) > 2}


def file_tokens(text: str) -> set[str]:
    return {
        t
        for t in tokenize(text)
        if ("." in t and "/" in t) or t.endswith((".py", ".ts", ".js", ".go"))
    }


def recency_score(node: Node, now: datetime | None = None) -> float:
    now = now or datetime.now(timezone.utc)
    created = node.updated_at or node.created_at
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    days = max((now - created).total_seconds() / 86400.0, 0.0)
    return math.exp(-days / 45.0)


def overlap_score(query: str, node: Node) -> tuple[float, bool]:
    q = tokenize(query)
    n = tokenize(f"{node.title} {node.content}")
    if not q or not n:
        return 0.0, False
    inter = q & n
    files_q = file_tokens(query)
    files_n = file_tokens(f"{node.title} {node.content}")
    file_hit = bool(files_q & files_n) or (
        node.type == NodeType.FILE and node.title.lower() in query.lower()
    )
    return len(inter) / max(len(q), 1), file_hit


def looks_historical(query: str) -> bool:
    return bool(HISTORICAL_CUES.search(query))


def score_candidate(
    candidate: Candidate,
    config: RankingConfig,
    query: str,
    tokens: TokenCounter,
    superseded_ids: set[str],
) -> Candidate:
    candidate.token_cost = tokens.estimate(candidate.node.embed_text())
    candidate.inverse_token = 1.0 / math.log2(candidate.token_cost + 2)
    candidate.type_prior = TYPE_PRIOR.get(candidate.node.type, 0.4)
    candidate.recency = recency_score(candidate.node)
    overlap, file_hit = overlap_score(query, candidate.node)
    candidate.overlap = overlap
    candidate.file_overlap = file_hit
    candidate.superseded = candidate.node.id in superseded_ids
    historical = looks_historical(query)
    if candidate.superseded and not historical:
        candidate.temporal = -1.0
    elif not candidate.superseded and candidate.node.type.value == "decision":
        candidate.temporal = 1.0 if not historical else 0.2
    else:
        candidate.temporal = 0.0

    candidate.score = (
        config.semantic * candidate.semantic_similarity
        + config.path * candidate.path_strength
        + config.overlap * candidate.overlap
        + config.recency * candidate.recency
        + config.type_prior * candidate.type_prior
        + config.confidence * candidate.node.confidence
        + config.token * candidate.inverse_token
        + config.temporal * candidate.temporal
    )
    if candidate.is_seed:
        candidate.score += 0.04
    if candidate.node.metadata.get("heuristic"):
        candidate.score -= 0.08
    return candidate
