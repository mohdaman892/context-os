from __future__ import annotations

import hashlib
from typing import Sequence

import numpy as np

from contextos.embeddings.similarity import as_unit_vector


class HashEmbeddingProvider:
    """Deterministic local embeddings for tests. Not used in the BGE experiment path."""

    def __init__(self, dimension: int = 64, normalize_embeddings: bool = True) -> None:
        self._dimension = dimension
        self._normalize = normalize_embeddings

    @property
    def dimension(self) -> int:
        return self._dimension

    @property
    def model_name(self) -> str:
        return "hash-v1"

    @property
    def model_version(self) -> str | None:
        return "1"

    @property
    def normalize(self) -> bool:
        return self._normalize

    def _embed_one(self, text: str) -> list[float]:
        tokens = text.lower().split()
        vec = np.zeros(self._dimension, dtype=np.float32)
        if not tokens:
            return vec.tolist()
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:2], "little") % self._dimension
            sign = 1.0 if digest[2] % 2 == 0 else -1.0
            vec[idx] += sign
        if self._normalize:
            vec = as_unit_vector(vec)
        return vec.tolist()

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [self._embed_one(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed_one(text)
