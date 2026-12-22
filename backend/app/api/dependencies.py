"""FastAPI dependency injection factories for shared services."""
from __future__ import annotations

from functools import lru_cache

from app.integrations.base import BaseLLMProvider, BaseVectorStore
from app.integrations.openai_embedding import OpenAIEmbeddingProvider
from app.integrations.openai_llm import OpenAILLMProvider
from app.integrations.qdrant_client import QdrantVectorStore
from app.services.rag.rag_orchestrator import RAGOrchestrator
from app.services.retrieval.retrieval_engine import RetrievalEngine


@lru_cache(maxsize=1)
def _get_embedding_provider() -> OpenAIEmbeddingProvider:
    """Return a cached OpenAI embedding provider instance."""
    return OpenAIEmbeddingProvider()


@lru_cache(maxsize=1)
def _get_vector_store_instance() -> QdrantVectorStore:
    """Return a cached Qdrant vector store instance."""
    return QdrantVectorStore()


@lru_cache(maxsize=1)
def _get_llm_provider_instance() -> OpenAILLMProvider:
    """Return a cached OpenAI LLM provider instance."""
    return OpenAILLMProvider()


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
