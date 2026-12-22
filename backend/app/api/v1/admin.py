"""Admin API endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_vector_store
from app.core.config import get_settings
from app.core.database import get_db
from app.integrations.base import BaseVectorStore
from app.models.document import Document
from app.repositories.ingestion_job_repository import IngestionJobRepository
from app.schemas.admin import IngestionJobDetail, KnowledgeBaseStats
from app.schemas.common import PagedResponse

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/knowledge-base/stats", response_model=KnowledgeBaseStats)
async def knowledge_base_stats(
    db: AsyncSession = Depends(get_db),
    vector_store: BaseVectorStore = Depends(get_vector_store),
):
    """Get knowledge base statistics."""
    settings = get_settings()

    # Count documents by status
    result = await db.execute(
        select(Document.processing_status, func.count(Document.id))
        .group_by(Document.processing_status)
    )
    status_counts = dict(result.all())

    total_docs = sum(status_counts.values())
    indexed_docs = status_counts.get("indexed", 0)
    failed_docs = status_counts.get("failed", 0)

    # Sum total_chunks from indexed documents
    chunk_result = await db.execute(
        select(func.coalesce(func.sum(Document.total_chunks), 0))
        .where(Document.processing_status == "indexed")
    )
    total_chunks = chunk_result.scalar() or 0

    # Qdrant points
    try:
        await vector_store.ensure_collection_exists(settings.openai_embedding_dimension)
        qdrant_points = await vector_store.count()
    except Exception:
        qdrant_points = 0

    return KnowledgeBaseStats(
        total_documents=total_docs,
        indexed_documents=indexed_docs,
        failed_documents=failed_docs,
        total_chunks=total_chunks,
        collection_name=settings.qdrant_collection_name,
        qdrant_points=qdrant_points,
    )


@router.get("/ingestion/jobs")
async def list_ingestion_jobs(
    status: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """List ingestion jobs with optional status filter."""
    repo = IngestionJobRepository(db)
    jobs, total = await repo.list_jobs(status=status, page=page, page_size=page_size)
    items = [IngestionJobDetail.model_validate(job) for job in jobs]
    return {"items": items, "total": total, "page": page, "page_size": page_size}
