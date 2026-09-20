from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from contextos.domain.nodes import utcnow


class SessionStatus(str, Enum):
    ACTIVE = "active"
    CLOSED = "closed"


@dataclass
class Session:
    id: str
    project_id: str
    objective: str = ""
    status: SessionStatus = SessionStatus.CLOSED
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)
