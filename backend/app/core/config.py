"""Application configuration loaded from environment variables."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # OpenAI
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    openai_embedding_dimension: int = 1536

    # Database
    database_url: str = "postgresql+asyncpg://rag_user:rag_password@localhost:5432/rag_db"

    # Qdrant
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection_name: str = "interview_knowledge"

    # Storage
    storage_path: str = "/app/storage"

    # Upload limits
    max_upload_size_mb: int = 50
    allowed_extensions: List[str] = ["pdf", "docx", "txt", "md", "pptx", "csv", "xlsx"]

    # Chunking
    chunk_size: int = 1000
    chunk_overlap: int = 150

    # Retrieval
    retrieval_top_k: int = 10
    final_context_chunks: int = 6
    min_relevance_score: float = 0.0
    reranking_enabled: bool = False
    history_turns: int = 4

    # CORS
    cors_origins: List[str] = ["http://localhost:3000", "http://localhost:5173"]

    # LangSmith (optional)
    langsmith_api_key: str = ""
    langsmith_project: str = "ai-interview-assistant"

    # App
    debug: bool = False
    log_level: str = "INFO"

    @field_validator("storage_path")
    @classmethod
    def resolve_storage_path(cls, v: str) -> str:
        """Resolve storage path to absolute."""
        return str(Path(v).resolve())

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def storage_path_obj(self) -> Path:
        return Path(self.storage_path)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings singleton."""
    return Settings()
