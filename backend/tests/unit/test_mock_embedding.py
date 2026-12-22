"""Unit tests for mock embedding provider."""
import asyncio
import pytest
from app.integrations.mock_embedding import MockEmbeddingProvider


class TestMockEmbeddingProvider:
    def setup_method(self):
        self.provider = MockEmbeddingProvider(dimension=1536)

    def test_dimension_property(self):
        assert self.provider.dimension == 1536

    def test_custom_dimension(self):
        p = MockEmbeddingProvider(dimension=768)
        assert p.dimension == 768

    def test_model_name(self):
        assert self.provider.model_name == "mock-embedding"

    @pytest.mark.asyncio
    async def test_embed_texts_returns_correct_count(self):
        texts = ["hello", "world", "test"]
        vectors = await self.provider.embed_texts(texts)
        assert len(vectors) == 3

    @pytest.mark.asyncio
    async def test_embed_texts_returns_correct_dimension(self):
        texts = ["test text"]
        vectors = await self.provider.embed_texts(texts)
        assert len(vectors[0]) == 1536

    @pytest.mark.asyncio
    async def test_embed_query_returns_vector(self):
        vector = await self.provider.embed_query("what is HashMap?")
        assert len(vector) == 1536

    @pytest.mark.asyncio
    async def test_deterministic_same_text(self):
        v1 = await self.provider.embed_query("consistent text")
        v2 = await self.provider.embed_query("consistent text")
        assert v1 == v2

    @pytest.mark.asyncio
    async def test_different_texts_different_vectors(self):
        v1 = await self.provider.embed_query("text A")
        v2 = await self.provider.embed_query("text B")
        assert v1 != v2

    @pytest.mark.asyncio
    async def test_vectors_are_normalized(self):
        import math
        v = await self.provider.embed_query("normalize this")
        magnitude = math.sqrt(sum(x * x for x in v))
        assert abs(magnitude - 1.0) < 1e-6, f"Vector not normalized, magnitude={magnitude}"

    @pytest.mark.asyncio
    async def test_empty_texts_returns_empty(self):
        vectors = await self.provider.embed_texts([])
        assert vectors == []
