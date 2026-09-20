from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Strategy:
    name: str
    use_vector: bool
    use_keyword: bool
    use_graph: bool
    use_temporal: bool
    token_aware: bool


STRATEGIES: dict[str, Strategy] = {
    "a": Strategy("a", True, False, False, False, False),
    "vector": Strategy("a", True, False, False, False, False),
    "b": Strategy("b", False, True, False, False, False),
    "keyword": Strategy("b", False, True, False, False, False),
    "c": Strategy("c", True, True, True, False, False),
    "vector_graph": Strategy("c", True, True, True, False, False),
    "d": Strategy("d", True, True, True, True, False),
    "temporal": Strategy("d", True, True, True, True, False),
    "e": Strategy("e", True, True, True, True, True),
    "experiment_e": Strategy("e", True, True, True, True, True),
}


def resolve_strategy(name: str) -> Strategy:
    key = name.lower().strip()
    if key not in STRATEGIES:
        raise ValueError(f"Unknown strategy {name!r}. Choose one of: {', '.join(sorted(set(s.name for s in STRATEGIES.values())))}")
    return STRATEGIES[key]
