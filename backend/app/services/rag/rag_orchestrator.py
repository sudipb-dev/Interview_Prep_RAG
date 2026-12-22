"""RAG Orchestrator — coordinates the full query-retrieval-generation pipeline."""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

import structlog

from app.core.config import get_settings
from app.core.database import get_db_session
from app.integrations.base import BaseLLMProvider, Citation
from app.services.conversation.conversation_service import ConversationService
from app.services.rag.answer_generator import AnswerGenerator, ABSTENTION_RESPONSE
from app.services.rag.citation_extractor import CitationExtractor
from app.services.rag.context_builder import ContextBuilder
from app.services.rag.prompt_builder import PromptBuilder
from app.services.retrieval.retrieval_engine import RetrievalEngine

logger = structlog.get_logger(__name__)


@dataclass
class RAGResponse:
    """Complete response from the RAG pipeline."""
    answer: str
    citations: list[Citation]
    answer_mode: str
    conversation_id: str
    abstained: bool
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    estimated_cost_usd: float | None = None


class RAGOrchestrator:
    """
    Coordinates the full RAG pipeline:

    1. Load conversation history
    2. Embed query
    3. Retrieve relevant chunks (hybrid search)
    4. Build context from retrieved chunks
    5. Build prompt (system + history + query)
    6. Generate answer (or return abstention)
    7. Extract citations from retrieved chunks
    8. Persist messages to conversation
    9. Return structured response

    Usage:
        orchestrator = RAGOrchestrator(llm_provider, retrieval_engine)
        response = await orchestrator.answer(
            query="How does HashMap work?",
            conversation_id="uuid-or-none",
            answer_mode="detailed",
        )
    """

    def __init__(
        self,
        llm_provider: BaseLLMProvider,
        retrieval_engine: RetrievalEngine,
    ) -> None:
        settings = get_settings()
        self._llm_provider = llm_provider
        self._retrieval = retrieval_engine
        self._answer_generator = AnswerGenerator(llm_provider)
        self._citation_extractor = CitationExtractor()
        self._context_builder = ContextBuilder()
        self._prompt_builder = PromptBuilder()
        self._history_turns = settings.history_turns

    async def answer(
        self,
        query: str,
        conversation_id: str | None = None,
        answer_mode: str = "detailed",
        filters: dict[str, Any] | None = None,
    ) -> RAGResponse:
        """
        Answer a user question using retrieved document context.

        Args:
            query: The user's question.
            conversation_id: UUID string of existing conversation (creates new if None).
            answer_mode: quick | detailed | deep_dive | interview | code
            filters: Optional Qdrant payload filters.

        Returns:
            RAGResponse with answer, citations, and conversation_id.
        """
        start_time = time.monotonic()

        # --- Step 1: Resolve / create conversation ---
        async with get_db_session() as session:
            conv_service = ConversationService(session)
            if conversation_id:
                conv = await conv_service.get_conversation(conversation_id)
            else:
                conv = await conv_service.create_conversation()
                conversation_id = str(conv.id)

        # --- Step 2: Load conversation history ---
        async with get_db_session() as session:
            history = await ConversationService(session).get_history(
                conversation_id, self._history_turns
            )

        # --- Steps 3–4: Retrieve relevant chunks ---
        retrieved_chunks = await self._retrieval.retrieve(query, filters)
        retrieval_duration = time.monotonic() - start_time

        logger.info(
            "Chunks retrieved",
            query_len=len(query),
            chunks=len(retrieved_chunks),
            retrieval_ms=round(retrieval_duration * 1000, 1),
        )

        # --- Step 5: Build context and prompt ---
        context = self._context_builder.build(retrieved_chunks)
        system_prompt = self._prompt_builder.build_system_prompt(context, answer_mode)
        messages = self._prompt_builder.build_messages(system_prompt, history, query)

        # --- Step 6: Generate answer ---
        llm_start = time.monotonic()
        answer, token_usage = await self._answer_generator.generate(
            messages=messages,
            retrieved_chunks=retrieved_chunks,
        )
        llm_duration = time.monotonic() - llm_start

        logger.info(
            "Answer generated",
            answer_mode=answer_mode,
            abstained=not bool(retrieved_chunks),
            llm_ms=round(llm_duration * 1000, 1),
            tokens=token_usage.total_tokens if token_usage else None,
        )

        # --- Step 7: Extract citations ---
        citations = self._citation_extractor.extract(retrieved_chunks)

        # --- Step 8: Persist messages ---
        citation_dicts = [
            {
                "document_name": c.document_name,
                "page_number": c.page_number,
                "section_name": c.section_name,
                "excerpt": c.excerpt,
                "relevance_score": c.relevance_score,
            }
            for c in citations
        ]

        async with get_db_session() as session:
            conv_service = ConversationService(session)
            await conv_service.save_user_message(
                conversation_id=conversation_id,
                content=query,
                answer_mode=answer_mode,
            )
            await conv_service.save_assistant_message(
                conversation_id=conversation_id,
                content=answer,
                answer_mode=answer_mode,
                citations=citation_dicts if citation_dicts else None,
            )

        return RAGResponse(
            answer=answer,
            citations=citations,
            answer_mode=answer_mode,
            conversation_id=conversation_id,
            abstained=not bool(retrieved_chunks),
            prompt_tokens=token_usage.prompt_tokens if token_usage else None,
            completion_tokens=token_usage.completion_tokens if token_usage else None,
            estimated_cost_usd=(
                round(token_usage.estimated_cost_usd(self._llm_provider.model_name), 6)
                if token_usage else None
            ),
        )
