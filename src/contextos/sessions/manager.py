from contextos.storage.repositories.sessions import SessionRepository


class SessionManager:
    def __init__(self, repo: SessionRepository) -> None:
        self.repo = repo

    def upsert(self, session) -> None:
        self.repo.upsert(session)

    def get(self, session_id: str):
        return self.repo.get(session_id)

    def list(self, project_id: str | None = None):
        return self.repo.list_all(project_id)
