"""Conversation management API endpoints."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.citations import CitationSchema
from app.schemas.common import PagedResponse
from app.schemas.conversations import (
    ConversationDetail,
    ConversationSummary,
    CreateConversationRequest,
    MessageSchema,
)
from app.services.conversation.conversation_service import ConversationService

router = APIRouter(prefix="/conversations", tags=["Conversations"])


@router.get("", response_model=PagedResponse)
async def list_conversations(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """List all conversations, most recently updated first."""
    service = ConversationService(db)
    conversations, total = await service.list_conversations(page, page_size)
    items = [ConversationSummary.model_validate(conv) for conv in conversations]
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.post("", response_model=ConversationSummary, status_code=201)
async def create_conversation(
    request: CreateConversationRequest,
    db: AsyncSession = Depends(get_db),
):
    """Create a new conversation."""
    service = ConversationService(db)
    conv = await service.create_conversation(request.title)
    return ConversationSummary.model_validate(conv)


@router.get("/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(
    conversation_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get a conversation with its full message history."""
    service = ConversationService(db)
    conv = await service.get_conversation(conversation_id)
    messages = await service.get_all_messages(conversation_id)

    msg_schemas = []
    for msg in messages:
        citations = None
        if msg.citations:
            citations = [CitationSchema(**c) for c in msg.citations]
        msg_schemas.append(
            MessageSchema(
                id=msg.id,
                role=msg.role,
                content=msg.content,
                answer_mode=msg.answer_mode,
                citations=citations,
                created_at=msg.created_at,
            )
        )

    return ConversationDetail(
        id=conv.id,
        title=conv.title,
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        messages=msg_schemas,
    )


@router.delete("/{conversation_id}")
async def delete_conversation(
    conversation_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Delete a conversation and all its messages."""
    service = ConversationService(db)
    await service.delete_conversation(conversation_id)
    return {"message": "Conversation deleted"}
