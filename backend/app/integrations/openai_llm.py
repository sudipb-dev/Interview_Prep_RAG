"""OpenAI LLM provider."""
from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import structlog
from openai import AsyncOpenAI

from app.core.config import get_settings
from app.core.exceptions import LLMError
from app.integrations.base import BaseLLMProvider, TokenUsage

logger = structlog.get_logger(__name__)


class OpenAILLMProvider(BaseLLMProvider):
    """
    LLM provider using OpenAI's chat completion API.

    Supports both synchronous generation and streaming.
    Logs token usage and estimated cost for each request.
    """

    def __init__(self) -> None:
        settings = get_settings()
        self._client = AsyncOpenAI(api_key=settings.openai_api_key)
        self._model = settings.openai_model

    @property
    def model_name(self) -> str:
        return self._model

    async def generate(
        self,
        messages: list[dict[str, str]],
        **kwargs: Any,
    ) -> tuple[str, TokenUsage | None]:
        """
        Generate a chat completion.

        Returns:
            Tuple of (response_text, TokenUsage)
        Raises:
            LLMError on API failure.
        """
        try:
            response = await self._client.chat.completions.create(
                model=self._model,
                messages=messages,
                temperature=kwargs.get("temperature", 0.2),
                max_tokens=kwargs.get("max_tokens", 2048),
            )

            content = response.choices[0].message.content or ""
            usage = None

            if response.usage:
                usage = TokenUsage(
                    prompt_tokens=response.usage.prompt_tokens,
                    completion_tokens=response.usage.completion_tokens,
                )
                logger.info(
                    "LLM tokens used",
                    model=self._model,
                    prompt_tokens=usage.prompt_tokens,
                    completion_tokens=usage.completion_tokens,
                    estimated_cost=round(usage.estimated_cost_usd(self._model), 6),
                )

            return content, usage
        except Exception as e:
            logger.error("LLM generation error", model=self._model, error=str(e))
            raise LLMError(f"OpenAI API error: {e}") from e

    async def stream(
        self,
        messages: list[dict[str, str]],
        **kwargs: Any,
    ) -> AsyncIterator[str]:
        """
        Stream tokens from a chat completion.

        Yields individual token strings as they arrive.
        """
        try:
            stream = await self._client.chat.completions.create(
                model=self._model,
                messages=messages,
                temperature=kwargs.get("temperature", 0.2),
                max_tokens=kwargs.get("max_tokens", 2048),
                stream=True,
            )

            async for chunk in stream:
                delta = chunk.choices[0].delta.content if chunk.choices else None
                if delta:
                    yield delta
        except Exception as e:
            logger.error("LLM stream error", model=self._model, error=str(e))
            raise LLMError(f"OpenAI streaming error: {e}") from e
