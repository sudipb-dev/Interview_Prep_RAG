"""XLSX document loader using openpyxl."""
from __future__ import annotations

from pathlib import Path

from app.core.exceptions import IngestionError
from app.integrations.base import BaseDocumentLoader, DocumentPage


class XlsxLoader(BaseDocumentLoader):
    """Loads XLSX documents, one DocumentPage per sheet."""

    @property
    def supported_extensions(self) -> list[str]:
        return ["xlsx"]

    def load(self, file_path: Path) -> list[DocumentPage]:
        """Extract data from each worksheet as text."""
        try:
            import openpyxl  # type: ignore

            wb = openpyxl.load_workbook(str(file_path), read_only=True, data_only=True)
            pages: list[DocumentPage] = []

            for sheet_num, sheet_name in enumerate(wb.sheetnames, start=1):
                ws = wb[sheet_name]
                rows: list[str] = []

                for row in ws.iter_rows(values_only=True):
                    row_text = " | ".join(
                        str(cell) for cell in row if cell is not None
                    )
                    if row_text.strip():
                        rows.append(row_text)

                content = "\n".join(rows)
                if content.strip():
                    pages.append(
                        DocumentPage(
                            page_number=sheet_num,
                            content=content.strip(),
                            section_name=sheet_name,
                        )
                    )

            wb.close()
            return pages
        except Exception as e:
            raise IngestionError(f"Failed to load XLSX '{file_path.name}': {e}") from e
