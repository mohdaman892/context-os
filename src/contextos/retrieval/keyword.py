from __future__ import annotations

from contextos.storage.repositories.graph import GraphRepository


class KeywordRetriever:
    def __init__(self, graph: GraphRepository) -> None:
        self.graph = graph

    def seed_ids(self, query: str, project_id: str, top_k: int) -> list[str]:
        return self.graph.keyword_search(query, project_id, top_k)
