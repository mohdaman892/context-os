from __future__ import annotations

import re

from contextos.domain.edges import Edge, RelationshipType
from contextos.domain.nodes import Node, NodeType
from contextos.storage.database import Database, dumps, iso, loads, parse_dt


class GraphRepository:
    def __init__(self, db: Database) -> None:
        self.db = db

    def upsert_node(self, node: Node) -> None:
        self.db.conn.execute(
            """
            INSERT INTO nodes (
                id, type, title, content, metadata, project_id, source_session_id,
                embedding_id, confidence, created_at, updated_at, validity_start, validity_end
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                type = excluded.type,
                title = excluded.title,
                content = excluded.content,
                metadata = excluded.metadata,
                project_id = excluded.project_id,
                source_session_id = excluded.source_session_id,
                embedding_id = excluded.embedding_id,
                confidence = excluded.confidence,
                updated_at = excluded.updated_at,
                validity_start = excluded.validity_start,
                validity_end = excluded.validity_end
            """,
            (
                node.id,
                node.type.value,
                node.title,
                node.content,
                dumps(node.metadata),
                node.project_id,
                node.source_session_id,
                node.embedding_id,
                node.confidence,
                iso(node.created_at),
                iso(node.updated_at),
                iso(node.validity_start),
                iso(node.validity_end),
            ),
        )
        self.db.conn.execute("DELETE FROM nodes_fts WHERE node_id = ?", (node.id,))
        self.db.conn.execute(
            "INSERT INTO nodes_fts (node_id, title, content) VALUES (?, ?, ?)",
            (node.id, node.title, node.content),
        )
        self.db.conn.commit()

    def set_embedding_id(self, node_id: str, embedding_id: str) -> None:
        self.db.conn.execute(
            "UPDATE nodes SET embedding_id = ? WHERE id = ?",
            (embedding_id, node_id),
        )
        self.db.conn.commit()

    def upsert_edge(self, edge: Edge) -> None:
        self.db.conn.execute(
            """
            INSERT INTO edges (id, source_node_id, target_node_id, relationship_type, weight, metadata, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                weight = excluded.weight,
                metadata = excluded.metadata
            """,
            (
                edge.id,
                edge.source_node_id,
                edge.target_node_id,
                edge.relationship_type.value,
                edge.weight,
                dumps(edge.metadata),
                iso(edge.created_at),
            ),
        )
        self.db.conn.commit()

    def get_node(self, node_id: str) -> Node | None:
        row = self.db.conn.execute("SELECT * FROM nodes WHERE id = ?", (node_id,)).fetchone()
        return self._node_from_row(row) if row else None

    def list_nodes(self, project_id: str | None = None) -> list[Node]:
        if project_id:
            rows = self.db.conn.execute(
                "SELECT * FROM nodes WHERE project_id = ?", (project_id,)
            ).fetchall()
        else:
            rows = self.db.conn.execute("SELECT * FROM nodes").fetchall()
        return [self._node_from_row(row) for row in rows]

    def list_edges(self, project_id: str | None = None) -> list[Edge]:
        if project_id:
            rows = self.db.conn.execute(
                """
                SELECT e.* FROM edges e
                JOIN nodes n ON n.id = e.source_node_id
                WHERE n.project_id = ?
                """,
                (project_id,),
            ).fetchall()
        else:
            rows = self.db.conn.execute("SELECT * FROM edges").fetchall()
        return [self._edge_from_row(row) for row in rows]

    def neighbors(self, node_id: str) -> list[tuple[Edge, str]]:
        rows = self.db.conn.execute(
            """
            SELECT * FROM edges
            WHERE source_node_id = ? OR target_node_id = ?
            """,
            (node_id, node_id),
        ).fetchall()
        result: list[tuple[Edge, str]] = []
        for row in rows:
            edge = self._edge_from_row(row)
            other = edge.target_node_id if edge.source_node_id == node_id else edge.source_node_id
            result.append((edge, other))
        return result

    def edges_for_nodes(self, node_ids: set[str]) -> list[Edge]:
        if not node_ids:
            return []
        edges = []
        for edge in self.list_edges():
            if edge.source_node_id in node_ids and edge.target_node_id in node_ids:
                edges.append(edge)
        return edges

    def keyword_search(self, query: str, project_id: str, limit: int) -> list[str]:
        stop = {
            "the", "for", "and", "why", "did", "we", "into", "what", "was",
            "regarding", "add", "to", "fix", "with", "from", "this", "that",
        }
        project_tokens = {t for t in re.findall(r"[a-z0-9]+", project_id.lower()) if t != "payment"}
        terms = [re.sub(r"[^\w]", "", t).lower() for t in query.split()]
        terms = [t for t in terms if len(t) > 2 and t not in stop and t not in project_tokens]
        if not terms:
            return []
        key_terms = sorted(terms, key=len, reverse=True)[:2]
        and_match = " AND ".join(key_terms)
        or_match = " OR ".join(terms)
        ids: list[str] = []
        for match in (and_match, or_match):
            try:
                rows = self.db.conn.execute(
                    """
                    SELECT f.node_id FROM nodes_fts f
                    JOIN nodes n ON n.id = f.node_id
                    WHERE nodes_fts MATCH ? AND n.project_id = ?
                    LIMIT ?
                    """,
                    (match, project_id, limit),
                ).fetchall()
            except Exception:
                continue
            ids = [row["node_id"] for row in rows]
            if ids:
                break
        return ids

    def counts(self, project_id: str | None = None) -> dict[str, int]:
        if project_id:
            nodes = self.db.conn.execute(
                "SELECT COUNT(*) AS c FROM nodes WHERE project_id = ?", (project_id,)
            ).fetchone()["c"]
            edges = len(self.list_edges(project_id))
            sessions = self.db.conn.execute(
                "SELECT COUNT(*) AS c FROM sessions WHERE project_id = ?", (project_id,)
            ).fetchone()["c"]
            return {"nodes": nodes, "edges": edges, "sessions": sessions}
        nodes = self.db.conn.execute("SELECT COUNT(*) AS c FROM nodes").fetchone()["c"]
        edges = self.db.conn.execute("SELECT COUNT(*) AS c FROM edges").fetchone()["c"]
        sessions = self.db.conn.execute("SELECT COUNT(*) AS c FROM sessions").fetchone()["c"]
        return {"nodes": nodes, "edges": edges, "sessions": sessions}

    def _node_from_row(self, row) -> Node:
        return Node(
            id=row["id"],
            type=NodeType(row["type"]),
            title=row["title"],
            content=row["content"],
            metadata=loads(row["metadata"]),
            project_id=row["project_id"],
            source_session_id=row["source_session_id"],
            embedding_id=row["embedding_id"],
            confidence=row["confidence"],
            created_at=parse_dt(row["created_at"]),
            updated_at=parse_dt(row["updated_at"]),
            validity_start=parse_dt(row["validity_start"]),
            validity_end=parse_dt(row["validity_end"]),
        )

    def _edge_from_row(self, row) -> Edge:
        return Edge(
            id=row["id"],
            source_node_id=row["source_node_id"],
            target_node_id=row["target_node_id"],
            relationship_type=RelationshipType(row["relationship_type"]),
            weight=row["weight"],
            metadata=loads(row["metadata"]),
            created_at=parse_dt(row["created_at"]),
        )
