from contextos.mcp.handlers import (
    handle_ingest_messages,
    handle_retrieve_context,
    handle_stats,
)


def test_mcp_handlers_ingest_and_retrieve(app):
    added = handle_ingest_messages(
        app,
        messages=[
            {
                "role": "user",
                "content": "Why skip PROJECT nodes when expanding the graph in graph.py?",
            },
            {
                "role": "assistant",
                "content": "Decision: do not traverse PROJECT hubs. belongs_to leaked unrelated chats.",
            },
        ],
        project_id="mcp-demo",
        session_id="s1",
        objective="graph expansion",
    )
    assert added["added"] == 2
    retrieved = handle_retrieve_context(
        app,
        query="Why skip PROJECT nodes in graph expansion?",
        project_id="mcp-demo",
        token_budget=2000,
    )
    assert retrieved["project_id"] == "mcp-demo"
    assert retrieved["context_text"]
    assert retrieved["estimated_tokens"] >= 1
    stats = handle_stats(app, project_id="mcp-demo")
    assert stats["sessions"] >= 1
    assert stats["nodes"] >= 3
