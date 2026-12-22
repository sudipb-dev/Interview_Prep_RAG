"""Ollama embedding provider using nomic-embed-text."""
from __future__ import annotations

import httpx
import structlog

from app.core.config import get_settings
from app.core.exceptions import IngestionError
from app.integrations.base import BaseEmbeddingProvider

logger = structlog.get_logger(__name__)


class OllamaEmbeddingProvider(BaseEmbeddingProvider):
    """
    Embedding provider using Ollama's local embedding API.

    Uses nomic-embed-text by default (768-dim).
    No API key required — runs entirely on local hardware.
    """

    def __init__(self) -> None:
        settings = get_settings()
        self._base_url = settings.ollama_base_url.rstrip("/")
        self._model = settings.ollama_embedding_model
        self._dimension = settings.ollama_embedding_dimension
        self._timeout = 120.0  # seconds — local inference can be slow

    @property
    def dimension(self) -> int:
        return self._dimension

    @property
    def model_name(self) -> str:
        return self._model

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Embed a list of texts. Sends one request per text to Ollama."""
        if not texts:
            return []
        results: list[list[float]] = []
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            for text in texts:
                vector = await self._embed_one(client, text)
                results.append(vector)
        logger.debug("Ollama embeddings generated", count=len(results), model=self._model)
        return results

    async def embed_query(self, query: str) -> list[float]:
        """Embed a single query string."""
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            return await self._embed_one(client, query)

    async def _embed_one(self, client: httpx.AsyncClient, text: str) -> list[float]:
        """Call Ollama /api/embed for a single text."""
        try:
            response = await client.post(
                f"{self._base_url}/api/embed",
                json={"model": self._model, "input": text},
            )
            response.raise_for_status()
            data = response.json()
            # Ollama returns {"embeddings": [[...]]} for the /api/embed endpoint
            embeddings = data.get("embeddings") or data.get("embedding")
            if isinstance(embeddings[0], list):
                return embeddings[0]
            return embeddings
        except httpx.HTTPStatusError as e:
            raise IngestionError(f"Ollama embedding error: {e.response.status_code} {e.response.text}") from e
        except Exception as e:
            raise IngestionError(f"Ollama embedding failed: {e}") from e
