from collections.abc import Sequence

import pytest

from engine.retrieval import Hit
from engine.retrieval.hybrid import HybridIndex, reciprocal_rank_fusion


def hits(*ids: str) -> list[Hit]:
    return [Hit(i, 0.0) for i in ids]


def test_scores_are_summed_reciprocal_ranks() -> None:
    fused = reciprocal_rank_fusion([hits("a", "b"), hits("b", "c")], k=60)
    # b: 1/62 + 1/61, a: 1/61, c: 1/62
    assert [h.id for h in fused] == ["b", "a", "c"]
    assert fused[0].score == pytest.approx(1 / 62 + 1 / 61)
    assert fused[2].score == pytest.approx(1 / 62)


def test_agreement_beats_one_methods_favourite() -> None:
    # "x" is first in one list only; "y" is second in both.
    fused = reciprocal_rank_fusion([hits("x", "y"), hits("z", "y")])
    assert fused[0].id == "y"


def test_ties_break_by_id() -> None:
    assert [h.id for h in reciprocal_rank_fusion([hits("b"), hits("a")])] == ["a", "b"]


def test_empty_rankings_fuse_to_nothing() -> None:
    assert reciprocal_rank_fusion([[], []]) == []


class Fixed:
    def __init__(self, ids: Sequence[str]) -> None:
        self.ids = list(ids)
        self.asked_for: list[int] = []

    def search(self, query: str, k: int) -> list[Hit]:
        self.asked_for.append(k)
        return hits(*self.ids[:k])


def test_hybrid_searches_each_method_deeper_than_k() -> None:
    first, second = Fixed(["a", "b", "c"]), Fixed(["c", "b", "a"])
    result = HybridIndex(first, second, candidates=50).search("q", k=2)
    assert first.asked_for == second.asked_for == [50]
    # a and c score 1/61 + 1/63, just above b's 2/62; they tie, so a wins on id.
    assert [h.id for h in result] == ["a", "c"]
