"""Mock embedding provider for automated tests."""
from __future__ import annotations

import hashlib
import struct

from app.integrations.base import BaseEmbeddingProvider


class MockEmbeddingProvider(BaseEmbeddingProvider):
    """
    Deterministic mock embedding provider for tests.

    Generates fixed-dimension vectors seeded from the text content's hash,
    so the same text always produces the same vector. This avoids API calls
    while still providing vectors suitable for testing retrieval logic.

    Does NOT require any API keys.
    """

    def __init__(self, dimension: int = 1536) -> None:
        self._dimension = dimension

    @property
    def dimension(self) -> int:
        return self._dimension

    @property
    def model_name(self) -> str:
        return "mock-embedding"

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Return deterministic mock vectors for each text."""
        return [self._make_vector(text) for text in texts]

    async def embed_query(self, query: str) -> list[float]:
        """Return deterministic mock vector for a query."""
        return self._make_vector(query)

    def _make_vector(self, text: str) -> list[float]:
        """
        Generate a deterministic float vector from text content.

        Uses SHA-256 hash as a seed to produce pseudo-random floats in [-1, 1].
        The resulting vector is L2-normalized for realistic cosine similarity behavior.
        """
        # Use SHA-256 hash as seed bytes
        hash_bytes = hashlib.sha256(text.encode("utf-8")).digest()

        # Expand seed bytes to cover dimension
        vector: list[float] = []
        for i in range(0, self._dimension, 8):
            # Extend seed if needed by hashing with index
            seed = hashlib.sha256(hash_bytes + i.to_bytes(4, "little")).digest()
            for j in range(0, min(8, self._dimension - i)):
                # Unpack 2 bytes as signed short, normalize to [-1, 1]
                val = struct.unpack_from(">h", seed, j * 2)[0] / 32768.0
                vector.append(val)

        # L2 normalize
        magnitude = sum(v * v for v in vector) ** 0.5
        if magnitude > 0:
            vector = [v / magnitude for v in vector]

        return vector[:self._dimension]
