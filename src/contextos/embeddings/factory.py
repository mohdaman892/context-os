from __future__ import annotations

from contextos.config import EmbeddingConfig
from contextos.embeddings.hash import HashEmbeddingProvider
from contextos.embeddings.local import BGEEmbeddingProvider


def build_provider(config: EmbeddingConfig):
    if config.provider in {"hash", "test"}:
        return HashEmbeddingProvider(normalize_embeddings=config.normalize_embeddings)
    return BGEEmbeddingProvider(
        model_name=config.model,
        normalize_embeddings=config.normalize_embeddings,
        batch_size=config.batch_size,
    )
