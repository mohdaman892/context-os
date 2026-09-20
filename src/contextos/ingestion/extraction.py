from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from contextos.domain.edges import Edge, RelationshipType
from contextos.domain.nodes import Node, NodeType
from contextos.domain.sessions import Session, SessionStatus
from contextos.security import safe_id

FILE_RE = re.compile(r"\b[\w./-]+\.(py|ts|tsx|js|jsx|go|rs|java|sql)\b")
ERROR_RE = re.compile(r"\b[A-Z][A-Za-z0-9]+(?:Error|Exception|Timeout)\b")
DECISION_RE = re.compile(
    r"(?:we (?:decided|will use|should use)|decision:|use .+ instead of)",
    re.I,
)
CONSTRAINT_RE = re.compile(r"(?:constraint:|must not|cannot |do not )", re.I)

TECH_LEXICON = {
    "redis": "Redis",
    "jwt": "JWT",
    "postgres": "PostgreSQL",
    "postgresql": "PostgreSQL",
    "sqlite": "SQLite",
    "fastapi": "FastAPI",
    "middleware": "middleware",
}


@dataclass
class ExtractedGraph:
    nodes: list[Node]
    edges: list[tuple[str, str, RelationshipType]]


def conversation_id(session_id: str) -> str:
    return f"conversation:{session_id}"


def message_id(session_id: str, index: int) -> str:
    return f"message:{session_id}:{index}"


def project_node_id(project_id: str) -> str:
    return f"project:{project_id}"


def edge_id(source: str, rel: RelationshipType, target: str) -> str:
    return f"edge:{source}:{rel.value}:{target}"


def extract_from_messages(
    session_id: str,
    project_id: str,
    messages: list[dict],
    conversation_node_id: str,
    index_offset: int = 0,
) -> ExtractedGraph:
    nodes: list[Node] = []
    edges: list[tuple[str, str, RelationshipType]] = []
    seen: set[str] = set()
    blob = "\n".join(m.get("content", "") for m in messages)

    for match in FILE_RE.finditer(blob):
        path = match.group(0)
        node_id = f"file:{project_id}:{path}"
        if node_id not in seen:
            seen.add(node_id)
            nodes.append(
                Node(
                    id=node_id,
                    type=NodeType.FILE,
                    title=path,
                    content=f"File referenced in engineering conversations: {path}",
                    project_id=project_id,
                    source_session_id=session_id,
                    confidence=0.7,
                )
            )
        edges.append((conversation_node_id, node_id, RelationshipType.MODIFIES))

    for match in ERROR_RE.finditer(blob):
        name = match.group(0)
        node_id = f"error:{project_id}:{name}"
        if node_id not in seen:
            seen.add(node_id)
            nodes.append(
                Node(
                    id=node_id,
                    type=NodeType.ERROR,
                    title=name,
                    content=f"Encountered error {name}",
                    project_id=project_id,
                    source_session_id=session_id,
                    confidence=0.65,
                )
            )
        edges.append((conversation_node_id, node_id, RelationshipType.ENCOUNTERS))

    lower = blob.lower()
    for key, label in TECH_LEXICON.items():
        if key in lower:
            node_id = f"tech:{project_id}:{key}"
            if node_id not in seen:
                seen.add(node_id)
                nodes.append(
                    Node(
                        id=node_id,
                        type=NodeType.TECHNOLOGY,
                        title=label,
                        content=f"Technology mentioned: {label}",
                        project_id=project_id,
                        source_session_id=session_id,
                        confidence=0.6,
                    )
                )
            edges.append((conversation_node_id, node_id, RelationshipType.DISCUSSES))

    for i, message in enumerate(messages):
        index = i + index_offset
        content = message.get("content", "")
        if DECISION_RE.search(content):
            node_id = f"decision:{session_id}:{index}"
            nodes.append(
                Node(
                    id=node_id,
                    type=NodeType.DECISION,
                    title=content.strip().split("\n")[0][:80],
                    content=content.strip(),
                    project_id=project_id,
                    source_session_id=session_id,
                    confidence=0.55,
                    metadata={"heuristic": True},
                )
            )
            edges.append((conversation_node_id, node_id, RelationshipType.PRODUCES))
        if CONSTRAINT_RE.search(content):
            node_id = f"constraint:{session_id}:{index}"
            nodes.append(
                Node(
                    id=node_id,
                    type=NodeType.CONSTRAINT,
                    title=content.strip().split("\n")[0][:80],
                    content=content.strip(),
                    project_id=project_id,
                    source_session_id=session_id,
                    confidence=0.5,
                    metadata={"heuristic": True},
                )
            )
            edges.append((conversation_node_id, node_id, RelationshipType.PRODUCES))

    return ExtractedGraph(nodes=nodes, edges=edges)


def load_conversation_json(path: Path) -> dict:
    with path.open() as handle:
        return json.load(handle)


def session_from_payload(payload: dict) -> Session:
    return Session(
        id=safe_id(str(payload.get("session_id") or ""), "session_id"),
        project_id=safe_id(
            str(payload.get("project") or payload.get("project_id") or ""),
            "project_id",
        ),
        objective=payload.get("objective") or "",
        status=SessionStatus.CLOSED,
    )
