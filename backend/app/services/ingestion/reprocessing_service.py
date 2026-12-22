"""Document reprocessing service."""
from __future__ import annotations

import structlog
from pathlib import Path

from app.core.database import get_db_session
from app.core.exceptions import DocumentNotFoundError, IngestionError, ProcessingInProgressError
from app.integrations.base import BaseEmbeddingProvider, BaseVectorStore, VectorPoint
from app.repositories.document_repository import DocumentRepository
from app.repositories.ingestion_job_repository import IngestionJobRepository
from app.services.document.loaders.loader_registry import LoaderRegistry
from app.services.document.text_cleaner import TextCleaner
from app.services.ingestion.document_chunker import DocumentChunker
from app.services.ingestion.ingestion_pipeline import ProcessingSummary, _run_in_executor

logger = structlog.get_logger(__name__)


class ReprocessingService:
    """
    Reprocesses a failed document through the ingestion pipeline.

    Reprocessing:
    1. Validates document is in 'failed' status
    2. Deletes any partial Qdrant vectors for the document
    3. Deletes existing chunk records from PostgreSQL
    4. Creates a new ingestion job (incrementing attempts)
    5. Re-runs extraction, cleaning, chunking, embedding, and indexing
    """

    def __init__(
        self,
        embedding_provider: BaseEmbeddingProvider,
        vector_store: BaseVectorStore,
    ) -> None:
        from app.core.config import get_settings
        settings = get_settings()
        self._embedding_provider = embedding_provider
        self._vector_store = vector_store
        self._loader = LoaderRegistry()
        self._cleaner = TextCleaner()
        self._chunker = DocumentChunker(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
        )

    async def reprocess(self, document_id: str) -> ProcessingSummary:
        """
        Reprocess a document from storage.

        Args:
            document_id: UUID string of the document to reprocess.

        Returns:
            ProcessingSummary with updated chunk count and status.
        """
        async with get_db_session() as session:
            doc_repo = DocumentRepository(session)
            doc = await doc_repo.find_by_id(document_id)

            if doc.processing_status not in ("failed", "indexed"):
                raise ProcessingInProgressError(document_id)

            # Create new ingestion job
            job_repo = IngestionJobRepository(session)
            job = await job_repo.create_job(document_id)
            job_id = str(job.id)

            # Delete existing chunks
            await doc_repo.delete_chunks_for_document(document_id)
            await doc_repo.update_status(document_id, "queued")

        # Clean up old vectors
        await self._vector_store.delete_by_document_id(document_id)

        # Re-run ingestion from storage
        storage_path = Path(doc.storage_path)
        if not storage_path.exists():
            raise IngestionError(
                f"Source file not found at '{storage_path}'. Cannot reprocess."
            )

        try:
            async with get_db_session() as session:
                await DocumentRepository(session).update_status(document_id, "processing")
                await IngestionJobRepository(session).update_status(job_id, "processing")
                await IngestionJobRepository(session).increment_attempts(job_id)

            pages = await _run_in_executor(self._loader.load, storage_path)
            for page in pages:
                page.content = self._cleaner.clean(page.content)
            pages = [p for p in pages if p.content.strip()]

            chunks = self._chunker.chunk_pages(
                pages=pages,
                document_id=document_id,
                document_name=doc.filename,
                document_type=doc.file_type,
            )

            if not chunks:
                raise IngestionError("No text content extracted during reprocessing")

            async with get_db_session() as session:
                await DocumentRepository(session).update_status(document_id, "embedding")
                await IngestionJobRepository(session).update_status(job_id, "embedding")

            vectors = await self._embedding_provider.embed_texts(
                [c.content for c in chunks]
            )
            await self._vector_store.ensure_collection_exists(
                self._embedding_provider.dimension
            )
            await self._vector_store.upsert([
                VectorPoint(id=c.chunk_id, vector=vectors[i], payload=c.to_payload())
                for i, c in enumerate(chunks)
            ])

            async with get_db_session() as session:
                doc_repo = DocumentRepository(session)
                await doc_repo.save_chunks(chunks)
                await doc_repo.update_status(
                    document_id, "indexed", total_chunks=len(chunks)
                )
                await IngestionJobRepository(session).update_status(job_id, "completed")

            return ProcessingSummary(
                document_id=document_id,
                filename=doc.filename,
                total_chunks=len(chunks),
                status="indexed",
            )

        except Exception as e:
            error_msg = str(e)
            await self._vector_store.delete_by_document_id(document_id)
            async with get_db_session() as session:
                await DocumentRepository(session).update_status(
                    document_id, "failed", error_message=error_msg
                )
                await IngestionJobRepository(session).update_status(
                    job_id, "failed", error_message=error_msg
                )
            return ProcessingSummary(
                document_id=document_id,
                filename=doc.filename,
                total_chunks=0,
                status="failed",
                error=error_msg,
            )
