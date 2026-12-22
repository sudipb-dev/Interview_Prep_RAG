"""FastAPI application entry point."""
from __future__ import annotations

import uuid
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.exceptions import AssistantError
from app.core.logging import configure_logging
from app.core.tracing import configure_langsmith

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle."""
    settings = get_settings()
    configure_logging(
        log_level=settings.log_level,
        json_logs=not settings.debug,
    )
    configure_langsmith(
        api_key=settings.langsmith_api_key or None,
        project=settings.langsmith_project,
    )
    logger.info("Starting AI Interview Knowledge Assistant", version="1.0.0")

    # Ensure storage directory exists
    settings.storage_path_obj.mkdir(parents=True, exist_ok=True)

    yield

    logger.info("Shutting down AI Interview Knowledge Assistant")


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title="AI Interview Knowledge Assistant",
        description="RAG-powered interview preparation platform",
        version="1.0.0",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "DELETE", "PATCH", "PUT"],
        allow_headers=["Content-Type", "Authorization", "X-Request-ID"],
    )

    # Request ID middleware
    @app.middleware("http")
    async def request_id_middleware(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=request_id)
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    # Exception handlers
    @app.exception_handler(AssistantError)
    async def assistant_error_handler(request: Request, exc: AssistantError):
        request_id = structlog.contextvars.get_contextvars().get("request_id", "unknown")
        logger.warning(
            "Application error",
            error_code=exc.error_code,
            message=exc.message,
        )
        return JSONResponse(
            status_code=_error_code_to_status(exc.error_code),
            content={
                "error_code": exc.error_code,
                "message": exc.message,
                "request_id": request_id,
            },
        )

    @app.exception_handler(Exception)
    async def generic_error_handler(request: Request, exc: Exception):
        request_id = structlog.contextvars.get_contextvars().get("request_id", "unknown")
        logger.exception("Unexpected error", exc_info=exc)
        return JSONResponse(
            status_code=500,
            content={
                "error_code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred",
                "request_id": request_id,
            },
        )

    # Register API routers
    from app.api.v1 import health, documents, chat, conversations, search, admin
    app.include_router(health.router, prefix="/api/v1")
    app.include_router(documents.router, prefix="/api/v1")
    app.include_router(chat.router, prefix="/api/v1")
    app.include_router(conversations.router, prefix="/api/v1")
    app.include_router(search.router, prefix="/api/v1")
    app.include_router(admin.router, prefix="/api/v1")

    return app


def _error_code_to_status(error_code: str) -> int:
    mapping = {
        "VALIDATION_ERROR": 422,
        "INVALID_FILE_TYPE": 400,
        "FILE_TOO_LARGE": 400,
        "DUPLICATE_DOCUMENT": 409,
        "DOCUMENT_NOT_FOUND": 404,
        "CONVERSATION_NOT_FOUND": 404,
        "PROCESSING_IN_PROGRESS": 409,
        "INGESTION_FAILED": 500,
        "RETRIEVAL_ERROR": 500,
        "LLM_ERROR": 502,
    }
    return mapping.get(error_code, 500)


app = create_app()
