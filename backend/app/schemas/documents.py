"""Document API schemas."""
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class UploadResponse(BaseModel):
    """Returned immediately after a file upload is accepted."""
    document_id: UUID
    filename: str
    status: str
    message: str


class BulkUploadResponse(BaseModel):
    accepted: list[UploadResponse]
    rejected: list[dict]  # {filename, reason}


class DocumentSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    filename: str
    file_type: str
    file_size: int
    processing_status: str
    total_chunks: int
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime


class DocumentDetail(DocumentSummary):
    file_hash: str
    storage_path: str
    version: int


class DocumentStatusResponse(BaseModel):
    document_id: UUID
    status: str
    total_chunks: int
    error_message: str | None = None


class ChunkSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    chunk_index: int
    page_number: int | None = None
    section_name: str | None = None
    content_preview: str


class ReprocessResponse(BaseModel):
    job_id: UUID
    status: str


class DeleteResponse(BaseModel):
    message: str
    chunks_removed: int
