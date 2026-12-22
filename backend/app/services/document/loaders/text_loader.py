"""Text-based document loader (TXT, MD, CSV)."""
from __future__ import annotations

from pathlib import Path

from app.core.exceptions import IngestionError
from app.integrations.base import BaseDocumentLoader, DocumentPage


class TextLoader(BaseDocumentLoader):
    """Loads plain text, Markdown, and CSV files as single-page documents."""

    @property
    def supported_extensions(self) -> list[str]:
        return ["txt", "md", "csv"]

    def load(self, file_path: Path) -> list[DocumentPage]:
        """Read the entire file as a single DocumentPage."""
        try:
            content = file_path.read_text(encoding="utf-8", errors="replace")
            if not content.strip():
                return []
            return [DocumentPage(page_number=1, content=content)]
        except Exception as e:
            raise IngestionError(f"Failed to load '{file_path.name}': {e}") from e
