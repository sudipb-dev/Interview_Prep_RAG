"""Optional LangSmith tracing configuration."""
from __future__ import annotations

import os

import structlog

logger = structlog.get_logger(__name__)


def configure_langsmith(
    api_key: str | None = None,
    project: str = "ai-interview-assistant",
) -> bool:
    """
    Configure LangSmith tracing if an API key is provided.

    Returns True if tracing was enabled, False otherwise.
    The application starts and operates normally when tracing is disabled.
    """
    if not api_key:
        logger.info("LangSmith tracing disabled (no API key configured)")
        return False

    try:
        os.environ["LANGCHAIN_API_KEY"] = api_key
        os.environ["LANGCHAIN_TRACING_V2"] = "true"
        os.environ["LANGCHAIN_PROJECT"] = project
        logger.info(
            "LangSmith tracing enabled",
            project=project,
        )
        return True
    except Exception as e:
        logger.warning(
            "Failed to configure LangSmith tracing",
            error=str(e),
        )
        return False
