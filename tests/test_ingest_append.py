from contextos.identity import new_messages


def test_append_ingest_creates_new_message_ids_only(app):
    first = app.ingest_messages(
        [{"role": "user", "content": "We decided to use SQLite in app.py"}],
        project_id="demo-proj",
        session_id="live-demo",
        objective="storage",
    )
    assert first["added"] == 1
    assert first["total_messages"] == 1
    second = app.ingest_messages(
        [
            {"role": "user", "content": "We decided to use SQLite in app.py"},
            {"role": "assistant", "content": "Constraint: do not introduce Neo4j."},
        ],
        project_id="demo-proj",
        session_id="live-demo",
    )
    assert second["added"] == 1
    assert second["total_messages"] == 2
    assert app.graph_repo.get_node("message:live-demo:0") is not None
    assert app.graph_repo.get_node("message:live-demo:1") is not None
    assert app.graph_repo.get_node("message:live-demo:2") is None

    again = app.ingest_messages(
        [
            {"role": "user", "content": "We decided to use SQLite in app.py"},
            {"role": "assistant", "content": "Constraint: do not introduce Neo4j."},
        ],
        project_id="demo-proj",
        session_id="live-demo",
    )
    assert again["added"] == 0
    assert again["total_messages"] == 2


def test_new_messages_skips_duplicate_tail():
    existing = [{"role": "user", "content": "hello"}]
    incoming = [{"role": "user", "content": "hello"}, {"role": "assistant", "content": "ok"}]
    assert new_messages(existing, incoming) == [{"role": "assistant", "content": "ok"}]
