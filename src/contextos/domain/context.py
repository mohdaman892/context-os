from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from contextos.domain.edges import Edge
from contextos.domain.nodes import Node


@dataclass
class TraceEntry:
    node_id: str
    score: float
    semantic_similarity: float
    path_strength: float
    path: list[str]
    relations: list[str]
    same_project: bool
    superseded: bool
    file_overlap: bool
    token_cost: int
    reason: str
    features: dict[str, Any] = field(default_factory=dict)


@dataclass
class RetrievalTrace:
    strategy: str
    seed_ids: list[str]
    candidates_considered: int
    embedding_model: str
    entries: list[TraceEntry] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "strategy": self.strategy,
            "seed_ids": self.seed_ids,
            "candidates_considered": self.candidates_considered,
            "embedding_model": self.embedding_model,
            "entries": [
                {
                    "node_id": e.node_id,
                    "score": e.score,
                    "semantic_similarity": e.semantic_similarity,
                    "path_strength": e.path_strength,
                    "path": e.path,
                    "relations": e.relations,
                    "same_project": e.same_project,
                    "superseded": e.superseded,
                    "file_overlap": e.file_overlap,
                    "token_cost": e.token_cost,
                    "reason": e.reason,
                    "features": e.features,
                }
                for e in self.entries
            ],
        }


@dataclass
class ContextPackage:
    query: str
    selected_nodes: list[Node]
    selected_edges: list[Edge]
    context_text: str
    estimated_tokens: int
    retrieval_trace: RetrievalTrace
    project_id: str = ""
    strategy: str = ""
