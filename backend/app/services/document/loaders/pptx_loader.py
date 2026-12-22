"""PPTX document loader using python-pptx."""
from __future__ import annotations

from pathlib import Path

from app.core.exceptions import IngestionError
from app.integrations.base import BaseDocumentLoader, DocumentPage


class PptxLoader(BaseDocumentLoader):
    """Loads PPTX documents, one DocumentPage per slide."""

    @property
    def supported_extensions(self) -> list[str]:
        return ["pptx"]

    def load(self, file_path: Path) -> list[DocumentPage]:
        """Extract text from each slide of a PPTX."""
        try:
            from pptx import Presentation  # type: ignore

            prs = Presentation(str(file_path))
            pages: list[DocumentPage] = []

            for slide_num, slide in enumerate(prs.slides, start=1):
                texts: list[str] = []
                title = None

                for shape in slide.shapes:
                    if not shape.has_text_frame:
                        continue
                    if shape.shape_type == 13:  # Picture
                        continue
                    text = shape.text_frame.text.strip()
                    if not text:
                        continue
                    # First text box is typically the title
                    if title is None and hasattr(shape, "placeholder_format") and shape.placeholder_format:
                        if shape.placeholder_format.idx == 0:
                            title = text
                            continue
                    texts.append(text)

                content = "\n".join(texts)
                if title:
                    content = f"{title}\n\n{content}" if content else title

                if content.strip():
                    pages.append(
                        DocumentPage(
                            page_number=slide_num,
                            content=content.strip(),
                            section_name=title,
                        )
                    )

            return pages
        except Exception as e:
            raise IngestionError(f"Failed to load PPTX '{file_path.name}': {e}") from e
