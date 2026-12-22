"""Document ingestion pipeline orchestrator."""
from __future__ import annotations

import time
import uuid
from dataclasses import dataclass
from pathlib import Path

import structlog

from app.core.config import get_settings
from app.core.database import get_db_session
from app.core.exceptions import DuplicateDocumentError, IngestionError
from app.integrations.base import BaseEmbeddingProvider, BaseVectorStore, VectorPoint
from app.repositories.document_repository import DocumentRepository
from app.repositories.ingestion_job_repository import IngestionJobRepository
from app.services.document.checksum_calculator import calculate_sha256
from app.services.document.file_validator import FileValidator, sanitize_filename
from app.services.document.loaders.loader_registry import LoaderRegistry
from app.services.document.storage_service import StorageService
from app.services.document.text_cleaner import TextCleaner
from app.services.ingestion.document_chunker import DocumentChunker

logger = structlog.get_logger(__name__)


@dataclass
class ProcessingSummary:
    """Result of a document ingestion run."""
    document_id: str
    filename: str
    total_chunks: int
    status: str
    is_duplicate: bool = False
    existing_document_id: str | None = None
    error: str | None = None


class IngestionPipeline:
    """
    Orchestrates the full document ingestion workflow.

    Pipeline stages (in order):
    1. Validate file
    2. Calculate SHA-256 checksum
    3. Check for duplicate
    4. Store original file
    5. Create PostgreSQL document record
    6. Create ingestion job
    7. Load and extract text
    8. Clean extracted content
    9. Chunk cleaned content
    10. Generate embeddings
    11. Upsert to Qdrant
    12. Save chunks to PostgreSQL
    13. Update status to Indexed

    On any failure after step 10, partial Qdrant vectors are cleaned up
    and the job is marked Failed.
    """

    def __init__(
        self,
        embedding_provider: BaseEmbeddingProvider,
        vector_store: BaseVectorStore,
    ) -> None:
        settings = get_settings()
        self._embedding_provider = embedding_provider
        self._vector_store = vector_store
        self._validator = FileValidator(
            max_size_bytes=settings.max_upload_size_bytes,
            allowed_extensions=settings.allowed_extensions,
        )
        self._storage = StorageService(settings.storage_path)
        self._loader = LoaderRegistry()
        self._cleaner = TextCleaner()
        self._chunker = DocumentChunker(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
        )

    async def ingest(
        self,
        filename: str,
        content: bytes,
        category: str | None = None,
    ) -> ProcessingSummary:
        """
        Run the full ingestion pipeline for an uploaded file.

        Args:
            filename: Original filename from the upload.
            content: Raw file bytes.
            category: Optional knowledge category tag.

        Returns:
            ProcessingSummary with document_id, chunk count, and final status.
        """
        start_time = time.monotonic()

        # --- Stage 1: Validate ---
        ext = self._validator.validate(filename, content)
        safe_filename = sanitize_filename(filename)

        # --- Stage 2: Checksum ---
        file_hash = calculate_sha256(content)

        # --- Stage 3–13: Run inside a DB session ---
        async with get_db_session() as session:
            doc_repo = DocumentRepository(session)
            job_repo = IngestionJobRepository(session)

            # --- Stage 3: Duplicate check ---
            existing = await doc_repo.find_by_hash(file_hash)
            if existing is not None:
                logger.info(
                    "Duplicate document detected",
                    filename=filename,
                    existing_id=str(existing.id),
                )
                return ProcessingSummary(
                    document_id=str(existing.id),
                    filename=filename,
                    total_chunks=existing.total_chunks,
                    status=existing.processing_status,
                    is_duplicate=True,
                    existing_document_id=str(existing.id),
                )

            # --- Stage 4: Store file ---
            doc_id = str(uuid.uuid4())
            storage_path = await self._storage.store(content, safe_filename, doc_id)

            # --- Stage 5: Create document record ---
            doc = await doc_repo.create_document(
                filename=safe_filename,
                file_hash=file_hash,
                file_type=ext,
                file_size=len(content),
                storage_path=str(storage_path),
                category=category,
            )
            # Override with our predetermined doc_id
            # (create_document generates its own UUID, use that)
            doc_id = str(doc.id)

            # --- Stage 6: Create ingestion job ---
            job = await job_repo.create_job(doc_id)
            job_id = str(job.id)

            await doc_repo.update_status(doc_id, "queued")

        # --- Stages 7–12: Extraction, chunking, embedding (outside transaction) ---
        document_id = doc_id
        total_chunks = 0

        try:
            async with get_db_session() as session:
                doc_repo = DocumentRepository(session)
                job_repo = IngestionJobRepository(session)

                await doc_repo.update_status(document_id, "processing")
                await job_repo.update_status(job_id, "processing")
                await job_repo.increment_attempts(job_id)

            # --- Stage 7: Load and extract text ---
            pages = await _run_in_executor(
                self._loader.load, Path(storage_path)
            )

            logger.info(
                "Document loaded",
                filename=safe_filename,
                pages=len(pages),
            )

            # --- Stage 8: Clean text ---
            for page in pages:
                page.content = self._cleaner.clean(page.content)
            pages = [p for p in pages if p.content.strip()]

            # --- Stage 9: Chunk ---
            chunks = self._chunker.chunk_pages(
                pages=pages,
                document_id=document_id,
                document_name=safe_filename,
                document_type=ext,
                category=category,
            )
            total_chunks = len(chunks)
            logger.info("Document chunked", chunks=total_chunks, filename=safe_filename)

            if not chunks:
                raise IngestionError(f"No text content could be extracted from '{filename}'")

            # --- Stage 10: Generate embeddings ---
            async with get_db_session() as session:
                await IngestionJobRepository(session).update_status(job_id, "embedding")
                await DocumentRepository(session).update_status(document_id, "embedding")

            texts = [chunk.content for chunk in chunks]
            vectors = await self._embedding_provider.embed_texts(texts)

            embed_duration = time.monotonic() - start_time
            logger.info(
                "Embeddings generated",
                count=len(vectors),
                duration_s=round(embed_duration, 2),
            )

            # --- Stage 11: Ensure collection and upsert vectors ---
            await self._vector_store.ensure_collection_exists(
                self._embedding_provider.dimension
            )

            vector_points = [
                VectorPoint(
                    id=chunk.chunk_id,
                    vector=vectors[i],
                    payload=chunk.to_payload(),
                )
                for i, chunk in enumerate(chunks)
            ]
            await self._vector_store.upsert(vector_points)

            # --- Stage 12 & 13: Save to PostgreSQL, update status ---
            async with get_db_session() as session:
                doc_repo = DocumentRepository(session)
                job_repo = IngestionJobRepository(session)
                await doc_repo.save_chunks(chunks)
                await doc_repo.update_status(
                    document_id,
                    "indexed",
                    total_chunks=total_chunks,
                )
                await job_repo.update_status(job_id, "completed")

            total_duration = time.monotonic() - start_time
            logger.info(
                "Ingestion complete",
                document_id=document_id,
                filename=safe_filename,
                chunks=total_chunks,
                duration_s=round(total_duration, 2),
            )

            return ProcessingSummary(
                document_id=document_id,
                filename=safe_filename,
                total_chunks=total_chunks,
                status="indexed",
            )

        except Exception as e:
            error_msg = str(e)
            logger.error(
                "Ingestion failed",
                document_id=document_id,
                filename=safe_filename,
                error=error_msg,
            )

            # Compensation: clean up partial Qdrant vectors
            try:
                await self._vector_store.delete_by_document_id(document_id)
            except Exception as cleanup_err:
                logger.warning("Vector cleanup failed", error=str(cleanup_err))

            # Mark as failed in PostgreSQL
            try:
                async with get_db_session() as session:
                    doc_repo = DocumentRepository(session)
                    job_repo = IngestionJobRepository(session)
                    await doc_repo.update_status(
                        document_id, "failed", error_message=error_msg
                    )
                    await job_repo.update_status(
                        job_id, "failed", error_message=error_msg
                    )
            except Exception:
                pass  # Best-effort status update

            return ProcessingSummary(
                document_id=document_id,
                filename=safe_filename,
                total_chunks=0,
                status="failed",
                error=error_msg,
            )


async def _run_in_executor(fn, *args):
    """Run a sync function in a thread pool executor."""
    import asyncio
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, fn, *args)
