import os

import pytest

from contextos.embeddings.local import BGEEmbeddingProvider


@pytest.mark.slow
@pytest.mark.skipif(not os.getenv("CONTEXTOS_SLOW"), reason="Set CONTEXTOS_SLOW=1 to load BGE")
def test_bge_provider_loads_if_available():
    pytest.importorskip("sentence_transformers")
    provider = BGEEmbeddingProvider()
    vector = provider.embed_query("payment retry")
    assert len(vector) == provider.dimension
    assert abs(sum(x * x for x in vector) - 1.0) < 0.05
