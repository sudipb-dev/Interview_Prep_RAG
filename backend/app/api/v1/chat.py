"""Chat API endpoints."""
from __future__ import annotations

import json
import uuid
from typing import AsyncIterator

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_llm_provider, get_rag_orchestrator, get_retrieval_engine
from app.core.database import get_db
from app.schemas.chat import ChatRequest, ChatResponse, TokenUsageSchema
from app.schemas.citations import CitationSchema
from app.services.conversation.conversation_service import ConversationService
from app.services.rag.citation_extractor import CitationExtractor
from app.services.rag.context_builder import ContextBuilder
from app.services.rag.prompt_builder import PromptBuilder
from app.services.rag.rag_orchestrator import RAGOrchestrator
from app.services.retrieval.retrieval_engine import RetrievalEngine

router = APIRouter(tags=["Chat"])


@router.post("/chat/ask", response_model=ChatResponse)
async def ask(
    request: ChatRequest,
    orchestrator: RAGOrchestrator = Depends(get_rag_orchestrator),
):
    """Submit a question and get a grounded answer with citations."""
    response = await orchestrator.answer(
        query=request.query,
        conversation_id=str(request.conversation_id) if request.conversation_id else None,
        answer_mode=request.answer_mode,
        filters=request.filters,
    )

    token_usage = None
    if response.prompt_tokens is not None:
        token_usage = TokenUsageSchema(
            prompt_tokens=response.prompt_tokens,
            completion_tokens=response.completion_tokens or 0,
            total_tokens=(response.prompt_tokens or 0) + (response.completion_tokens or 0),
            estimated_cost_usd=response.estimated_cost_usd,
        )

    return ChatResponse(
        answer=response.answer,
        citations=[
            CitationSchema(
                document_name=c.document_name,
                page_number=c.page_number,
                section_name=c.section_name,
                excerpt=c.excerpt,
                relevance_score=c.relevance_score,
            )
            for c in response.citations
        ],
        answer_mode=response.answer_mode,
        conversation_id=uuid.UUID(response.conversation_id),
        abstained=response.abstained,
        token_usage=token_usage,
    )


@router.post("/chat/stream")
async def stream_chat(
    request: ChatRequest,
    llm_provider=Depends(get_llm_provider),
    retrieval_engine: RetrievalEngine = Depends(get_retrieval_engine),
    db: AsyncSession = Depends(get_db),
):
    """Stream a chat response using Server-Sent Events."""

    async def generate() -> AsyncIterator[str]:
        # Resolve conversation
        conv_service = ConversationService(db)
        if request.conversation_id:
            conv = await conv_service.get_conversation(request.conversation_id)
            conv_id = str(conv.id)
        else:
            conv = await conv_service.create_conversation()
            conv_id = str(conv.id)

        # Retrieve chunks
        chunks = await retrieval_engine.retrieve(request.query, request.filters)

        # Build context and messages
        context = ContextBuilder().build(chunks)
        system_prompt = PromptBuilder().build_system_prompt(context, request.answer_mode)
        history = await conv_service.get_history(conv_id)
        messages = PromptBuilder().build_messages(system_prompt, history, request.query)

        if not chunks:
            # Stream abstention response
            from app.services.rag.answer_generator import ABSTENTION_RESPONSE
            yield f"data: {json.dumps({'type': 'token', 'content': ABSTENTION_RESPONSE})}\n\n"
            yield f"data: {json.dumps({'type': 'citations', 'citations': []})}\n\n"
            yield f"data: {json.dumps({'type': 'done'})}\n\n"
            return

        # Stream LLM tokens
        full_answer = ""
        async for token in llm_provider.stream(messages):
            full_answer += token
            yield f"data: {json.dumps({'type': 'token', 'content': token})}\n\n"

        # Extract citations and send
        citations = CitationExtractor().extract(chunks)
        citation_data = [
            {
                "document_name": c.document_name,
                "page_number": c.page_number,
                "section_name": c.section_name,
                "excerpt": c.excerpt,
                "relevance_score": c.relevance_score,
            }
            for c in citations
        ]
        yield f"data: {json.dumps({'type': 'citations', 'citations': citation_data})}\n\n"
        yield f"data: {json.dumps({'type': 'done'})}\n\n"

        # Save messages
        await conv_service.save_user_message(conv_id, request.query, request.answer_mode)
        await conv_service.save_assistant_message(
            conv_id, full_answer, request.answer_mode, citation_data
        )

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
