from __future__ import annotations

from pathlib import Path

from contextos.config import AppConfig, load_config
from contextos.embeddings.cache import CachedEmbedder
from contextos.embeddings.factory import build_provider
from contextos.ingestion.conversation import ConversationIngestion
from contextos.retrieval.engine import retrieve_context
from contextos.sessions.manager import SessionManager
from contextos.storage.database import Database
from contextos.storage.repositories.embeddings import EmbeddingRepository
from contextos.storage.repositories.graph import GraphRepository
from contextos.storage.repositories.sessions import SessionRepository
from contextos.storage.repositories.telemetry import TelemetryRepository


class ContextOS:
    def __init__(self, config: AppConfig | None = None, provider=None) -> None:
        self.config = config or load_config()
        self.config.data_path.mkdir(parents=True, exist_ok=True)
        self.db = Database(self.config.db_path)
        self.graph_repo = GraphRepository(self.db)
        self.embed_repo = EmbeddingRepository(self.db)
        self.telemetry = TelemetryRepository(self.db)
        self.sessions = SessionManager(SessionRepository(self.db))
        self.provider = provider or build_provider(self.config.embedding)
        self.embedder = CachedEmbedder(self.provider, self.embed_repo)
        self.ingestion = ConversationIngestion(self)

    def ingest(self, path: str | Path, *, workspace_only: bool = False) -> str:
        return self.ingestion.ingest_file(Path(path), workspace_only=workspace_only)

    def ingest_messages(
        self,
        messages: list[dict],
        project_id: str | None = None,
        session_id: str | None = None,
        objective: str | None = None,
    ) -> dict:
        return self.ingestion.ingest_messages(
            messages,
            project_id=project_id,
            session_id=session_id,
            objective=objective,
        )

    def retrieve(
        self,
        query: str,
        project_id: str,
        token_budget: int = 3000,
        strategy: str = "experiment_e",
    ):
        return retrieve_context(self, query, project_id, token_budget, strategy)

    def close(self) -> None:
        self.db.close()
