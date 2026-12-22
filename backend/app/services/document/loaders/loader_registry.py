"""Registry mapping file extensions to loader instances."""
from __future__ import annotations

from pathlib import Path

from app.core.exceptions import InvalidFileTypeError, IngestionError
from app.integrations.base import BaseDocumentLoader, DocumentPage
from app.services.document.loaders.docx_loader import DocxLoader
from app.services.document.loaders.pdf_loader import PDFLoader
from app.services.document.loaders.pptx_loader import PptxLoader
from app.services.document.loaders.text_loader import TextLoader
from app.services.document.loaders.xlsx_loader import XlsxLoader


class LoaderRegistry:
    """Maps file extensions to their document loader implementations."""

    def __init__(self) -> None:
        self._loaders: dict[str, BaseDocumentLoader] = {}
        # Register default loaders
        for loader in [PDFLoader(), DocxLoader(), PptxLoader(), XlsxLoader(), TextLoader()]:
            for ext in loader.supported_extensions:
                self._loaders[ext] = loader

    def register(self, loader: BaseDocumentLoader) -> None:
        """Register a custom loader for its supported extensions."""
        for ext in loader.supported_extensions:
            self._loaders[ext] = loader

    def get_loader(self, extension: str) -> BaseDocumentLoader:
        """Return loader for the given extension. Raises InvalidFileTypeError if none found."""
        loader = self._loaders.get(extension.lower())
        if loader is None:
            raise InvalidFileTypeError(
                f"No loader registered for extension '.{extension}'"
            )
        return loader

    def load(self, file_path: Path) -> list[DocumentPage]:
        """Dispatch to the appropriate loader based on file extension."""
        ext = file_path.suffix.lstrip(".").lower()
        loader = self.get_loader(ext)
        return loader.load(file_path)
