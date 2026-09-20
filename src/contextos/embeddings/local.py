from __future__ import annotations

from typing import Sequence

_MODEL = None


class BGEEmbeddingProvider:
    def __init__(
        self,
        model_name: str = "BAAI/bge-small-en-v1.5",
        normalize_embeddings: bool = True,
        batch_size: int = 32,
    ) -> None:
        self._model_name = model_name
        self._normalize = normalize_embeddings
        self._batch_size = batch_size
        self._dimension = 384

    @property
    def dimension(self) -> int:
        return self._dimension

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def model_version(self) -> str | None:
        return "bge-small-en-v1.5"

    @property
    def normalize(self) -> bool:
        return self._normalize

    def _model(self):
        global _MODEL
        if _MODEL is None or getattr(_MODEL, "_contextos_name", None) != self._model_name:
            from sentence_transformers import SentenceTransformer

            loaded = SentenceTransformer(self._model_name)
            loaded._contextos_name = self._model_name
            _MODEL = loaded
            self._dimension = loaded.get_sentence_embedding_dimension()
        else:
            self._dimension = _MODEL.get_sentence_embedding_dimension()
        return _MODEL

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        vectors = self._model().encode(
            list(texts),
            batch_size=self._batch_size,
            normalize_embeddings=self._normalize,
            show_progress_bar=False,
        )
        return [v.tolist() for v in vectors]

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]
