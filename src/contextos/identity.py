from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path

from contextos.security import redact_secrets, safe_id, slug_id


def resolve_project_id(project_id: str | None = None) -> str:
    if project_id and project_id.strip():
        return safe_id(project_id, "project_id")
    env = os.environ.get("CONTEXTOS_PROJECT", "").strip()
    if env:
        return slug_id(env, "project_id")
    workspace = os.environ.get("CONTEXTOS_WORKSPACE", "").strip()
    if workspace:
        return slug_id(Path(workspace).name, "project_id")
    return slug_id(Path.cwd().name, "project_id")


def default_session_id(project_id: str) -> str:
    day = datetime.now(timezone.utc).strftime("%Y%m%d")
    return f"live-{project_id}-{day}"


def normalize_message(raw: dict) -> dict:
    role = str(raw.get("role") or "user").strip().lower()
    if role not in {"user", "assistant", "system"}:
        role = "user"
    return {"role": role, "content": redact_secrets(str(raw.get("content") or ""))}


def new_messages(existing: list[dict], incoming: list[dict]) -> list[dict]:
    current = [normalize_message(m) for m in existing]
    added = [normalize_message(m) for m in incoming if str(m.get("content") or "").strip()]
    if not added:
        return []
    n = len(added)
    if len(current) >= n and current[-n:] == added:
        return []
    for k in range(min(len(current), n), 0, -1):
        if current[-k:] == added[:k]:
            return added[k:]
    return added
