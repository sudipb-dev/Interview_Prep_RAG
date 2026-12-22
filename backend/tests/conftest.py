"""Shared test fixtures."""
import pytest
from app.integrations.mock_embedding import MockEmbeddingProvider
from app.integrations.mock_llm import MockLLMProvider


@pytest.fixture
def mock_embedding():
    return MockEmbeddingProvider(dimension=1536)


@pytest.fixture
def mock_llm():
    return MockLLMProvider()
