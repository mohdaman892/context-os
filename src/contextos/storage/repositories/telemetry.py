from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from contextos.storage.database import Database, iso


class TelemetryRepository:
    def __init__(self, db: Database) -> None:
        self.db = db

    def record(
        self,
        query: str,
        project_id: str,
        strategy: str,
        token_budget: int,
        estimated_tokens: int,
        latency_ms: float,
        node_count: int,
        embedding_model: str,
        trace: dict[str, Any],
    ) -> str:
        run_id = str(uuid4())
        self.db.conn.execute(
            """
            INSERT INTO retrieval_runs (
                id, query, project_id, strategy, token_budget, estimated_tokens,
                latency_ms, node_count, embedding_model, trace_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                query,
                project_id,
                strategy,
                token_budget,
                estimated_tokens,
                latency_ms,
                node_count,
                embedding_model,
                json.dumps(trace),
                iso(datetime.now(timezone.utc)),
            ),
        )
        self.db.conn.commit()
        return run_id

    def count(self) -> int:
        return self.db.conn.execute("SELECT COUNT(*) AS c FROM retrieval_runs").fetchone()["c"]
