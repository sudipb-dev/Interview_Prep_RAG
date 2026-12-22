"""Unit tests for RRF merger and deduplicator."""
import pytest
from app.integrations.base import SearchResult
from app.services.retrieval.rrf_merger import deduplicate, merge_rrf


def make_result(chunk_id: str, score: float, method: str = "dense") -> SearchResult:
    return SearchResult(
        chunk_id=chunk_id,
        score=score,
        payload={"document_id": "doc1", "document_name": "test.pdf", "content": f"Content of {chunk_id}"},
        retrieval_method=method,
    )


class TestMergeRRF:
    def test_single_list_preserved(self):
        results = [make_result("a", 0.9), make_result("b", 0.8), make_result("c", 0.7)]
        merged = merge_rrf(results, [])
        assert len(merged) == 3

    def test_merged_sorted_descending(self):
        list_a = [make_result("a", 0.9), make_result("b", 0.8)]
        list_b = [make_result("c", 0.95), make_result("d", 0.6)]
        merged = merge_rrf(list_a, list_b)
        scores = [r.score for r in merged]
        assert scores == sorted(scores, reverse=True)

    def test_overlap_increases_score(self):
        # Item appearing in both lists should score higher than item in one list only
        list_a = [make_result("shared", 0.9), make_result("only_a", 0.8)]
        list_b = [make_result("shared", 0.9), make_result("only_b", 0.8)]
        merged = merge_rrf(list_a, list_b)
        # Find shared and find only_a
        shared = next(r for r in merged if r.chunk_id == "shared")
        only_a = next(r for r in merged if r.chunk_id == "only_a")
        assert shared.score > only_a.score

    def test_rrf_formula_correct(self):
        # With k=60, rank 1 → score = 1/(1+60) = 1/61 ≈ 0.01639
        list_a = [make_result("x", 0.9)]
        merged = merge_rrf(list_a, [], k=60)
        expected = 1.0 / (1 + 60)
        assert abs(merged[0].score - expected) < 1e-10

    def test_all_results_appear_exactly_once(self):
        list_a = [make_result("a", 0.9), make_result("b", 0.8)]
        list_b = [make_result("b", 0.95), make_result("c", 0.7)]
        merged = merge_rrf(list_a, list_b)
        ids = [r.chunk_id for r in merged]
        assert len(ids) == len(set(ids))

    def test_method_set_to_hybrid(self):
        list_a = [make_result("a", 0.9)]
        list_b = [make_result("b", 0.8)]
        merged = merge_rrf(list_a, list_b)
        assert all(r.retrieval_method == "hybrid" for r in merged)


class TestDeduplicate:
    def test_unique_results_unchanged(self):
        results = [make_result("a", 0.9), make_result("b", 0.8)]
        assert deduplicate(results) == results

    def test_duplicates_removed(self):
        results = [
            make_result("a", 0.9),
            make_result("b", 0.8),
            make_result("a", 0.7),  # duplicate of "a"
        ]
        unique = deduplicate(results)
        ids = [r.chunk_id for r in unique]
        assert ids.count("a") == 1
        assert len(unique) == 2

    def test_first_occurrence_kept(self):
        results = [
            make_result("a", 0.9),
            make_result("a", 0.5),  # lower score
        ]
        unique = deduplicate(results)
        assert unique[0].score == 0.9
