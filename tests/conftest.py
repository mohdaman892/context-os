import pytest

from contextos.app import ContextOS
from contextos.config import AppConfig
from contextos.embeddings.hash import HashEmbeddingProvider


@pytest.fixture
def app(tmp_path) -> ContextOS:
    config = AppConfig()
    config.root = tmp_path
    config.storage.data_dir = "data"
    config.embedding.provider = "hash"
    runtime = ContextOS(config, provider=HashEmbeddingProvider())
    yield runtime
    runtime.close()
