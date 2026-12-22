"""PDF document loader using PyMuPDF."""
from __future__ import annotations

from pathlib import Path

from app.core.exceptions import IngestionError
from app.integrations.base import BaseDocumentLoader, DocumentPage


class PDFLoader(BaseDocumentLoader):
    """Loads PDF documents using PyMuPDF, preserving page numbers."""

    @property
    def supported_extensions(self) -> list[str]:
        return ["pdf"]

    def load(self, file_path: Path) -> list[DocumentPage]:
        """Extract text from each page of a PDF."""
        try:
            import fitz  # PyMuPDF

            doc = fitz.open(str(file_path))
            pages: list[DocumentPage] = []

            for page_num in range(len(doc)):
                page = doc[page_num]
                text = page.get_text("text")
                if not text or not text.strip():
                    continue
                pages.append(
                    DocumentPage(
                        page_number=page_num + 1,  # 1-indexed
                        content=text,
                        section_name=None,
                    )
                )
            doc.close()
            return pages
        except ImportError:
            # Fallback to pypdf
            return self._load_with_pypdf(file_path)
        except Exception as e:
            raise IngestionError(f"Failed to load PDF '{file_path.name}': {e}") from e

    def _load_with_pypdf(self, file_path: Path) -> list[DocumentPage]:
        """Fallback PDF loader using pypdf."""
        try:
            from pypdf import PdfReader

            reader = PdfReader(str(file_path))
            pages: list[DocumentPage] = []
            for i, page in enumerate(reader.pages):
                text = page.extract_text() or ""
                if text.strip():
                    pages.append(DocumentPage(page_number=i + 1, content=text))
            return pages
        except Exception as e:
            raise IngestionError(f"Failed to load PDF '{file_path.name}' with pypdf: {e}") from e
