"""Conversation management service."""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConversationNotFoundError
from app.models.conversation import Conversation, Message
from app.repositories.conversation_repository import ConversationRepository
from app.schemas.conversations import ConversationDetail, ConversationSummary, MessageSchema


class ConversationService:
    """
    Business logic for creating, managing, and querying conversations.

    Uses ConversationRepository for all persistence operations.
    Ensures conversation isolation — message history from one conversation
    is never mixed into another.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._repo = ConversationRepository(session)

    async def create_conversation(self, title: str = "New Conversation") -> Conversation:
        """Create a new conversation with the given title."""
        return await self._repo.create_conversation(title)

    async def get_conversation(self, conversation_id: str | uuid.UUID) -> Conversation:
        """
        Return a conversation with its messages loaded.
        Raises ConversationNotFoundError if not found.
        """
        return await self._repo.get_conversation(conversation_id)

    async def list_conversations(
        self,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Conversation], int]:
        """Return paginated list of conversations, most recently updated first."""
        return await self._repo.list_conversations(page, page_size)

    async def delete_conversation(self, conversation_id: str | uuid.UUID) -> None:
        """Delete a conversation and all its messages."""
        # Verify it exists first
        await self._repo.get_conversation(conversation_id)
        await self._repo.delete_conversation(conversation_id)

    async def rename_conversation(
        self,
        conversation_id: str | uuid.UUID,
        title: str,
    ) -> None:
        """Rename a conversation."""
        await self._repo.update_title(conversation_id, title)

    async def save_user_message(
        self,
        conversation_id: str | uuid.UUID,
        content: str,
        answer_mode: str | None = None,
    ) -> Message:
        """Save a user message to the conversation."""
        return await self._repo.save_message(
            conversation_id=conversation_id,
            role="user",
            content=content,
            answer_mode=answer_mode,
        )

    async def save_assistant_message(
        self,
        conversation_id: str | uuid.UUID,
        content: str,
        answer_mode: str | None = None,
        citations: list[dict[str, Any]] | None = None,
    ) -> Message:
        """Save an assistant message with optional citations."""
        return await self._repo.save_message(
            conversation_id=conversation_id,
            role="assistant",
            content=content,
            answer_mode=answer_mode,
            citations=citations,
        )

    async def get_history(
        self,
        conversation_id: str | uuid.UUID,
        n_turns: int = 4,
    ) -> list[Message]:
        """
        Return the last n_turns turns of conversation history.

        A "turn" is one user message + one assistant response.
        Messages are returned in chronological order.
        """
        return await self._repo.get_last_n_turns(conversation_id, n_turns)

    async def get_all_messages(
        self,
        conversation_id: str | uuid.UUID,
    ) -> list[Message]:
        """Return all messages for a conversation in chronological order."""
        return await self._repo.get_messages(conversation_id)
