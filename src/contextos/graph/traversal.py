from __future__ import annotations

from collections import deque

from contextos.graph.graph import ContinuityGraph, ExpansionResult, PathState


def expand(
    graph: ContinuityGraph,
    seed_ids: list[str],
    max_hops: int = 2,
    min_path_strength: float = 0.15,
    path_decay: float = 0.85,
) -> ExpansionResult:
    result = ExpansionResult()
    queue: deque[tuple[str, float, list[str], list[str], int]] = deque()

    for seed in seed_ids:
        result.reached[seed] = PathState(node_id=seed, strength=1.0, path=[seed], relations=[])
        queue.append((seed, 1.0, [seed], [], 0))

    while queue:
        node_id, strength, path, relations, hops = queue.popleft()
        if hops >= max_hops:
            continue
        for edge, other in graph.neighbors(node_id):
            weight = graph.edge_weight(edge)
            next_strength = strength * weight * path_decay
            if next_strength < min_path_strength:
                continue
            if other in path:
                continue
            existing = result.reached.get(other)
            next_path = path + [other]
            next_rel = relations + [edge.relationship_type.value]
            if existing is None or next_strength > existing.strength:
                result.reached[other] = PathState(
                    node_id=other,
                    strength=next_strength,
                    path=next_path,
                    relations=next_rel,
                )
                queue.append((other, next_strength, next_path, next_rel, hops + 1))
    return result
