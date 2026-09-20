from __future__ import annotations

from pathlib import Path

from contextos.app import ContextOS
from contextos.identity import resolve_project_id


def handle_retrieve_context(
    app: ContextOS,
    query: str,
    project_id: str | None = None,
    token_budget: int = 3000,
) -> dict:
    project = resolve_project_id(project_id)
    package = app.retrieve(query, project, token_budget=token_budget)
    return {
        "project_id": project,
        "strategy": package.strategy,
        "context_text": package.context_text,
        "estimated_tokens": package.estimated_tokens,
        "nodes": [
            {
                "id": node.id,
                "type": node.type.value,
                "title": node.title,
                "score": entry.score,
                "reason": entry.reason,
            }
            for node, entry in zip(
                package.selected_nodes, package.retrieval_trace.entries, strict=True
            )
        ],
    }


def handle_ingest_messages(
    app: ContextOS,
    messages: list[dict],
    project_id: str | None = None,
    session_id: str | None = None,
    objective: str | None = None,
) -> dict:
    return app.ingest_messages(
        messages,
        project_id=project_id,
        session_id=session_id,
        objective=objective,
    )


def handle_ingest_file(app: ContextOS, path: str) -> dict:
    session_id = app.ingest(path, workspace_only=True)
    return {"session_id": session_id, "path": str(Path(path))}


def handle_stats(app: ContextOS, project_id: str | None = None) -> dict:
    project = resolve_project_id(project_id) if project_id else None
    counts = app.graph_repo.counts(project)
    info = app.embed_repo.model_info()
    return {
        "project_id": project or resolve_project_id(None),
        **counts,
        "embedding_model": info.get("model_name"),
    }
