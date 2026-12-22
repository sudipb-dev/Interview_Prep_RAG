"""Citation extractor — builds verified citations from retrieved chunks."""
from __future__ import annotations

from app.integrations.base import Citation, SearchResult


class CitationExtractor:
    """
    Builds citation objects from retrieved document chunks.

    IMPORTANT: Citations are constructed ONLY from actual retrieved chunks.
    This class NEVER fabricates or guesses document names, page numbers,
    or section headings.
    """

    def extract(self, results: list[SearchResult]) -> list[Citation]:
        """
        Build a list of Citations from retrieved search results.

        Each retrieved chunk produces exactly one citation.
        Citations inherit document_name, page_number, section_name,
        and an excerpt from the chunk content.

        Args:
            results: Retrieved and ranked search results.

        Returns:
            List of Citation objects, one per unique retrieved chunk.
        """
        citations: list[Citation] = []
        seen_chunk_ids: set[str] = set()

        for result in results:
            if result.chunk_id in seen_chunk_ids:
                continue
            seen_chunk_ids.add(result.chunk_id)

            # Build a short excerpt (first 300 characters)
            content = result.content
            excerpt = content[:300].rstrip()
            if len(content) > 300:
                excerpt += "..."

            citation = Citation(
                document_name=result.document_name or "Unknown Document",
                page_number=result.page_number,
                section_name=result.section_name,
                excerpt=excerpt,
                relevance_score=round(result.score, 4),
            )
            citations.append(citation)

        return citations
