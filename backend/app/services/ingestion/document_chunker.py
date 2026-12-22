"""Document chunking service using LangChain's RecursiveCharacterTextSplitter."""
from __future__ import annotations

import hashlib
import uuid
from datetime import datetime

try:
    from langchain.text_splitter import RecursiveCharacterTextSplitter
except ImportError:
    from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.integrations.base import Chunk, DocumentPage


class DocumentChunker:
    """
    Splits document pages into overlapping, token-bounded chunks.

    Uses LangChain's RecursiveCharacterTextSplitter with tiktoken for
    accurate token counting. Splits on paragraph/heading boundaries first,
    then sentences, then words as a last resort.

    Configuration:
        chunk_size: Approximate token count per chunk (default 1000)
        chunk_overlap: Token overlap between adjacent chunks (default 150)
    """

    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 150,
    ) -> None:
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

        # Use tiktoken for accurate token-based splitting
        # Falls back to character-based if tiktoken unavailable
        self._splitter = self._create_splitter()

    def _create_splitter(self) -> RecursiveCharacterTextSplitter:
        """Create the text splitter with token-based length function."""
        try:
            import tiktoken
            encoding = tiktoken.get_encoding("cl100k_base")

            def token_length(text: str) -> int:
                return len(encoding.encode(text))

            return RecursiveCharacterTextSplitter(
                chunk_size=self.chunk_size,
                chunk_overlap=self.chunk_overlap,
                length_function=token_length,
                separators=["\n\n", "\n", ". ", "! ", "? ", " ", ""],
                keep_separator=False,
            )
        except ImportError:
            # Fallback: approximate token count as chars / 4
            return RecursiveCharacterTextSplitter(
                chunk_size=self.chunk_size * 4,
                chunk_overlap=self.chunk_overlap * 4,
                separators=["\n\n", "\n", ". ", "! ", "? ", " ", ""],
                keep_separator=False,
            )

    def chunk_pages(
        self,
        pages: list[DocumentPage],
        document_id: str,
        document_name: str,
        document_type: str,
        category: str | None = None,
    ) -> list[Chunk]:
        """
        Convert a list of DocumentPages into a flat list of Chunks.

        Each chunk inherits the page_number and section_name from the
        page it was created from. Chunks are assigned sequential chunk_index
        values across the entire document.

        Args:
            pages: Extracted document pages.
            document_id: UUID string of the parent document.
            document_name: Original filename.
            document_type: File extension (pdf, docx, etc.)
            category: Optional category label.

        Returns:
            List of Chunk objects ready for embedding and storage.
        """
        chunks: list[Chunk] = []
        chunk_index = 0

        for page in pages:
            if not page.content or not page.content.strip():
                continue

            # Split the page content into sub-chunks
            texts = self._splitter.split_text(page.content)

            for text in texts:
                # Skip empty chunks
                cleaned = text.strip()
                if not cleaned:
                    continue

                # Deterministic chunk ID from document_id + content hash
                content_hash = hashlib.sha256(cleaned.encode("utf-8")).hexdigest()
                chunk_uuid = str(uuid.uuid5(
                    uuid.NAMESPACE_DNS,
                    f"{document_id}:{chunk_index}:{content_hash}",
                ))

                chunk = Chunk(
                    document_id=document_id,
                    document_name=document_name,
                    document_type=document_type,
                    chunk_id=chunk_uuid,
                    chunk_index=chunk_index,
                    content=cleaned,
                    content_hash=content_hash,
                    source=document_name,
                    created_at=datetime.utcnow(),
                    page_number=page.page_number,
                    section_name=page.section_name,
                    category=category,
                )
                chunks.append(chunk)
                chunk_index += 1

        return chunks

    def chunk_text(
        self,
        text: str,
        document_id: str,
        document_name: str,
        document_type: str,
        page_number: int | None = None,
        section_name: str | None = None,
        category: str | None = None,
    ) -> list[Chunk]:
        """
        Convenience method to chunk a single text string.
        Wraps it in a DocumentPage and delegates to chunk_pages.
        """
        page = DocumentPage(
            page_number=page_number,
            content=text,
            section_name=section_name,
        )
        return self.chunk_pages(
            pages=[page],
            document_id=document_id,
            document_name=document_name,
            document_type=document_type,
            category=category,
        )
