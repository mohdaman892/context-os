from pathlib import Path

from contextos.embeddings.similarity import similarity

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "benchmark" / "payment_service" / "conversations"


def test_hash_similarity_is_dot_product():
    a = [1.0, 0.0]
    b = [1.0, 0.0]
    assert similarity(a, b) == 1.0


def test_ingest_and_retrieve_retry_context(app):
    for path in sorted(DATASET.glob("*.json")):
        app.ingest(path)

    package = app.retrieve(
        "Fix payment retry logic",
        "payment-service",
        token_budget=3000,
        strategy="experiment_e",
    )
    ids = {n.id for n in package.selected_nodes}
    assert "decision-retry-policy" in ids
    assert package.estimated_tokens <= 3000
    assert package.retrieval_trace.entries
    assert any("semantic similarity" in e.reason for e in package.retrieval_trace.entries)

    jwt_ids = {
        n.id
        for n in app.retrieve(
            "For authentication, why did we move JWT validation into middleware?",
            "payment-service",
            token_budget=3000,
            strategy="e",
        ).selected_nodes
    }
    assert "decision-jwt-middleware" in jwt_ids
