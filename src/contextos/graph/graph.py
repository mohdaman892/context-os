from __future__ import annotations

from dataclasses import dataclass, field

from contextos.domain.edges import Edge
from contextos.domain.nodes import Node, NodeType
from contextos.storage.repositories.graph import GraphRepository


@dataclass
class PathState:
    node_id: str
    strength: float
    path: list[str]
    relations: list[str]


@dataclass
class ExpansionResult:
    reached: dict[str, PathState] = field(default_factory=dict)


class ContinuityGraph:
    def __init__(self, repo: GraphRepository, weights: dict[str, float] | None = None) -> None:
        self.repo = repo
        self.weights = weights or {}

    def add_node(self, node: Node) -> None:
        self.repo.upsert_node(node)

    def add_edge(self, edge: Edge) -> None:
        self.repo.upsert_edge(edge)

    def get_node(self, node_id: str) -> Node | None:
        return self.repo.get_node(node_id)

    def neighbors(self, node_id: str) -> list[tuple[Edge, str]]:
        node = self.repo.get_node(node_id)
        if node and node.type == NodeType.PROJECT:
            return []
        result = []
        for edge, other in self.repo.neighbors(node_id):
            other_node = self.repo.get_node(other)
            if other_node and other_node.type == NodeType.PROJECT:
                continue
            result.append((edge, other))
        return result

    def edge_weight(self, edge: Edge) -> float:
        configured = self.weights.get(edge.relationship_type.value)
        return float(configured if configured is not None else edge.weight)
