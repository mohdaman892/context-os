from contextos.domain.nodes import NodeType
from contextos.ingestion.extraction import extract_from_messages


def test_extracts_files_errors_and_tech():
    messages = [
        {
            "role": "user",
            "content": "payment_service.py raises RedisTimeoutError when Redis is down.",
        }
    ]
    extracted = extract_from_messages(
        "session-x",
        "payment-service",
        messages,
        "conversation:session-x",
    )
    types = {n.type for n in extracted.nodes}
    assert NodeType.FILE in types
    assert NodeType.ERROR in types
    assert NodeType.TECHNOLOGY in types
    assert any(n.title == "payment_service.py" for n in extracted.nodes)
    assert any("RedisTimeoutError" in n.title for n in extracted.nodes)
