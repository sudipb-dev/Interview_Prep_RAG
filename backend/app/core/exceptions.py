"""Application exception hierarchy."""
from __future__ import annotations


class AssistantError(Exception):
    """Base exception for all application errors."""

    def __init__(self, message: str, error_code: str = "INTERNAL_ERROR") -> None:
        super().__init__(message)
        self.message = message
        self.error_code = error_code


class ValidationError(AssistantError):
    def __init__(self, message: str) -> None:
        super().__init__(message, "VALIDATION_ERROR")


class InvalidFileTypeError(AssistantError):
    def __init__(self, message: str) -> None:
        super().__init__(message, "INVALID_FILE_TYPE")


class FileTooLargeError(AssistantError):
    def __init__(self, message: str) -> None:
        super().__init__(message, "FILE_TOO_LARGE")


class DuplicateDocumentError(AssistantError):
    def __init__(self, existing_id: str) -> None:
        super().__init__(f"Duplicate document. Existing ID: {existing_id}", "DUPLICATE_DOCUMENT")
        self.existing_id = existing_id


class DocumentNotFoundError(AssistantError):
    def __init__(self, document_id: str) -> None:
        super().__init__(f"Document not found: {document_id}", "DOCUMENT_NOT_FOUND")


class ConversationNotFoundError(AssistantError):
    def __init__(self, conversation_id: str) -> None:
        super().__init__(f"Conversation not found: {conversation_id}", "CONVERSATION_NOT_FOUND")


class IngestionError(AssistantError):
    def __init__(self, message: str) -> None:
        super().__init__(message, "INGESTION_FAILED")


class RetrievalError(AssistantError):
    def __init__(self, message: str) -> None:
        super().__init__(message, "RETRIEVAL_ERROR")


class LLMError(AssistantError):
    def __init__(self, message: str) -> None:
        super().__init__(message, "LLM_ERROR")


class ProcessingInProgressError(AssistantError):
    def __init__(self, document_id: str) -> None:
        super().__init__(
            f"Document {document_id} is already being processed",
            "PROCESSING_IN_PROGRESS",
        )
