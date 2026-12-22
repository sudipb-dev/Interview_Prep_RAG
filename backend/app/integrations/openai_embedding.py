"""OpenAI embedding provider."""
from __future__ import annotations

import asyncio
from typing import Any

import structlog
from openai import AsyncOpenAI

from app.core.config import get_settings
from app.core.exceptions import IngestionError
from app.integrations.base import BaseEmbeddingProvider

logger = structlog.get_logger(__name__)

# Maximum texts per API call (OpenAI limit)
_BATCH_SIZE = 100


class OpenAIEmbeddingProvider(BaseEmbeddingProvider):
    """
    Embedding provider using OpenAI's text-embedding API.

    Sends texts in batches of up to 100 per request.
    Uses the model configured via OPENAI_EMBEDDING_MODEL.
    """

    def __init__(self) -> None:
        settings = get_settings()
        self._client = AsyncOpenAI(api_key=settings.openai_api_key)
        self._model = settings.openai_embedding_model
        self._dimension = settings.openai_embedding_dimension

    @property
    def dimension(self) -> int:
        return self._dimension

    @property
    def model_name(self) -> str:
        return self._model

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """
        Embed a list of texts in batches.

        Returns one vector per input text, in the same order.
        Raises IngestionError if the API call fails.
        """
        if not texts:
            return []

        all_embeddings: list[list[float]] = []

        # Process in batches
        for batch_start in range(0, len(texts), _BATCH_SIZE):
            batch = texts[batch_start : batch_start + _BATCH_SIZE]
            embeddings = await self._embed_batch(batch)
            all_embeddings.extend(embeddings)

        logger.debug(
            "Embeddings generated",
            count=len(all_embeddings),
            model=self._model,
        )
        return all_embeddings

    async def embed_query(self, query: str) -> list[float]:
        """Embed a single query string."""
        results = await self.embed_texts([query])
        return results[0]

    async def _embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Call OpenAI embeddings API for a single batch."""
        try:
            response = await self._client.embeddings.create(
                input=texts,
                model=self._model,
            )
            # Sort by index to preserve input order
            sorted_data = sorted(response.data, key=lambda x: x.index)
            return [item.embedding for item in sorted_data]
        except Exception as e:
            logger.error("Embedding API error", error=str(e), model=self._model)
            raise IngestionError(f"OpenAI embedding API error: {e}") from e
