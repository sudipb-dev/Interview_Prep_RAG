"""DOCX document loader using python-docx."""
from __future__ import annotations

from pathlib import Path

from app.core.exceptions import IngestionError
from app.integrations.base import BaseDocumentLoader, DocumentPage


class DocxLoader(BaseDocumentLoader):
    """Loads DOCX documents, preserving heading structure."""

    @property
    def supported_extensions(self) -> list[str]:
        return ["docx"]

    def load(self, file_path: Path) -> list[DocumentPage]:
        """Extract text from a DOCX, grouping paragraphs by heading sections."""
        try:
            from docx import Document  # type: ignore

            doc = Document(str(file_path))
            sections: list[DocumentPage] = []
            current_section = ""
            current_heading = None
            page_num = 1

            for para in doc.paragraphs:
                if not para.text.strip():
                    continue

                # Detect headings
                if para.style.name.startswith("Heading"):
                    # Save accumulated section if non-empty
                    if current_section.strip():
                        sections.append(
                            DocumentPage(
                                page_number=page_num,
                                content=current_section.strip(),
                                section_name=current_heading,
                            )
                        )
                    current_heading = para.text.strip()
                    current_section = ""
                    page_num += 1
                else:
                    current_section += para.text + "\n"

            # Append remaining content
            if current_section.strip():
                sections.append(
                    DocumentPage(
                        page_number=page_num,
                        content=current_section.strip(),
                        section_name=current_heading,
                    )
                )

            # If no sections found, return as single page
            if not sections:
                full_text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
                if full_text:
                    sections = [DocumentPage(page_number=1, content=full_text)]

            return sections
        except Exception as e:
            raise IngestionError(f"Failed to load DOCX '{file_path.name}': {e}") from e
