from pathlib import Path

import pytest

from contextos.identity import normalize_message, resolve_project_id
from contextos.mcp.handlers import handle_ingest_file
from contextos.security import IngestError, redact_secrets, safe_id


def test_safe_id_rejects_path_traversal():
    for value in ("../etc", "foo/bar", r"foo\\bar", "..", ".", "", "has space"):
        with pytest.raises(IngestError):
            safe_id(value, "session_id")


def test_safe_id_accepts_normal_ids():
    assert safe_id("context-os", "project_id") == "context-os"
    assert safe_id("live-context-os-20260920", "session_id")


def test_ingest_messages_rejects_traversal_session_id(app):
    with pytest.raises(IngestError):
        app.ingest_messages(
            [{"role": "user", "content": "hello"}],
            project_id="demo-proj",
            session_id="../secret",
        )
    data = Path(app.config.data_path).resolve()
    leaked = list(data.parent.glob("secret.json")) + list(data.parent.rglob("secret.json"))
    assert not any(p.name == "secret.json" and "conversations" not in p.parts for p in leaked)


def test_mcp_ingest_file_stays_in_workspace(app, tmp_path):
    inside = tmp_path / "ok.json"
    inside.write_text(
        '{"session_id": "s-ok", "project": "mcp-demo", "messages": []}',
        encoding="utf-8",
    )
    result = handle_ingest_file(app, str(inside))
    assert result["session_id"] == "s-ok"

    outside = tmp_path.parent / "outside.json"
    outside.write_text(
        '{"session_id": "s-out", "project": "mcp-demo", "messages": []}',
        encoding="utf-8",
    )
    try:
        with pytest.raises(IngestError, match="outside the workspace"):
            handle_ingest_file(app, str(outside))
    finally:
        outside.unlink(missing_ok=True)


def test_ingest_file_rejects_secret_filename(app, tmp_path):
    secret = tmp_path / ".env"
    secret.write_text("TOKEN=supersecretvalue", encoding="utf-8")
    with pytest.raises(IngestError, match="secret file"):
        app.ingest(secret)


def test_ingest_file_rejects_non_json(app, tmp_path):
    txt = tmp_path / "notes.txt"
    txt.write_text("not json", encoding="utf-8")
    with pytest.raises(IngestError, match="JSON"):
        app.ingest(txt)


def test_redact_secrets_in_messages():
    msg = normalize_message(
        {
            "role": "user",
            "content": "api_key=sk-abcdefghijklmnopqrstuvwxyz password=hunter2xx Bearer abcdefghijklmnopqrstoken",
        }
    )
    assert "sk-abcdefghijklmnopqrstuvwxyz" not in msg["content"]
    assert "hunter2xx" not in msg["content"]
    assert "[REDACTED]" in msg["content"]
    assert redact_secrets("AKIAIOSFODNN7EXAMPLE") == "[REDACTED]"


def test_explicit_project_id_must_be_safe():
    with pytest.raises(IngestError):
        resolve_project_id("../etc")
