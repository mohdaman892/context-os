from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

import numpy as np

from contextos.storage.database import Database, iso


@dataclass
class StoredEmbedding:
    id: str
    node_id: str | None
    model_name: str
    model_version: str | None
    dimension: int
    normalized: bool
    content_hash: str
    vector: np.ndarray
    created_at: datetime


class EmbeddingRepository:
    def __init__(self, db: Database) -> None:
        self.db = db

    def get_cached(
        self,
        content_hash: str,
        model_name: str,
        dimension: int,
        normalized: bool,
    ) -> np.ndarray | None:
        row = self.db.conn.execute(
            """
            SELECT vector FROM embedding_cache
            WHERE content_hash = ? AND model_name = ? AND dimension = ? AND normalized = ?
            """,
            (content_hash, model_name, dimension, int(normalized)),
        ).fetchone()
        if not row:
            return None
        return np.frombuffer(row["vector"], dtype=np.float32).copy()

    def put_cache(
        self,
        content_hash: str,
        model_name: str,
        dimension: int,
        normalized: bool,
        vector: np.ndarray,
    ) -> None:
        blob = np.asarray(vector, dtype=np.float32).tobytes()
        self.db.conn.execute(
            """
            INSERT INTO embedding_cache (
                content_hash, model_name, dimension, normalized, vector, created_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(content_hash, model_name, dimension, normalized) DO UPDATE SET
                vector = excluded.vector
            """,
            (
                content_hash,
                model_name,
                dimension,
                int(normalized),
                blob,
                iso(datetime.now(timezone.utc)),
            ),
        )
        self.db.conn.commit()

    def save_for_node(
        self,
        node_id: str,
        model_name: str,
        model_version: str | None,
        dimension: int,
        normalized: bool,
        content_hash: str,
        vector: np.ndarray,
    ) -> str:
        embedding_id = f"emb:{node_id}"
        blob = np.asarray(vector, dtype=np.float32).tobytes()
        self.db.conn.execute(
            """
            INSERT INTO embeddings (
                id, node_id, model_name, model_version, dimension, normalized,
                content_hash, vector, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                model_name = excluded.model_name,
                model_version = excluded.model_version,
                dimension = excluded.dimension,
                normalized = excluded.normalized,
                content_hash = excluded.content_hash,
                vector = excluded.vector
            """,
            (
                embedding_id,
                node_id,
                model_name,
                model_version,
                dimension,
                int(normalized),
                content_hash,
                blob,
                iso(datetime.now(timezone.utc)),
            ),
        )
        self.db.conn.commit()
        return embedding_id

    def load_project_vectors(
        self, project_id: str
    ) -> dict[str, np.ndarray]:
        rows = self.db.conn.execute(
            """
            SELECT e.node_id, e.vector FROM embeddings e
            JOIN nodes n ON n.id = e.node_id
            WHERE n.project_id = ?
            """,
            (project_id,),
        ).fetchall()
        result: dict[str, np.ndarray] = {}
        for row in rows:
            if row["node_id"]:
                result[row["node_id"]] = np.frombuffer(row["vector"], dtype=np.float32).copy()
        return result

    def model_info(self) -> dict[str, str | int | None]:
        row = self.db.conn.execute(
            "SELECT model_name, model_version, dimension, normalized FROM embeddings LIMIT 1"
        ).fetchone()
        if not row:
            return {}
        return {
            "model_name": row["model_name"],
            "model_version": row["model_version"],
            "dimension": row["dimension"],
            "normalized": bool(row["normalized"]),
        }
