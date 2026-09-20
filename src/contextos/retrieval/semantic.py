from __future__ import annotations

from contextos.embeddings.similarity import similarity
from contextos.storage.repositories.embeddings import EmbeddingRepository


class SemanticRetriever:
    def __init__(self, embeddings: EmbeddingRepository) -> None:
        self.embeddings = embeddings

    def seed_ids(
        self,
        project_id: str,
        query_vector: list[float],
        top_k: int,
    ) -> list[tuple[str, float]]:
        store = self.embeddings.load_project_vectors(project_id)
        scored = [
            (node_id, similarity(query_vector, vector))
            for node_id, vector in store.items()
        ]
        scored.sort(key=lambda item: item[1], reverse=True)
        return scored[:top_k]
