from __future__ import annotations

from contextos.domain.sessions import Session, SessionStatus
from contextos.storage.database import Database, iso, parse_dt


class SessionRepository:
    def __init__(self, db: Database) -> None:
        self.db = db

    def upsert(self, session: Session) -> None:
        self.db.conn.execute(
            """
            INSERT INTO sessions (id, project_id, objective, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                project_id = excluded.project_id,
                objective = excluded.objective,
                status = excluded.status,
                updated_at = excluded.updated_at
            """,
            (
                session.id,
                session.project_id,
                session.objective,
                session.status.value,
                iso(session.created_at),
                iso(session.updated_at),
            ),
        )
        self.db.conn.commit()

    def get(self, session_id: str) -> Session | None:
        row = self.db.conn.execute(
            "SELECT * FROM sessions WHERE id = ?", (session_id,)
        ).fetchone()
        return self._from_row(row) if row else None

    def list_all(self, project_id: str | None = None) -> list[Session]:
        if project_id:
            rows = self.db.conn.execute(
                "SELECT * FROM sessions WHERE project_id = ? ORDER BY created_at",
                (project_id,),
            ).fetchall()
        else:
            rows = self.db.conn.execute(
                "SELECT * FROM sessions ORDER BY created_at"
            ).fetchall()
        return [self._from_row(row) for row in rows]

    def _from_row(self, row) -> Session:
        return Session(
            id=row["id"],
            project_id=row["project_id"],
            objective=row["objective"] or "",
            status=SessionStatus(row["status"]),
            created_at=parse_dt(row["created_at"]),
            updated_at=parse_dt(row["updated_at"]),
        )
