"""FastAPI dependency injection factories for shared services."""
from __future__ import annotations

from functools import lru_cache

from app.core.config import get_settings
from app.integrations.base import BaseLLMProvider, BaseVectorStore
from app.integrations.qdrant_client import QdrantVectorStore
from app.services.rag.rag_orchestrator import RAGOrchestrator
from app.services.retrieval.retrieval_engine import RetrievalEngine


def _make_embedding_provider():
    """Instantiate the configured embedding provider."""
    settings = get_settings()
    if settings.llm_provider == "openai":
        from app.integrations.openai_embedding import OpenAIEmbeddingProvider
        return OpenAIEmbeddingProvider()
    else:
        from app.integrations.ollama_embedding import OllamaEmbeddingProvider
        return OllamaEmbeddingProvider()


def _make_llm_provider():
    """Instantiate the configured LLM provider."""
    settings = get_settings()
    if settings.llm_provider == "openai":
        from app.integrations.openai_llm import OpenAILLMProvider
        return OpenAILLMProvider()
    else:
        from app.integrations.ollama_llm import OllamaLLMProvider
        return OllamaLLMProvider()


@lru_cache(maxsize=1)
def _get_embedding_provider():
    """Return a cached embedding provider instance."""
    return _make_embedding_provider()


@lru_cache(maxsize=1)
def _get_vector_store_instance() -> QdrantVectorStore:
    """Return a cached Qdrant vector store instance."""
    return QdrantVectorStore()


@lru_cache(maxsize=1)
def _get_llm_provider_instance():
    """Return a cached LLM provider instance."""
    return _make_llm_provider()


@lru_cache(maxsize=1)
def _get_retrieval_engine_instance() -> RetrievalEngine:
    """Return a cached retrieval engine instance."""
    return RetrievalEngine(
        embedding_provider=_get_embedding_provider(),
        vector_store=_get_vector_store_instance(),
    )


@lru_cache(maxsize=1)
def _get_rag_orchestrator_instance() -> RAGOrchestrator:
    """Return a cached RAG orchestrator instance."""
    return RAGOrchestrator(
        llm_provider=_get_llm_provider_instance(),
        retrieval_engine=_get_retrieval_engine_instance(),
    )


def get_vector_store() -> BaseVectorStore:
    """FastAPI dependency: return the vector store."""
    return _get_vector_store_instance()


def get_llm_provider() -> BaseLLMProvider:
    """FastAPI dependency: return the LLM provider."""
    return _get_llm_provider_instance()


def get_retrieval_engine() -> RetrievalEngine:
    """FastAPI dependency: return the retrieval engine."""
    return _get_retrieval_engine_instance()


def get_rag_orchestrator() -> RAGOrchestrator:
    """FastAPI dependency: return the RAG orchestrator."""
    return _get_rag_orchestrator_instance()
