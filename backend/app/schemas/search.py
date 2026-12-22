"""Search API schemas."""
from __future__ import annotations

from pydantic import BaseModel, Field


class SemanticSearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=4096)
    top_k: int = Field(default=10, ge=1, le=50)
    filters: dict[str, str] | None = None


class HybridSearchRequest(SemanticSearchRequest):
    rerank: bool = False


class SearchResultItem(BaseModel):
    chunk_id: str
    document_name: str
    document_id: str
    content: str
    page_number: int | None = None
    section_name: str | None = None
    score: float
    retrieval_method: str


class SearchResponse(BaseModel):
    results: list[SearchResultItem]
    total: int
    query: str
