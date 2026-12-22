"""Reciprocal Rank Fusion (RRF) merger for hybrid search results."""
from __future__ import annotations

from app.integrations.base import SearchResult


def merge_rrf(
    list_a: list[SearchResult],
    list_b: list[SearchResult],
    k: int = 60,
) -> list[SearchResult]:
    """
    Merge two ranked lists using Reciprocal Rank Fusion.

    RRF score formula: score(d) = sum(1 / (rank(d, L) + k)) for each list L
    where rank is 1-indexed position in the ranked list.

    Args:
        list_a: First ranked list (e.g. dense search results).
        list_b: Second ranked list (e.g. keyword search results).
        k: Rank constant (default 60, as per original RRF paper).

    Returns:
        Merged list sorted by RRF score descending.
        Each result uses the method="hybrid" label.
    """
    scores: dict[str, float] = {}
    payloads: dict[str, dict] = {}

    for rank, result in enumerate(list_a, start=1):
        scores[result.chunk_id] = scores.get(result.chunk_id, 0.0) + 1.0 / (rank + k)
        payloads[result.chunk_id] = result.payload

    for rank, result in enumerate(list_b, start=1):
        scores[result.chunk_id] = scores.get(result.chunk_id, 0.0) + 1.0 / (rank + k)
        if result.chunk_id not in payloads:
            payloads[result.chunk_id] = result.payload

    merged = [
        SearchResult(
            chunk_id=chunk_id,
            score=score,
            payload=payloads[chunk_id],
            retrieval_method="hybrid",
        )
        for chunk_id, score in scores.items()
    ]

    return sorted(merged, key=lambda r: r.score, reverse=True)


def deduplicate(results: list[SearchResult]) -> list[SearchResult]:
    """
    Remove duplicate results by chunk_id, keeping the highest-scored occurrence.

    Input is assumed to be sorted by score descending.
    """
    seen: set[str] = set()
    unique: list[SearchResult] = []
    for result in results:
        if result.chunk_id not in seen:
            seen.add(result.chunk_id)
            unique.append(result)
    return unique
