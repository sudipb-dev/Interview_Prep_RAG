"""Builds formatted context blocks from retrieved document chunks."""
from __future__ import annotations

from app.integrations.base import SearchResult


_CONTEXT_TEMPLATE = """\
<context>
{chunks}
</context>"""

_CHUNK_TEMPLATE = """\
[Source {index}: {document_name}{page_ref}{section_ref}]
{content}"""


class ContextBuilder:
    """
    Formats retrieved document chunks into a structured context block
    suitable for injection into the LLM system prompt.

    The <context> wrapper and [Source N: ...] labels help the LLM
    identify where each piece of information came from and prevent
    prompt injection from document content.
    """

    def build(self, results: list[SearchResult]) -> str:
        """
        Format retrieved results into the <context>...</context> block.

        Args:
            results: Retrieved and ranked search results.

        Returns:
            Formatted context string ready for prompt injection.
        """
        if not results:
            return "<context>\nNo relevant documents found.\n</context>"

        chunk_texts: list[str] = []
        for i, result in enumerate(results, start=1):
            page_ref = ""
            if result.page_number is not None:
                page_ref = f", page {result.page_number}"

            section_ref = ""
            if result.section_name:
                section_ref = f", section: {result.section_name}"

            chunk_text = _CHUNK_TEMPLATE.format(
                index=i,
                document_name=result.document_name or "Unknown",
                page_ref=page_ref,
                section_ref=section_ref,
                content=result.content,
            )
            chunk_texts.append(chunk_text)

        return _CONTEXT_TEMPLATE.format(chunks="\n\n".join(chunk_texts))
