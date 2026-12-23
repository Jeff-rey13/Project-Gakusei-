"""Every expected value here was worked out by hand."""

import pytest

from bench.retrieval_metrics import (
    mean_recall_at_k,
    mean_reciprocal_rank,
    recall_at_k,
    reciprocal_rank,
)

RANKED = ["d3", "d1", "d7", "d2", "d9"]


@pytest.mark.parametrize(
    ("relevant", "k", "expected"),
    [
        ({"d1"}, 1, 0.0),  # gold is second, so not in the top 1
        ({"d1"}, 2, 1.0),
        ({"d1", "d2"}, 2, 0.5),  # one of two found
        ({"d1", "d2"}, 5, 1.0),
        ({"d8"}, 5, 0.0),  # never retrieved
    ],
)
def test_recall_at_k(relevant: set[str], k: int, expected: float) -> None:
    assert recall_at_k(RANKED, frozenset(relevant), k) == expected


@pytest.mark.parametrize(
    ("relevant", "expected"),
    [({"d3"}, 1.0), ({"d7"}, 1 / 3), ({"d2", "d7"}, 1 / 3), ({"d8"}, 0.0)],
)
def test_reciprocal_rank_uses_the_first_gold_hit(relevant: set[str], expected: float) -> None:
    assert reciprocal_rank(RANKED, frozenset(relevant)) == pytest.approx(expected)


def test_means_over_queries() -> None:
    runs = [
        (["a", "b"], frozenset({"a"})),  # rank 1
        (["b", "a"], frozenset({"a"})),  # rank 2
        (["b", "c"], frozenset({"a"})),  # missed
    ]
    assert mean_recall_at_k(runs, k=1) == pytest.approx(1 / 3)
    assert mean_recall_at_k(runs, k=2) == pytest.approx(2 / 3)
    assert mean_reciprocal_rank(runs) == pytest.approx((1 + 0.5 + 0) / 3)


def test_recall_needs_at_least_one_relevant_document() -> None:
    with pytest.raises(ValueError, match="undefined"):
        recall_at_k(RANKED, frozenset(), 5)
