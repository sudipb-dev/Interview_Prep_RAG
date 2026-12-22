"""IngestionJob repository."""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ingestion_job import IngestionJob


class IngestionJobRepository:
    """CRUD operations for IngestionJob."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create_job(self, document_id: uuid.UUID | str) -> IngestionJob:
        """Create a new ingestion job in 'queued' status."""
        job = IngestionJob(
            document_id=uuid.UUID(str(document_id)),
            status="queued",
            attempts=0,
        )
        self._session.add(job)
        await self._session.flush()
        await self._session.refresh(job)
        return job

    async def update_status(
        self,
        job_id: uuid.UUID | str,
        status: str,
        error_message: str | None = None,
    ) -> None:
        """Update job status and optionally record an error message."""
        job_uuid = uuid.UUID(str(job_id))
        values: dict = {"status": status}
        if status == "processing":
            values["started_at"] = datetime.utcnow()
        if status in ("completed", "failed"):
            values["completed_at"] = datetime.utcnow()
        if error_message is not None:
            values["error_message"] = error_message
        await self._session.execute(
            update(IngestionJob).where(IngestionJob.id == job_uuid).values(**values)
        )

    async def increment_attempts(self, job_id: uuid.UUID | str) -> None:
        """Increment the attempts counter by 1."""
        job_uuid = uuid.UUID(str(job_id))
        await self._session.execute(
            update(IngestionJob)
            .where(IngestionJob.id == job_uuid)
            .values(attempts=IngestionJob.attempts + 1)
        )

    async def get_job_by_document(
        self,
        document_id: uuid.UUID | str,
    ) -> IngestionJob | None:
        """Return the most recent ingestion job for a document, or None."""
        doc_uuid = uuid.UUID(str(document_id))
        result = await self._session.execute(
            select(IngestionJob)
            .where(IngestionJob.document_id == doc_uuid)
            .order_by(IngestionJob.created_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def list_jobs(
        self,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[IngestionJob], int]:
        """Return paginated ingestion jobs, optionally filtered by status."""
        query = select(IngestionJob)
        count_query = select(func.count(IngestionJob.id))

        if status:
            query = query.where(IngestionJob.status == status)
            count_query = count_query.where(IngestionJob.status == status)

        total_result = await self._session.execute(count_query)
        total = total_result.scalar_one()

        offset = (page - 1) * page_size
        query = query.order_by(IngestionJob.created_at.desc()).offset(offset).limit(page_size)
        result = await self._session.execute(query)
        jobs = list(result.scalars().all())
        return jobs, total
