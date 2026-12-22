"""Conversation and Message repository."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import ConversationNotFoundError
from app.models.conversation import Conversation, Message


class ConversationRepository:
    """CRUD operations for Conversation and Message."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create_conversation(self, title: str = "New Conversation") -> Conversation:
        """Create a new conversation."""
        conv = Conversation(title=title)
        self._session.add(conv)
        await self._session.flush()
        await self._session.refresh(conv)
        return conv

    async def get_conversation(self, conversation_id: uuid.UUID | str) -> Conversation:
        """Return conversation by ID. Raises ConversationNotFoundError if not found."""
        conv_uuid = uuid.UUID(str(conversation_id))
        result = await self._session.execute(
            select(Conversation)
            .where(Conversation.id == conv_uuid)
            .options(selectinload(Conversation.messages))
        )
        conv = result.scalar_one_or_none()
        if conv is None:
            raise ConversationNotFoundError(str(conversation_id))
        return conv

    async def list_conversations(
        self,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Conversation], int]:
        """Return paginated list of conversations."""
        count_result = await self._session.execute(
            select(func.count(Conversation.id))
        )
        total = count_result.scalar_one()

        offset = (page - 1) * page_size
        result = await self._session.execute(
            select(Conversation)
            .order_by(Conversation.updated_at.desc())
            .offset(offset)
            .limit(page_size)
        )
        conversations = list(result.scalars().all())
        return conversations, total

    async def delete_conversation(self, conversation_id: uuid.UUID | str) -> None:
        """Delete a conversation and all its messages (cascade)."""
        conv_uuid = uuid.UUID(str(conversation_id))
        await self._session.execute(
            delete(Conversation).where(Conversation.id == conv_uuid)
        )

    async def update_title(self, conversation_id: uuid.UUID | str, title: str) -> None:
        """Update the conversation title."""
        conv_uuid = uuid.UUID(str(conversation_id))
        await self._session.execute(
            update(Conversation)
            .where(Conversation.id == conv_uuid)
            .values(title=title, updated_at=datetime.utcnow())
        )

    async def save_message(
        self,
        conversation_id: uuid.UUID | str,
        role: str,
        content: str,
        answer_mode: str | None = None,
        citations: list[dict[str, Any]] | None = None,
    ) -> Message:
        """Add a message to a conversation."""
        conv_uuid = uuid.UUID(str(conversation_id))
        msg = Message(
            conversation_id=conv_uuid,
            role=role,
            content=content,
            answer_mode=answer_mode,
            citations=citations,
        )
        self._session.add(msg)
        # Bump conversation updated_at so list_conversations ordering stays current
        await self._session.execute(
            update(Conversation)
            .where(Conversation.id == conv_uuid)
            .values(updated_at=datetime.utcnow())
        )
        await self._session.flush()
        await self._session.refresh(msg)
        return msg

    async def get_messages(self, conversation_id: uuid.UUID | str) -> list[Message]:
        """Return all messages for a conversation in chronological order."""
        conv_uuid = uuid.UUID(str(conversation_id))
        result = await self._session.execute(
            select(Message)
            .where(Message.conversation_id == conv_uuid)
            .order_by(Message.created_at)
        )
        return list(result.scalars().all())

    async def get_last_n_turns(
        self,
        conversation_id: uuid.UUID | str,
        n: int = 4,
    ) -> list[Message]:
        """
        Return the last N turns (user+assistant pairs) from a conversation.
        Returns messages in chronological order.
        """
        conv_uuid = uuid.UUID(str(conversation_id))
        # Fetch last 2*n messages (each turn = user + assistant message)
        result = await self._session.execute(
            select(Message)
            .where(Message.conversation_id == conv_uuid)
            .order_by(Message.created_at.desc())
            .limit(n * 2)
        )
        messages = list(result.scalars().all())
        # Reverse to restore chronological order
        return list(reversed(messages))
