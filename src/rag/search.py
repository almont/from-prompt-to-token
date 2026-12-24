"""Hybrid search (concept): fuse the keyword and embedding rankings."""

from dataclasses import replace

from rag.store import ScoredChunk


def rrf(*rankings: list[ScoredChunk], k: int = 60) -> list[ScoredChunk]:
    """Reciprocal Rank Fusion: score = sum of 1 / (k + rank) over the lists a chunk appears in.

    Uses only positions, so cosine similarity and ts_rank need no common scale.
    """
    fused: dict[int, ScoredChunk] = {}
    for ranking in rankings:
        for rank, chunk in enumerate(ranking, 1):
            seen = fused.get(chunk.id)
            if seen is None:
                seen = fused[chunk.id] = replace(chunk, rrf=0.0)
            seen.rrf += 1 / (k + rank)
            seen.dense_sim = seen.dense_sim if chunk.dense_sim is None else chunk.dense_sim
            seen.lexical_rank = seen.lexical_rank if chunk.lexical_rank is None else chunk.lexical_rank
    return sorted(fused.values(), key=lambda c: c.rrf, reverse=True)
