"""Chat API schemas."""
from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.citations import CitationSchema

AnswerModeType = str  # quick | detailed | deep_dive | interview | code


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=4096)
    conversation_id: UUID | None = None
    answer_mode: AnswerModeType = "detailed"
    filters: dict[str, str] | None = None


class TokenUsageSchema(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    estimated_cost_usd: float | None = None


class ChatResponse(BaseModel):
    answer: str
    citations: list[CitationSchema]
    answer_mode: str
    conversation_id: UUID
    abstained: bool
    token_usage: TokenUsageSchema | None = None
