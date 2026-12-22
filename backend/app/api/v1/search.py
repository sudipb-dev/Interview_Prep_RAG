"""Search API endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies import get_retrieval_engine
from app.schemas.search import (
    HybridSearchRequest,
    SearchResponse,
    SearchResultItem,
    SemanticSearchRequest,
)
from app.services.retrieval.retrieval_engine import RetrievalEngine

router = APIRouter(prefix="/search", tags=["Search"])


@router.post("/semantic", response_model=SearchResponse)
async def semantic_search(
    request: SemanticSearchRequest,
    engine: RetrievalEngine = Depends(get_retrieval_engine),
):
    """Dense vector semantic search."""
    results = await engine.retrieve(request.query, request.filters)
    items = [
        SearchResultItem(
            chunk_id=r.chunk_id,
            document_name=r.payload.get("document_name", ""),
            document_id=r.payload.get("document_id", ""),
            content=r.payload.get("content", ""),
            page_number=r.payload.get("page_number"),
            section_name=r.payload.get("section_name"),
            score=r.score,
            retrieval_method=r.retrieval_method,
        )
        for r in results[: request.top_k]
    ]
    return SearchResponse(results=items, total=len(items), query=request.query)


@router.post("/hybrid", response_model=SearchResponse)
async def hybrid_search(
    request: HybridSearchRequest,
    engine: RetrievalEngine = Depends(get_retrieval_engine),
):
    """Hybrid (dense + keyword) search with RRF merging."""
    results = await engine.retrieve(request.query, request.filters)
    items = [
        SearchResultItem(
            chunk_id=r.chunk_id,
            document_name=r.payload.get("document_name", ""),
            document_id=r.payload.get("document_id", ""),
            content=r.payload.get("content", ""),
            page_number=r.payload.get("page_number"),
            section_name=r.payload.get("section_name"),
            score=r.score,
            retrieval_method=r.retrieval_method,
        )
        for r in results[: request.top_k]
    ]
    return SearchResponse(results=items, total=len(items), query=request.query)
