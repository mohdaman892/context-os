from __future__ import annotations

import hashlib
import re
from typing import Sequence

from contextos.embeddings.similarity import as_unit_vector
from contextos.storage.repositories.embeddings import EmbeddingRepository

_WS = re.compile(r"\s+")


def normalize_text(text: str) -> str:
    return _WS.sub(" ", text.strip())


def content_hash(text: str) -> str:
    return hashlib.sha256(normalize_text(text).encode("utf-8")).hexdigest()


class CachedEmbedder:
    def __init__(self, provider, repository: EmbeddingRepository) -> None:
        self.provider = provider
        self.repository = repository

    def embed_texts(self, texts: Sequence[str]) -> list[list[float]]:
        hashes = [content_hash(text) for text in texts]
        results: list[list[float] | None] = [None] * len(texts)
        missing_idx: list[int] = []
        for i, digest in enumerate(hashes):
            cached = self.repository.get_cached(
                digest,
                self.provider.model_name,
                self.provider.dimension,
                self.provider.normalize,
            )
            if cached is not None:
                results[i] = cached.tolist()
            else:
                missing_idx.append(i)

        if missing_idx:
            batch = [normalize_text(texts[i]) for i in missing_idx]
            encoded = self.provider.embed_documents(batch)
            for idx, vector in zip(missing_idx, encoded, strict=True):
                arr = as_unit_vector(vector) if self.provider.normalize else vector
                results[idx] = list(map(float, arr))
                self.repository.put_cache(
                    hashes[idx],
                    self.provider.model_name,
                    self.provider.dimension,
                    self.provider.normalize,
                    arr,
                )
        return [item or [] for item in results]

    def embed_query(self, text: str) -> list[float]:
        return self.embed_texts([text])[0]
