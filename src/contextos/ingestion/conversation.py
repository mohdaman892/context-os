from __future__ import annotations

import json
from pathlib import Path

from contextos.domain.edges import Edge, RelationshipType
from contextos.domain.nodes import EMBEDDABLE_TYPES, KNOWLEDGE_TYPES, Node, NodeType
from contextos.domain.sessions import Session, SessionStatus
from contextos.identity import (
    default_session_id,
    new_messages,
    normalize_message,
    resolve_project_id,
)
from contextos.security import (
    assert_under_data_dir,
    resolve_ingest_file,
    safe_id,
)
from contextos.embeddings.cache import content_hash, normalize_text
from contextos.ingestion.extraction import (
    conversation_id,
    edge_id,
    extract_from_messages,
    load_conversation_json,
    message_id,
    project_node_id,
    session_from_payload,
)


class ConversationIngestion:
    def __init__(self, app) -> None:
        self.app = app

    def ingest_file(self, path: Path, *, workspace_only: bool = False) -> str:
        safe_path = resolve_ingest_file(
            path,
            config_root=self.app.config.root,
            data_path=self.app.config.data_path,
            workspace_only=workspace_only,
        )
        payload = load_conversation_json(safe_path)
        return self.ingest_payload(payload)

    def ingest_payload(self, payload: dict) -> str:
        session = session_from_payload(payload)
        messages = [normalize_message(m) for m in (payload.get("messages") or [])]
        payload = {**payload, "messages": messages}
        self._commit_payload(payload, session, messages, start_index=0)
        return session.id

    def ingest_messages(
        self,
        messages: list[dict],
        project_id: str | None = None,
        session_id: str | None = None,
        objective: str | None = None,
    ) -> dict:
        project_id = resolve_project_id(project_id)
        session_id = (
            safe_id(session_id, "session_id")
            if session_id and session_id.strip()
            else default_session_id(project_id)
        )
        path = self._raw_path(project_id, session_id)
        if path.exists():
            payload = json.loads(path.read_text())
        else:
            payload = {
                "session_id": session_id,
                "project": project_id,
                "objective": objective or "",
                "messages": [],
            }
        if objective:
            payload["objective"] = objective
        payload["session_id"] = session_id
        payload["project"] = project_id
        existing = [normalize_message(m) for m in (payload.get("messages") or [])]
        added = new_messages(existing, messages)
        start_index = len(existing)
        payload["messages"] = existing + added
        session = Session(
            id=session_id,
            project_id=project_id,
            objective=payload.get("objective") or "",
            status=SessionStatus.ACTIVE,
        )
        if added:
            self._commit_payload(payload, session, added, start_index=start_index)
        else:
            self.app.sessions.upsert(session)
            self._write_raw(project_id, session_id, payload)
        return {
            "session_id": session_id,
            "project_id": project_id,
            "added": len(added),
            "total_messages": len(payload["messages"]),
        }

    def _commit_payload(
        self,
        payload: dict,
        session: Session,
        new_msgs: list[dict],
        start_index: int,
    ) -> None:
        project_id = session.project_id
        session_id = session.id
        all_messages = payload.get("messages") or []
        self.app.sessions.upsert(session)
        self._write_raw(project_id, session_id, payload)

        project = Node(
            id=project_node_id(project_id),
            type=NodeType.PROJECT,
            title=project_id,
            content=f"Project {project_id}",
            project_id=project_id,
            confidence=1.0,
        )
        conv = Node(
            id=conversation_id(session_id),
            type=NodeType.CONVERSATION,
            title=session.objective or session_id,
            content=self._conversation_rollup(session.objective, all_messages, payload),
            project_id=project_id,
            source_session_id=session_id,
            confidence=1.0,
            metadata={"message_count": len(all_messages)},
        )
        self.app.graph_repo.upsert_node(project)
        self.app.graph_repo.upsert_node(conv)
        self._edge(conv.id, project.id, RelationshipType.BELONGS_TO)

        message_nodes: list[Node] = []
        for offset, message in enumerate(new_msgs):
            i = start_index + offset
            node = Node(
                id=message_id(session_id, i),
                type=NodeType.MESSAGE,
                title=f"{message.get('role', 'user')} message {i}",
                content=str(message.get("content") or ""),
                project_id=project_id,
                source_session_id=session_id,
                confidence=1.0,
                metadata={"role": message.get("role", "user"), "index": i},
            )
            message_nodes.append(node)
            self.app.graph_repo.upsert_node(node)
            self._edge(conv.id, node.id, RelationshipType.CONTAINS)

        extracted = extract_from_messages(
            session_id, project_id, new_msgs, conv.id, index_offset=start_index
        )
        gold_nodes, gold_edges = self._gold(payload, project_id, session_id, conv.id)

        all_nodes = extracted.nodes + gold_nodes
        by_id = {n.id: n for n in all_nodes}
        for node in by_id.values():
            self.app.graph_repo.upsert_node(node)
            self._edge(node.id, project.id, RelationshipType.BELONGS_TO)

        for source, target, rel in extracted.edges + gold_edges:
            self._edge(source, target, rel)

        knowledge = [n for n in by_id.values() if n.type in EMBEDDABLE_TYPES]
        to_embed = [conv, *message_nodes, *knowledge]
        self._embed_nodes(to_embed)

    def _raw_path(self, project_id: str, session_id: str) -> Path:
        project_id = safe_id(project_id, "project_id")
        session_id = safe_id(session_id, "session_id")
        path = self.app.config.data_path / project_id / "conversations" / f"{session_id}.json"
        return assert_under_data_dir(path, self.app.config.data_path)

    def _gold(
        self, payload: dict, project_id: str, session_id: str, conv_id: str
    ) -> tuple[list[Node], list[tuple[str, str, RelationshipType]]]:
        gold = payload.get("gold") or {}
        nodes: list[Node] = []
        for raw in gold.get("nodes") or []:
            node_type = NodeType(raw["type"])
            nodes.append(
                Node(
                    id=raw["id"],
                    type=node_type,
                    title=raw.get("title") or raw["id"],
                    content=raw.get("content") or raw.get("title") or "",
                    project_id=project_id,
                    source_session_id=session_id,
                    confidence=float(raw.get("confidence", 0.95)),
                    metadata={"gold": True, **(raw.get("metadata") or {})},
                )
            )
        edges: list[tuple[str, str, RelationshipType]] = []
        for raw in gold.get("edges") or []:
            rel = RelationshipType(raw["type"])
            source = raw["source"].replace("{conversation}", conv_id)
            if source == "conversation":
                source = conv_id
            target = raw["target"]
            edges.append((source, target, rel))
        return nodes, edges

    def _embed_nodes(self, nodes: list[Node]) -> None:
        texts = [normalize_text(n.embed_text()) for n in nodes]
        vectors = self.app.embedder.embed_texts(texts)
        for node, vector in zip(nodes, vectors, strict=True):
            embedding_id = self.app.embed_repo.save_for_node(
                node_id=node.id,
                model_name=self.app.provider.model_name,
                model_version=self.app.provider.model_version,
                dimension=self.app.provider.dimension,
                normalized=self.app.provider.normalize,
                content_hash=content_hash(node.embed_text()),
                vector=vector,
            )
            self.app.graph_repo.set_embedding_id(node.id, embedding_id)

    def _edge(self, source: str, target: str, rel: RelationshipType) -> None:
        weight = float(self.app.config.graph.weights.get(rel.value, 0.5))
        self.app.graph_repo.upsert_edge(
            Edge(
                id=edge_id(source, rel, target),
                source_node_id=source,
                target_node_id=target,
                relationship_type=rel,
                weight=weight,
            )
        )

    def _write_raw(self, project_id: str, session_id: str, payload: dict) -> None:
        path = self._raw_path(project_id, session_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        assert_under_data_dir(path, self.app.config.data_path)
        path.write_text(json.dumps(payload, indent=2))

    def _conversation_rollup(self, objective: str, messages: list[dict], payload: dict) -> str:
        parts = [objective] if objective else []
        if not messages:
            return "\n".join(parts)
        window = messages[:2] + messages[-2:] if len(messages) > 4 else messages
        seen = set()
        unique = []
        for msg in window:
            key = id(msg) if not isinstance(msg, dict) else json.dumps(msg, sort_keys=True)
            if key in seen:
                continue
            seen.add(key)
            unique.append(msg)
        for msg in unique:
            parts.append(f"{msg.get('role', 'user')}: {msg.get('content', '')}")
        gold_titles = [
            n.get("title", "")
            for n in (payload.get("gold") or {}).get("nodes") or []
            if n.get("type") in {t.value for t in KNOWLEDGE_TYPES}
        ]
        if gold_titles:
            parts.append("Knowledge: " + "; ".join(gold_titles))
        return "\n".join(parts)
