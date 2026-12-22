"""Hybrid retrieval engine combining dense and keyword search with RRF merging."""
from __future__ import annotations

import asyncio
import time
from typing import Any

import structlog

from app.core.config import get_settings
from app.integrations.base import BaseEmbeddingProvider, BaseVectorStore, SearchResult
from app.services.retrieval.rrf_merger import deduplicate, merge_rrf

logger = structlog.get_logger(__name__)


class RetrievalEngine:
    """
    Retrieves relevant document chunks using hybrid search.

    Combines:
    - Dense cosine similarity search (primary)
    - Keyword/text-match search (secondary)
    - Reciprocal Rank Fusion to merge results
    - Deduplication by chunk_id
    - Minimum relevance threshold filtering
    """

    def __init__(
        self,
        embedding_provider: BaseEmbeddingProvider,
        vector_store: BaseVectorStore,
    ) -> None:
        settings = get_settings()
        self._embedding_provider = embedding_provider
        self._vector_store = vector_store
        self._top_k = settings.retrieval_top_k
        self._final_k = settings.final_context_chunks
        self._min_score = settings.min_relevance_score

    async def retrieve(
        self,
        query: str,
        filters: dict[str, Any] | None = None,
    ) -> list[SearchResult]:
        """
        Retrieve relevant chunks for a query using hybrid search.

        Steps:
        1. Generate query embedding
        2. Execute dense similarity search
        3. Execute keyword search
        4. Merge with Reciprocal Rank Fusion
        5. Deduplicate by chunk_id
        6. Apply minimum relevance threshold
        7. Return top FINAL_CONTEXT_CHUNKS results

        Args:
            query: User's question text.
            filters: Optional payload filters (e.g. {"document_id": "..."}).

        Returns:
            List of SearchResult, at most FINAL_CONTEXT_CHUNKS items.
        """
        start_time = time.monotonic()

        # Step 1: Embed query
        query_vector = await self._embedding_provider.embed_query(query)

        # Steps 2 & 3: Run both searches concurrently
        dense_results, keyword_results = await asyncio.gather(
            self._vector_store.search(query_vector, self._top_k, filters),
            self._vector_store.keyword_search(query, self._top_k, filters),
        )

        logger.debug(
            "Retrieved results",
            dense=len(dense_results),
            keyword=len(keyword_results),
        )

        # Step 4: Merge with RRF
        if dense_results and keyword_results:
            merged = merge_rrf(dense_results, keyword_results)
        elif dense_results:
            merged = dense_results
        else:
            merged = keyword_results

        # Step 5: Deduplicate
        unique = deduplicate(merged)

        # Step 6: Apply threshold
        if self._min_score > 0:
            unique = [r for r in unique if r.score >= self._min_score]

        # Step 7: Limit to final_k
        final = unique[: self._final_k]

        retrieval_duration = time.monotonic() - start_time
        logger.info(
            "Retrieval complete",
            query_len=len(query),
            final_chunks=len(final),
            duration_ms=round(retrieval_duration * 1000, 1),
        )

        return final
