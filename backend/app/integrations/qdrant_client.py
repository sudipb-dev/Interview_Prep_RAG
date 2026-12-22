"""Qdrant vector store client."""
from __future__ import annotations

from typing import Any

import structlog
from qdrant_client import AsyncQdrantClient
from qdrant_client.http import models as qmodels
from qdrant_client.http.exceptions import UnexpectedResponse

from app.core.config import get_settings
from app.core.exceptions import RetrievalError
from app.integrations.base import BaseVectorStore, SearchResult, VectorPoint

logger = structlog.get_logger(__name__)


class QdrantVectorStore(BaseVectorStore):
    """
    Qdrant-backed vector store for document chunk embeddings.

    Implements dense similarity search, keyword search (via full-text),
    document-level deletion, and health checks.
    """

    def __init__(self) -> None:
        settings = get_settings()
        self._client = AsyncQdrantClient(url=settings.qdrant_url)
        self._collection = settings.qdrant_collection_name

    async def ensure_collection_exists(self, dimension: int) -> None:
        """
        Create the Qdrant collection if it does not exist.
        Validates that an existing collection has the correct vector dimension.
        """
        try:
            collections = await self._client.get_collections()
            existing = {c.name for c in collections.collections}

            if self._collection in existing:
                # Validate dimension matches
                info = await self._client.get_collection(self._collection)
                existing_dim = info.config.params.vectors.size
                if existing_dim != dimension:
                    raise RetrievalError(
                        f"Collection '{self._collection}' has dimension {existing_dim} "
                        f"but embedding model produces dimension {dimension}. "
                        "Change QDRANT_COLLECTION_NAME or use the same embedding model."
                    )
                logger.info("Qdrant collection exists", collection=self._collection, dimension=dimension)
                return

            # Create new collection
            await self._client.create_collection(
                collection_name=self._collection,
                vectors_config=qmodels.VectorParams(
                    size=dimension,
                    distance=qmodels.Distance.COSINE,
                ),
                hnsw_config=qmodels.HnswConfigDiff(
                    m=16,
                    ef_construct=100,
                ),
                optimizers_config=qmodels.OptimizersConfigDiff(
                    default_segment_number=2,
                ),
            )

            # Create payload indexes for efficient filtering
            for field_name, field_type in [
                ("document_id", qmodels.PayloadSchemaType.KEYWORD),
                ("document_type", qmodels.PayloadSchemaType.KEYWORD),
            ]:
                await self._client.create_payload_index(
                    collection_name=self._collection,
                    field_name=field_name,
                    field_schema=field_type,
                )

            logger.info(
                "Qdrant collection created",
                collection=self._collection,
                dimension=dimension,
            )
        except RetrievalError:
            raise
        except Exception as e:
            raise RetrievalError(f"Failed to initialize Qdrant collection: {e}") from e

    async def upsert(self, points: list[VectorPoint]) -> None:
        """Upsert a batch of vector points."""
        if not points:
            return
        try:
            qdrant_points = [
                qmodels.PointStruct(
                    id=point.id,
                    vector=point.vector,
                    payload=point.payload,
                )
                for point in points
            ]
            await self._client.upsert(
                collection_name=self._collection,
                points=qdrant_points,
                wait=True,
            )
            logger.debug("Upserted vectors", count=len(points), collection=self._collection)
        except Exception as e:
            raise RetrievalError(f"Qdrant upsert failed: {e}") from e

    async def search(
        self,
        vector: list[float],
        top_k: int,
        filters: dict[str, Any] | None = None,
    ) -> list[SearchResult]:
        """Dense cosine similarity search using query_points (qdrant-client 1.12+)."""
        try:
            qdrant_filter = self._build_filter(filters) if filters else None

            response = await self._client.query_points(
                collection_name=self._collection,
                query=vector,
                limit=top_k,
                query_filter=qdrant_filter,
                with_payload=True,
            )

            return [
                SearchResult(
                    chunk_id=str(r.id),
                    score=float(r.score),
                    payload=r.payload or {},
                    retrieval_method="dense",
                )
                for r in response.points
            ]
        except Exception as e:
            err_str = str(e).lower()
            if "not found" in err_str or "doesn't exist" in err_str or "404" in err_str:
                return []
            raise RetrievalError(f"Qdrant search failed: {e}") from e

    async def keyword_search(
        self,
        query_text: str,
        top_k: int,
        filters: dict[str, Any] | None = None,
    ) -> list[SearchResult]:
        """
        Keyword/BM25-style search using Qdrant's scroll with text matching.

        Note: Qdrant does not natively support BM25. This implementation
        uses exact text matching via payload filter as a reasonable approximation.
        For production use with large knowledge bases, consider enabling Qdrant's
        sparse vectors or using a dedicated keyword search backend.
        """
        try:
            # Build a text-matching filter
            words = [w.strip() for w in query_text.lower().split() if len(w.strip()) > 2]
            if not words:
                return []

            # Use Qdrant's text match on content field
            text_condition = qmodels.FieldCondition(
                key="content",
                match=qmodels.MatchText(text=query_text),
            )

            base_conditions = [text_condition]
            if filters:
                for key, value in filters.items():
                    base_conditions.append(
                        qmodels.FieldCondition(key=key, match=qmodels.MatchValue(value=value))
                    )

            scroll_filter = qmodels.Filter(must=base_conditions)

            # Use scroll to fetch matches (no vector needed for keyword search)
            results, _ = await self._client.scroll(
                collection_name=self._collection,
                scroll_filter=scroll_filter,
                limit=top_k,
                with_payload=True,
                with_vectors=False,
            )

            return [
                SearchResult(
                    chunk_id=str(r.id),
                    score=0.5,  # Keyword results get uniform score for RRF merging
                    payload=r.payload or {},
                    retrieval_method="keyword",
                )
                for r in results
            ]
        except Exception as e:
            # Keyword search failure is non-fatal — return empty list
            logger.warning("Keyword search failed, using dense only", error=str(e))
            return []

    async def delete_by_document_id(self, document_id: str) -> int:
        """Delete all vector points with the given document_id payload field."""
        try:
            delete_filter = qmodels.Filter(
                must=[
                    qmodels.FieldCondition(
                        key="document_id",
                        match=qmodels.MatchValue(value=document_id),
                    )
                ]
            )

            # Count before deletion
            count_result = await self._client.count(
                collection_name=self._collection,
                count_filter=delete_filter,
            )
            count_before = count_result.count

            await self._client.delete(
                collection_name=self._collection,
                points_selector=qmodels.FilterSelector(filter=delete_filter),
                wait=True,
            )

            logger.info(
                "Deleted vectors for document",
                document_id=document_id,
                count=count_before,
            )
            return count_before
        except Exception as e:
            # Gracefully handle collection-not-found (e.g. first run before any docs indexed)
            err_str = str(e).lower()
            if "not found" in err_str or "doesn't exist" in err_str or "404" in err_str:
                logger.info(
                    "Collection not found during delete — returning 0",
                    document_id=document_id,
                    collection=self._collection,
                )
                return 0
            raise RetrievalError(f"Failed to delete vectors for document {document_id}: {e}") from e

    async def health_check(self) -> bool:
        """Return True if Qdrant is accessible and collection exists."""
        try:
            collections = await self._client.get_collections()
            names = {c.name for c in collections.collections}
            return self._collection in names
        except Exception:
            return False

    async def count(self, filters: dict[str, Any] | None = None) -> int:
        """Count points in the collection, optionally filtered."""
        try:
            qdrant_filter = self._build_filter(filters) if filters else None
            result = await self._client.count(
                collection_name=self._collection,
                count_filter=qdrant_filter,
            )
            return result.count
        except Exception as e:
            err_str = str(e).lower()
            if "not found" in err_str or "doesn't exist" in err_str or "404" in err_str:
                return 0
            raise RetrievalError(f"Qdrant count failed: {e}") from e

    def _build_filter(self, filters: dict[str, Any]) -> qmodels.Filter:
        """Convert a simple key=value dict to a Qdrant filter."""
        conditions = []
        for key, value in filters.items():
            if value is not None:
                conditions.append(
                    qmodels.FieldCondition(
                        key=key,
                        match=qmodels.MatchValue(value=str(value)),
                    )
                )
        return qmodels.Filter(must=conditions)
