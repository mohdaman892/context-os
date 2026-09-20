from contextos.domain.edges import Edge, RelationshipType
from contextos.domain.nodes import Node, NodeType
from contextos.graph.graph import ContinuityGraph
from contextos.graph.traversal import expand


def test_weighted_expansion_prefers_strong_edges(app):
    graph = ContinuityGraph(app.graph_repo, {"references": 0.95, "belongs_to": 0.25})
    project = Node(id="p", type=NodeType.PROJECT, title="p", content="p", project_id="p")
    seed = Node(id="seed", type=NodeType.CONVERSATION, title="seed", content="retry", project_id="p")
    strong = Node(id="strong", type=NodeType.DECISION, title="d", content="retry policy", project_id="p")
    weak = Node(id="weak", type=NodeType.PROJECT, title="proj", content="proj", project_id="p")
    for node in (project, seed, strong, weak):
        graph.add_node(node)
    graph.add_edge(
        Edge(
            id="e1",
            source_node_id="seed",
            target_node_id="strong",
            relationship_type=RelationshipType.REFERENCES,
            weight=0.95,
        )
    )
    graph.add_edge(
        Edge(
            id="e2",
            source_node_id="seed",
            target_node_id="weak",
            relationship_type=RelationshipType.BELONGS_TO,
            weight=0.25,
        )
    )
    result = expand(graph, ["seed"], max_hops=1, min_path_strength=0.15, path_decay=0.85)
    assert "strong" in result.reached
    weak_strength = result.reached["weak"].strength if "weak" in result.reached else 0.0
    assert result.reached["strong"].strength > weak_strength
