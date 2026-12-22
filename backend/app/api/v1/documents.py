"""Document management API endpoints."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_retrieval_engine, get_vector_store
from app.core.database import get_db
from app.core.exceptions import DuplicateDocumentError
from app.integrations.base import BaseVectorStore
from app.repositories.document_repository import DocumentRepository
from app.schemas.common import PagedResponse
from app.schemas.documents import (
    BulkUploadResponse,
    ChunkSummary,
    DeleteResponse,
    DocumentDetail,
    DocumentStatusResponse,
    DocumentSummary,
    ReprocessResponse,
    UploadResponse,
)
from app.services.ingestion.ingestion_pipeline import IngestionPipeline
from app.services.ingestion.reprocessing_service import ReprocessingService

router = APIRouter(prefix="/documents", tags=["Documents"])


def _get_ingestion_pipeline(
    vector_store: BaseVectorStore = Depends(get_vector_store),
) -> IngestionPipeline:
    from app.integrations.openai_embedding import OpenAIEmbeddingProvider
    return IngestionPipeline(
        embedding_provider=OpenAIEmbeddingProvider(),
        vector_store=vector_store,
    )


def _get_reprocessing_service(
    vector_store: BaseVectorStore = Depends(get_vector_store),
) -> ReprocessingService:
    from app.integrations.openai_embedding import OpenAIEmbeddingProvider
    return ReprocessingService(
        embedding_provider=OpenAIEmbeddingProvider(),
        vector_store=vector_store,
    )


@router.post("", response_model=UploadResponse, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    category: str | None = Query(default=None),
    pipeline: IngestionPipeline = Depends(_get_ingestion_pipeline),
):
    """Upload a single document and trigger ingestion."""
    content = await file.read()
    summary = await pipeline.ingest(
        filename=file.filename or "upload",
        content=content,
        category=category,
    )

    if summary.is_duplicate:
        raise DuplicateDocumentError(summary.existing_document_id or summary.document_id)

    return UploadResponse(
        document_id=uuid.UUID(summary.document_id),
        filename=summary.filename,
        status=summary.status,
        message="Document uploaded and queued for ingestion",
    )


@router.post("/bulk", response_model=BulkUploadResponse, status_code=201)
async def bulk_upload_documents(
    files: list[UploadFile] = File(...),
    category: str | None = Query(default=None),
    pipeline: IngestionPipeline = Depends(_get_ingestion_pipeline),
):
    """Upload multiple documents at once."""
    accepted: list[UploadResponse] = []
    rejected: list[dict] = []

    for file in files:
        try:
            content = await file.read()
            summary = await pipeline.ingest(
                filename=file.filename or "upload",
                content=content,
                category=category,
            )
            if summary.is_duplicate:
                rejected.append({
                    "filename": file.filename,
                    "reason": "Duplicate document already exists",
                })
            else:
                accepted.append(UploadResponse(
                    document_id=uuid.UUID(summary.document_id),
                    filename=summary.filename,
                    status=summary.status,
                    message="Document uploaded and queued for ingestion",
                ))
        except Exception as e:
            rejected.append({"filename": file.filename, "reason": str(e)})

    return BulkUploadResponse(accepted=accepted, rejected=rejected)


@router.get("", response_model=PagedResponse)
async def list_documents(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status: str | None = Query(default=None),
    search: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    """List all documents with optional status and filename filters."""
    repo = DocumentRepository(db)
    documents, total = await repo.list_documents(page, page_size, status, search)
    items = [DocumentSummary.model_validate(doc) for doc in documents]
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.get("/{document_id}", response_model=DocumentDetail)
async def get_document(
    document_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get detailed information about a document."""
    repo = DocumentRepository(db)
    doc = await repo.find_by_id(document_id)
    return DocumentDetail.model_validate(doc)


@router.get("/{document_id}/status", response_model=DocumentStatusResponse)
async def get_document_status(
    document_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get the processing status of a document."""
    repo = DocumentRepository(db)
    doc = await repo.find_by_id(document_id)
    return DocumentStatusResponse(
        document_id=doc.id,
        status=doc.processing_status,
        total_chunks=doc.total_chunks,
        error_message=doc.error_message,
    )


@router.get("/{document_id}/chunks", response_model=PagedResponse)
async def get_document_chunks(
    document_id: uuid.UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """List chunks for a document."""
    repo = DocumentRepository(db)
    # Verify document exists
    await repo.find_by_id(document_id)
    chunks, total = await repo.list_chunks(document_id, page, page_size)
    items = [
        ChunkSummary(
            chunk_index=c.chunk_index,
            page_number=c.page_number,
            section_name=c.section_name,
            content_preview="",  # Content is stored in Qdrant, not PostgreSQL
        )
        for c in chunks
    ]
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.post("/{document_id}/reprocess", response_model=ReprocessResponse, status_code=202)
async def reprocess_document(
    document_id: uuid.UUID,
    service: ReprocessingService = Depends(_get_reprocessing_service),
):
    """Trigger reprocessing for a failed document."""
    summary = await service.reprocess(str(document_id))
    return ReprocessResponse(
        job_id=uuid.UUID(summary.document_id),
        status=summary.status,
    )


@router.delete("/{document_id}", response_model=DeleteResponse)
async def delete_document(
    document_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    vector_store: BaseVectorStore = Depends(get_vector_store),
):
    """Delete a document and all its chunks from storage, Qdrant, and PostgreSQL."""
    repo = DocumentRepository(db)
    # Verify exists first
    await repo.find_by_id(document_id)

    # Delete vector embeddings from Qdrant
    await vector_store.delete_by_document_id(str(document_id))

    # Delete chunks and document from PostgreSQL
    chunks_removed = await repo.delete_chunks_for_document(document_id)
    await repo.hard_delete_document(document_id)

    return DeleteResponse(
        message="Document deleted successfully",
        chunks_removed=chunks_removed,
    )
