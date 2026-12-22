"""Conversation API schemas."""
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.citations import CitationSchema


class CreateConversationRequest(BaseModel):
    title: str = Field(default="New Conversation", max_length=500)


class ConversationSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    created_at: datetime
    updated_at: datetime


class MessageSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    role: str
    content: str
    answer_mode: str | None = None
    citations: list[CitationSchema] | None = None
    created_at: datetime


class ConversationDetail(ConversationSummary):
    messages: list[MessageSchema]
