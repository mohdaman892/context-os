from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class NodeType(str, Enum):
    CONVERSATION = "conversation"
    MESSAGE = "message"
    TASK = "task"
    PROBLEM = "problem"
    DECISION = "decision"
    CONSTRAINT = "constraint"
    SOLUTION = "solution"
    ERROR = "error"
    EXPERIMENT = "experiment"
    FILE = "file"
    FUNCTION = "function"
    TECHNOLOGY = "technology"
    ARCHITECTURE = "architecture"
    PROJECT = "project"


KNOWLEDGE_TYPES = frozenset(
    {
        NodeType.DECISION,
        NodeType.PROBLEM,
        NodeType.CONSTRAINT,
        NodeType.SOLUTION,
        NodeType.ERROR,
        NodeType.ARCHITECTURE,
        NodeType.TECHNOLOGY,
        NodeType.TASK,
    }
)

EMBEDDABLE_TYPES = frozenset(
    {
        NodeType.CONVERSATION,
        NodeType.MESSAGE,
        *KNOWLEDGE_TYPES,
    }
)

TYPE_PRIOR = {
    NodeType.DECISION: 1.0,
    NodeType.CONSTRAINT: 0.95,
    NodeType.ARCHITECTURE: 0.9,
    NodeType.ERROR: 0.88,
    NodeType.PROBLEM: 0.85,
    NodeType.TASK: 0.75,
    NodeType.FILE: 0.7,
    NodeType.TECHNOLOGY: 0.65,
    NodeType.SOLUTION: 0.8,
    NodeType.CONVERSATION: 0.55,
    NodeType.MESSAGE: 0.35,
    NodeType.PROJECT: 0.2,
    NodeType.FUNCTION: 0.6,
    NodeType.EXPERIMENT: 0.6,
}


@dataclass
class Node:
    id: str
    type: NodeType
    title: str
    content: str
    project_id: str
    source_session_id: str | None = None
    embedding_id: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    confidence: float = 1.0
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)
    validity_start: datetime | None = None
    validity_end: datetime | None = None

    def embed_text(self) -> str:
        title = self.title.strip()
        content = self.content.strip()
        if title and content:
            if content.startswith(title):
                return content
            return f"{title}\n{content}"
        return title or content
