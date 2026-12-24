import pytest

from rag.search import rrf
from rag.store import ScoredChunk


def chunk(id, **scores):
    return ScoredChunk(id, f"{id}.md", "t", None, "h", "x", **scores)


def test_rrf_ranks_chunks_found_by_both_searches_first_and_keeps_both_scores():
    dense = [chunk(1, dense_sim=0.9), chunk(2, dense_sim=0.8), chunk(3, dense_sim=0.7)]
    lexical = [chunk(3, lexical_rank=0.5), chunk(4, lexical_rank=0.4)]

    fused = rrf(dense, lexical, k=60)

    assert [c.id for c in fused] == [3, 1, 2, 4]  # 2 and 4 tie at 1/62; first list wins
    top = fused[0]
    assert top.dense_sim == 0.7 and top.lexical_rank == 0.5
    assert top.rrf == pytest.approx(1 / 63 + 1 / 61)
    assert fused[1].rrf == pytest.approx(1 / 61)


def test_rrf_of_empty_lists_is_empty():
    assert rrf([], []) == []
