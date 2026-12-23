"""Recall@k and mean reciprocal rank over ranked document ids."""

from collections.abc import Iterable, Sequence
from statistics import fmean


def recall_at_k(ranked: Sequence[str], relevant: frozenset[str], k: int) -> float:
    """Share of the gold documents found in the top k."""
    if not relevant:
        raise ValueError("recall is undefined for a query with no relevant documents")
    return len(relevant.intersection(ranked[:k])) / len(relevant)


def reciprocal_rank(ranked: Sequence[str], relevant: frozenset[str]) -> float:
    """1 / position of the first gold document, or 0 if none was retrieved."""
    return next((1 / rank for rank, doc in enumerate(ranked, start=1) if doc in relevant), 0.0)


def mean_recall_at_k(runs: Iterable[tuple[Sequence[str], frozenset[str]]], k: int) -> float:
    return fmean(recall_at_k(ranked, relevant, k) for ranked, relevant in runs)


def mean_reciprocal_rank(runs: Iterable[tuple[Sequence[str], frozenset[str]]]) -> float:
    return fmean(reciprocal_rank(ranked, relevant) for ranked, relevant in runs)
