"""Unit tests for CitationExtractor."""
import pytest
from app.integrations.base import SearchResult
from app.services.rag.citation_extractor import CitationExtractor


def make_chunk(
    chunk_id: str,
    document_name: str,
    content: str,
    score: float = 0.85,
    page: int | None = 1,
    section: str | None = None,
) -> SearchResult:
    return SearchResult(
        chunk_id=chunk_id,
        score=score,
        payload={
            "document_id": "test-doc",
            "document_name": document_name,
            "content": content,
            "page_number": page,
            "section_name": section,
        },
        retrieval_method="hybrid",
    )


class TestCitationExtractor:
    def setup_method(self):
        self.extractor = CitationExtractor()

    def test_empty_results_returns_empty(self):
        assert self.extractor.extract([]) == []

    def test_one_chunk_one_citation(self):
        chunk = make_chunk("c1", "Java.pdf", "HashMap uses chaining")
        citations = self.extractor.extract([chunk])
        assert len(citations) == 1
        assert citations[0].document_name == "Java.pdf"

    def test_citation_contains_excerpt(self):
        chunk = make_chunk("c1", "Java.pdf", "HashMap uses chaining for collision resolution")
        citations = self.extractor.extract([chunk])
        assert "HashMap" in citations[0].excerpt

    def test_long_content_truncated_to_300(self):
        long_content = "x" * 400
        chunk = make_chunk("c1", "doc.pdf", long_content)
        citations = self.extractor.extract([chunk])
        assert len(citations[0].excerpt) <= 303  # 300 + "..."

    def test_duplicate_chunks_deduplicated(self):
        chunk = make_chunk("c1", "Java.pdf", "Same content")
        citations = self.extractor.extract([chunk, chunk])
        assert len(citations) == 1

    def test_all_document_names_from_retrieved_chunks(self):
        """Citation document names must be a subset of retrieved chunk document names."""
        chunks = [
            make_chunk("c1", "Java.pdf", "HashMap internals"),
            make_chunk("c2", "Spring.pdf", "Auto-configuration"),
            make_chunk("c3", "Kafka.pdf", "Partitions"),
        ]
        citations = self.extractor.extract(chunks)
        retrieved_names = {c.document_name for c in chunks}
        citation_names = {c.document_name for c in citations}
        assert citation_names.issubset(retrieved_names)

    def test_relevance_score_rounded(self):
        chunk = make_chunk("c1", "doc.pdf", "content", score=0.123456789)
        citations = self.extractor.extract([chunk])
        assert citations[0].relevance_score == round(0.123456789, 4)

    def test_page_number_preserved(self):
        chunk = make_chunk("c1", "doc.pdf", "content", page=42)
        citations = self.extractor.extract([chunk])
        assert citations[0].page_number == 42

    def test_no_page_number_is_none(self):
        chunk = make_chunk("c1", "doc.pdf", "content", page=None)
        citations = self.extractor.extract([chunk])
        assert citations[0].page_number is None


class TestCitationSubsetProperty:
    """Property-style test: citation document names are always a subset of retrieved chunk names."""

    def test_citation_names_subset_of_input_names(self):
        extractor = CitationExtractor()
        chunks = [
            make_chunk(f"c{i}", f"Doc{i}.pdf", f"Content {i}")
            for i in range(10)
        ]
        citations = extractor.extract(chunks)
        input_names = {c.document_name for c in chunks}
        output_names = {c.document_name for c in citations}
        assert output_names.issubset(input_names), (
            f"Citations contained names not in retrieved chunks: {output_names - input_names}"
        )
