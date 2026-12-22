"""FastAPI exception handlers."""
from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse

from app.core.exceptions import (
    AssistantError,
    ConversationNotFoundError,
    DocumentNotFoundError,
    DuplicateDocumentError,
    FileTooLargeError,
    IngestionError,
    InvalidFileTypeError,
    LLMError,
    ProcessingInProgressError,
    RetrievalError,
    ValidationError,
)

STATUS_MAP: dict[type, int] = {
    InvalidFileTypeError: 400,
    FileTooLargeError: 400,
    ValidationError: 400,
    DuplicateDocumentError: 409,
    DocumentNotFoundError: 404,
    ConversationNotFoundError: 404,
    ProcessingInProgressError: 409,
    IngestionError: 500,
    RetrievalError: 500,
    LLMError: 502,
}


def get_status_code(exc: AssistantError) -> int:
    return STATUS_MAP.get(type(exc), 500)
