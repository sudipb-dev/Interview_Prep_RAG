"""Ollama LLM provider using qwen2.5."""
from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

import httpx
import structlog

from app.core.config import get_settings
from app.core.exceptions import LLMError
from app.integrations.base import BaseLLMProvider, TokenUsage

logger = structlog.get_logger(__name__)


class OllamaLLMProvider(BaseLLMProvider):
    """
    LLM provider using Ollama's local chat completion API.

    Uses qwen2.5 by default.
    No API key required — runs entirely on local hardware.
    """

    def __init__(self) -> None:
        settings = get_settings()
        self._base_url = settings.ollama_base_url.rstrip("/")
        self._model = settings.ollama_model
        self._timeout = 600.0  # seconds — local inference can be slow

    @property
    def model_name(self) -> str:
        return self._model

    async def generate(
        self,
        messages: list[dict[str, str]],
        **kwargs: Any,
    ) -> tuple[str, TokenUsage | None]:
        """
        Generate a chat completion via Ollama.

        Returns:
            Tuple of (response_text, TokenUsage | None)
        """
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(
                    f"{self._base_url}/api/chat",
                    json={
                        "model": self._model,
                        "messages": messages,
                        "stream": False,
                        "options": {
                            "temperature": kwargs.get("temperature", 0.2),
                            "num_predict": kwargs.get("max_tokens", 1024),
                        },
                    },
                )
                response.raise_for_status()
                data = response.json()

            content = data.get("message", {}).get("content", "")

            # Ollama returns token counts in eval_count / prompt_eval_count
            usage = None
            if "eval_count" in data:
                usage = TokenUsage(
                    prompt_tokens=data.get("prompt_eval_count", 0),
                    completion_tokens=data.get("eval_count", 0),
                )
                logger.info(
                    "Ollama LLM tokens",
                    model=self._model,
                    prompt_tokens=usage.prompt_tokens,
                    completion_tokens=usage.completion_tokens,
                )

            return content, usage

        except httpx.HTTPStatusError as e:
            raise LLMError(f"Ollama LLM error: {e.response.status_code} {e.response.text}") from e
        except httpx.TimeoutException as e:
            raise LLMError(f"Ollama LLM timed out after {self._timeout}s. Try reducing context or use a faster model.") from e
        except Exception as e:
            raise LLMError(f"Ollama LLM failed ({type(e).__name__}): {e}") from e

    async def stream(
        self,
        messages: list[dict[str, str]],
        **kwargs: Any,
    ) -> AsyncIterator[str]:
        """
        Stream tokens from Ollama using the streaming chat API.

        Each chunk is yielded as a string token.
        """
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                async with client.stream(
                    "POST",
                    f"{self._base_url}/api/chat",
                    json={
                        "model": self._model,
                        "messages": messages,
                        "stream": True,
                        "options": {
                            "temperature": kwargs.get("temperature", 0.2),
                            "num_predict": kwargs.get("max_tokens", 1024),
                        },
                    },
                ) as response:
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if not line.strip():
                            continue
                        try:
                            chunk = json.loads(line)
                            token = chunk.get("message", {}).get("content", "")
                            if token:
                                yield token
                            if chunk.get("done"):
                                break
                        except json.JSONDecodeError:
                            continue
        except httpx.HTTPStatusError as e:
            raise LLMError(f"Ollama streaming error: {e.response.status_code}") from e
        except Exception as e:
            raise LLMError(f"Ollama streaming failed: {e}") from e
