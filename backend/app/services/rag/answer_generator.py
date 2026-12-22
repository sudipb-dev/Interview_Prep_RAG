"""Answer generator using LLM with retrieved context."""
from __future__ import annotations

import structlog
from app.integrations.base import BaseLLMProvider, Citation, SearchResult, TokenUsage

logger = structlog.get_logger(__name__)

# Exact abstention phrase — the LLM is instructed to use this verbatim
ABSTENTION_RESPONSE = (
    "I could not find sufficient information in your uploaded documents "
    "to provide a reliable answer."
)


class AnswerGenerator:
    """
    Generates answers from retrieved context using the configured LLM provider.

    If no chunks are retrieved, returns the abstention response without
    calling the LLM (saves tokens and prevents hallucination).
    """

    def __init__(self, llm_provider: BaseLLMProvider) -> None:
        self._llm = llm_provider

    async def generate(
        self,
        messages: list[dict[str, str]],
        retrieved_chunks: list[SearchResult],
    ) -> tuple[str, TokenUsage | None]:
        """
        Generate an answer given the constructed message list and retrieved chunks.

        If retrieved_chunks is empty, returns the abstention response immediately
        without calling the LLM.

        Args:
            messages: Message list from PromptBuilder (system + history + query).
            retrieved_chunks: Chunks that were retrieved (may be empty).

        Returns:
            Tuple of (answer_text, token_usage).
        """
        if not retrieved_chunks:
            logger.info("No chunks retrieved — returning abstention response")
            return ABSTENTION_RESPONSE, None

        answer, usage = await self._llm.generate(messages)

        logger.info(
            "Answer generated",
            answer_length=len(answer),
            chunks_used=len(retrieved_chunks),
        )
        return answer, usage
