from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from contextos.domain.edges import DEFAULT_WEIGHTS

DEFAULT_CONFIG_NAME = "contextos.toml"


@dataclass
class StorageConfig:
    data_dir: str = ".contextos/data"
    database: str = "contextos.sqlite"


@dataclass
class EmbeddingConfig:
    provider: str = "sentence-transformers"
    model: str = "BAAI/bge-small-en-v1.5"
    normalize_embeddings: bool = True
    batch_size: int = 32


@dataclass
class GraphConfig:
    max_hops: int = 2
    min_path_strength: float = 0.15
    path_decay: float = 0.85
    weights: dict[str, float] = field(default_factory=lambda: dict(DEFAULT_WEIGHTS))


@dataclass
class RetrievalConfig:
    vector_top_k: int = 12
    keyword_top_k: int = 8
    candidate_limit: int = 48
    max_messages: int = 6
    max_per_conversation: int = 4
    max_selected: int = 12
    min_relative_score: float = 0.52


@dataclass
class RankingConfig:
    semantic: float = 0.32
    path: float = 0.22
    overlap: float = 0.12
    recency: float = 0.08
    type_prior: float = 0.12
    confidence: float = 0.05
    token: float = 0.04
    temporal: float = 0.15


@dataclass
class AppConfig:
    storage: StorageConfig = field(default_factory=StorageConfig)
    embedding: EmbeddingConfig = field(default_factory=EmbeddingConfig)
    graph: GraphConfig = field(default_factory=GraphConfig)
    retrieval: RetrievalConfig = field(default_factory=RetrievalConfig)
    ranking: RankingConfig = field(default_factory=RankingConfig)
    root: Path = field(default_factory=Path.cwd)

    @property
    def data_path(self) -> Path:
        path = Path(self.storage.data_dir).expanduser()
        if not path.is_absolute():
            path = self.root / path
        return path

    @property
    def db_path(self) -> Path:
        return self.data_path / self.storage.database


def _section(raw: dict[str, Any], name: str) -> dict[str, Any]:
    value = raw.get(name, {})
    return value if isinstance(value, dict) else {}


def load_config(path: Path | None = None, root: Path | None = None) -> AppConfig:
    root = root or Path.cwd()
    candidates: list[Path] = []
    if path:
        candidates.append(path)
    else:
        candidates.append(root / DEFAULT_CONFIG_NAME)
        candidates.append(Path(__file__).resolve().parents[2] / DEFAULT_CONFIG_NAME)

    data: dict[str, Any] = {}
    for candidate in candidates:
        if candidate.exists():
            with candidate.open("rb") as handle:
                data = tomllib.load(handle)
            root = candidate.parent
            break

    storage_raw = _section(data, "storage")
    embedding_raw = _section(data, "embedding")
    graph_raw = _section(data, "graph")
    retrieval_raw = _section(data, "retrieval")
    ranking_raw = _section(data, "ranking")
    weights = dict(DEFAULT_WEIGHTS)
    weights.update({str(k): float(v) for k, v in _section(graph_raw, "weights").items()})
    graph_fields = {k: v for k, v in graph_raw.items() if k != "weights"}

    cfg = AppConfig(
        storage=StorageConfig(**storage_raw) if storage_raw else StorageConfig(),
        embedding=EmbeddingConfig(**embedding_raw) if embedding_raw else EmbeddingConfig(),
        graph=GraphConfig(weights=weights, **graph_fields) if graph_fields or weights else GraphConfig(),
        retrieval=RetrievalConfig(**retrieval_raw) if retrieval_raw else RetrievalConfig(),
        ranking=RankingConfig(**ranking_raw) if ranking_raw else RankingConfig(),
        root=root,
    )
    data_dir = os.environ.get("CONTEXTOS_DATA_DIR", "").strip()
    if data_dir:
        cfg.storage.data_dir = data_dir
    return cfg
