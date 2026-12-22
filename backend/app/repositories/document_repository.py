"""Document and DocumentChunk repository."""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import DocumentNotFoundError
from app.integrations.base import Chunk
from app.models.document import Document, DocumentChunk


class DocumentRepository:
    """CRUD operations for Document and DocumentChunk."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create_document(
        self,
        filename: str,
        file_hash: str,
        file_type: str,
        file_size: int,
        storage_path: str,
        category: str | None = None,
    ) -> Document:
        """Create a new Document record with status 'uploaded'."""
        doc = Document(
            filename=filename,
            file_hash=file_hash,
            file_type=file_type,
            file_size=file_size,
            storage_path=storage_path,
            processing_status="uploaded",
        )
        self._session.add(doc)
        await self._session.flush()
        await self._session.refresh(doc)
        return doc

    async def find_by_hash(self, file_hash: str) -> Document | None:
        """Return a document with the given SHA-256 hash, or None."""
        result = await self._session.execute(
            select(Document).where(Document.file_hash == file_hash)
        )
        return result.scalar_one_or_none()

    async def find_by_id(self, document_id: uuid.UUID | str) -> Document:
        """Return a document by ID. Raises DocumentNotFoundError if not found."""
        doc_uuid = uuid.UUID(str(document_id))
        result = await self._session.execute(
            select(Document).where(Document.id == doc_uuid)
        )
        doc = result.scalar_one_or_none()
        if doc is None:
            raise DocumentNotFoundError(str(document_id))
        return doc

    async def update_status(
        self,
        document_id: uuid.UUID | str,
        status: str,
        total_chunks: int | None = None,
        error_message: str | None = None,
    ) -> None:
        """Update processing status and optionally chunk count / error message."""
        doc_uuid = uuid.UUID(str(document_id))
        values: dict = {"processing_status": status, "updated_at": datetime.utcnow()}
        if total_chunks is not None:
            values["total_chunks"] = total_chunks
        if error_message is not None:
            values["error_message"] = error_message
        await self._session.execute(
            update(Document).where(Document.id == doc_uuid).values(**values)
        )

    async def list_documents(
        self,
        page: int = 1,
        page_size: int = 20,
        status: str | None = None,
        search: str | None = None,
    ) -> tuple[list[Document], int]:
        """
        Return a paginated list of documents.
        Returns (items, total_count).
        """
        query = select(Document)
        count_query = select(func.count(Document.id))

        if status:
            query = query.where(Document.processing_status == status)
            count_query = count_query.where(Document.processing_status == status)
        if search:
            like_pattern = f"%{search}%"
            query = query.where(Document.filename.ilike(like_pattern))
            count_query = count_query.where(Document.filename.ilike(like_pattern))

        # Total count
        total_result = await self._session.execute(count_query)
        total = total_result.scalar_one()

        # Paginated items
        offset = (page - 1) * page_size
        query = query.order_by(Document.created_at.desc()).offset(offset).limit(page_size)
        result = await self._session.execute(query)
        documents = list(result.scalars().all())

        return documents, total

    async def delete_document(self, document_id: uuid.UUID | str) -> None:
        """Mark document as deleted. Cascades to chunks and jobs via FK."""
        doc_uuid = uuid.UUID(str(document_id))
        await self._session.execute(
            update(Document)
            .where(Document.id == doc_uuid)
            .values(processing_status="deleted", updated_at=datetime.utcnow())
        )

    async def hard_delete_document(self, document_id: uuid.UUID | str) -> None:
        """Hard-delete document record (cascades to chunks and jobs)."""
        doc_uuid = uuid.UUID(str(document_id))
        await self._session.execute(
            delete(Document).where(Document.id == doc_uuid)
        )

    async def save_chunks(self, chunks: list[Chunk]) -> None:
        """Persist a list of document chunks to PostgreSQL."""
        for chunk in chunks:
            doc_chunk = DocumentChunk(
                id=uuid.UUID(chunk.chunk_id),
                document_id=uuid.UUID(chunk.document_id),
                chunk_index=chunk.chunk_index,
                content_hash=chunk.content_hash,
                page_number=chunk.page_number,
                section_name=chunk.section_name,
                chunk_metadata={
                    "document_name": chunk.document_name,
                    "document_type": chunk.document_type,
                    "source": chunk.source,
                    "category": chunk.category,
                },
            )
            self._session.add(doc_chunk)
        await self._session.flush()

    async def list_chunks(
        self,
        document_id: uuid.UUID | str,
        page: int = 1,
        page_size: int = 50,
    ) -> tuple[list[DocumentChunk], int]:
        """Return paginated chunks for a document."""
        doc_uuid = uuid.UUID(str(document_id))
        count_result = await self._session.execute(
            select(func.count(DocumentChunk.id)).where(DocumentChunk.document_id == doc_uuid)
        )
        total = count_result.scalar_one()

        offset = (page - 1) * page_size
        result = await self._session.execute(
            select(DocumentChunk)
            .where(DocumentChunk.document_id == doc_uuid)
            .order_by(DocumentChunk.chunk_index)
            .offset(offset)
            .limit(page_size)
        )
        chunks = list(result.scalars().all())
        return chunks, total

    async def delete_chunks_for_document(self, document_id: uuid.UUID | str) -> int:
        """Delete all chunks for a document. Returns count deleted."""
        doc_uuid = uuid.UUID(str(document_id))
        result = await self._session.execute(
            delete(DocumentChunk).where(DocumentChunk.document_id == doc_uuid)
        )
        return result.rowcount
