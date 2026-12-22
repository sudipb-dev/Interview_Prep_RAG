"""Health check endpoints."""
from __future__ import annotations

import sqlalchemy
from datetime import datetime, timezone

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.core.database import get_engine
from app.integrations.qdrant_client import QdrantVectorStore
from app.schemas.common import HealthResponse, ReadyResponse

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
async def health():
    """Basic health check — always returns 200 if the app is running."""
    return HealthResponse(
        status="ok",
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


@router.get("/health/ready", response_model=ReadyResponse)
async def ready():
    """Readiness check — verifies PostgreSQL and Qdrant are accessible."""
    postgres_status = "ok"
    qdrant_status = "ok"
    errors = []

    # Check PostgreSQL
    try:
        engine = get_engine()
        async with engine.connect() as conn:
            await conn.execute(sqlalchemy.text("SELECT 1"))
    except Exception as e:
        postgres_status = "error"
        errors.append(f"PostgreSQL: {e}")

    # Check Qdrant
    try:
        qdrant = QdrantVectorStore()
        await qdrant._client.get_collections()
        qdrant_status = "ok"
    except Exception as e:
        qdrant_status = "error"
        errors.append(f"Qdrant: {e}")

    overall = "ready" if not errors else "not_ready"
    return JSONResponse(
        status_code=200 if not errors else 503,
        content=ReadyResponse(
            status=overall,
            postgres=postgres_status,
            qdrant=qdrant_status,
            detail="; ".join(errors) if errors else None,
        ).model_dump(),
    )
