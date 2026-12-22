"""Abstract base interfaces for all external integrations.

All provider-specific implementations (OpenAI, Qdrant, mock providers)
implement these interfaces, allowing them to be substituted without
changing business logic.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any


# ---------------------------------------------------------------------------
# Core data structures
# ---------------------------------------------------------------------------

@dataclass
class DocumentPage:
    """A single page or section extracted from a document."""
    page_number: int | None
    content: str
    section_name: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class Chunk:
    """A processed document chunk ready for embedding and storage."""
    document_id: str
    document_name: str
    document_type: str
    chunk_id: str           # Used as Qdrant point ID
    chunk_index: int
    content: str
    content_hash: str
    source: str             # Original filename
    created_at: datetime
    page_number: int | None = None
    section_name: str | None = None
    category: str | None = None

    def to_payload(self) -> dict[str, Any]:
        """Convert to Qdrant point payload."""
        return {
            "document_id": self.document_id,
            "document_name": self.document_name,
            "document_type": self.document_type,
            "chunk_index": self.chunk_index,
            "page_number": self.page_number,
            "section_name": self.section_name,
            "content": self.content,
            "content_hash": self.content_hash,
            "source": self.source,
            "created_at": self.created_at.isoformat(),
            "category": self.category,
        }


@dataclass
class VectorPoint:
    """A vector point to upsert into the vector store."""
    id: str             # Must be UUID string or integer for Qdrant
    vector: list[float]
    payload: dict[str, Any]


@dataclass
class SearchResult:
    """A single result from vector store search."""
    chunk_id: str
    score: float
    payload: dict[str, Any]
    retrieval_method: str = "dense"  # "dense", "keyword", or "hybrid"

    @property
    def document_id(self) -> str:
        return self.payload.get("document_id", "")

    @property
    def document_name(self) -> str:
        return self.payload.get("document_name", "")

    @property
    def content(self) -> str:
        return self.payload.get("content", "")

    @property
    def page_number(self) -> int | None:
        return self.payload.get("page_number")

    @property
    def section_name(self) -> str | None:
        return self.payload.get("section_name")


@dataclass
class Citation:
    """A traceable source reference attached to an answer."""
    document_name: str
    excerpt: str
    relevance_score: float
    page_number: int | None = None
    section_name: str | None = None


@dataclass
class TokenUsage:
    """LLM token consumption for a single request."""
    prompt_tokens: int
    completion_tokens: int

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens

    def estimated_cost_usd(self, model: str = "gpt-4o-mini") -> float:
        """Rough cost estimate based on public pricing (subject to change)."""
        cost_per_1k = {
            "gpt-4o-mini": (0.00015, 0.0006),
            "gpt-4o": (0.005, 0.015),
            "gpt-4-turbo": (0.01, 0.03),
            "gpt-3.5-turbo": (0.0005, 0.0015),
        }
        input_cost, output_cost = cost_per_1k.get(model, (0.001, 0.002))
        return (
            self.prompt_tokens / 1000 * input_cost
            + self.completion_tokens / 1000 * output_cost
        )


# ---------------------------------------------------------------------------
# Abstract provider interfaces
# ---------------------------------------------------------------------------

class BaseEmbeddingProvider(ABC):
    """Interface for text embedding providers."""

    @abstractmethod
    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Embed a list of texts. Returns one vector per input text."""
        ...

    @abstractmethod
    async def embed_query(self, query: str) -> list[float]:
        """Embed a single query string."""
        ...

    @property
    @abstractmethod
    def dimension(self) -> int:
        """The output vector dimension for this provider."""
        ...

    @property
    def model_name(self) -> str:
        """Human-readable model identifier."""
        return "unknown"


class BaseLLMProvider(ABC):
    """Interface for LLM generation providers."""

    @abstractmethod
    async def generate(
        self,
        messages: list[dict[str, str]],
        **kwargs: Any,
    ) -> tuple[str, TokenUsage | None]:
        """
        Generate a completion from a list of messages.

        Returns:
            Tuple of (response_text, token_usage)
        """
        ...

    @abstractmethod
    async def stream(
        self,
        messages: list[dict[str, str]],
        **kwargs: Any,
    ) -> AsyncIterator[str]:
        """
        Stream tokens from a completion.

        Yields individual token strings.
        """
        ...

    @property
    def model_name(self) -> str:
        """Human-readable model identifier."""
        return "unknown"


class BaseVectorStore(ABC):
    """Interface for vector database operations."""

    @abstractmethod
    async def ensure_collection_exists(self, dimension: int) -> None:
        """
        Create the collection if it does not exist.
        Validates that existing collection dimension matches.
        """
        ...

    @abstractmethod
    async def upsert(self, points: list[VectorPoint]) -> None:
        """Upsert a batch of vector points."""
        ...

    @abstractmethod
    async def search(
        self,
        vector: list[float],
        top_k: int,
        filters: dict[str, Any] | None = None,
    ) -> list[SearchResult]:
        """Dense vector similarity search with optional payload filtering."""
        ...

    @abstractmethod
    async def keyword_search(
        self,
        query_text: str,
        top_k: int,
        filters: dict[str, Any] | None = None,
    ) -> list[SearchResult]:
        """Keyword/sparse search with optional payload filtering."""
        ...

    @abstractmethod
    async def delete_by_document_id(self, document_id: str) -> int:
        """
        Delete all points with matching document_id payload field.
        Returns the number of deleted points.
        """
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        """Return True if the vector store is accessible."""
        ...

    @abstractmethod
    async def count(self, filters: dict[str, Any] | None = None) -> int:
        """Count points, optionally filtered."""
        ...


class BaseDocumentLoader(ABC):
    """Interface for format-specific document loaders."""

    @abstractmethod
    def load(self, file_path: Path) -> list[DocumentPage]:
        """
        Load a document from the given path.

        Returns a list of DocumentPage objects, one per logical page or section.
        Raises IngestionError on failure.
        """
        ...

    @property
    @abstractmethod
    def supported_extensions(self) -> list[str]:
        """List of file extensions this loader handles (lowercase, no dot)."""
        ...
