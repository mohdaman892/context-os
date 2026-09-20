from __future__ import annotations

from contextos.app import ContextOS
from contextos.config import load_config

_APP: ContextOS | None = None


def get_app() -> ContextOS:
    global _APP
    if _APP is None:
        _APP = ContextOS(load_config())
    return _APP


def run() -> None:
    from mcp.server.mcpserver import MCPServer

    from contextos.mcp.handlers import (
        handle_ingest_file,
        handle_ingest_messages,
        handle_retrieve_context,
        handle_stats,
    )

    mcp = MCPServer("contextos")

    @mcp.tool()
    def retrieve_context(
        query: str,
        project_id: str | None = None,
        token_budget: int = 3000,
    ) -> dict:
        """Retrieve compact engineering continuity context for the current task."""
        return handle_retrieve_context(get_app(), query, project_id, token_budget)

    @mcp.tool()
    def ingest_messages(
        messages: list[dict],
        project_id: str | None = None,
        session_id: str | None = None,
        objective: str | None = None,
    ) -> dict:
        """Append user/assistant turns into the local Engineering Continuity Graph."""
        return handle_ingest_messages(
            get_app(), messages, project_id, session_id, objective
        )

    @mcp.tool()
    def ingest_file(path: str) -> dict:
        """Ingest a conversation JSON file from disk."""
        return handle_ingest_file(get_app(), path)

    @mcp.tool()
    def contextos_stats(project_id: str | None = None) -> dict:
        """Graph size and embedding model for a project."""
        return handle_stats(get_app(), project_id)

    mcp.run()
