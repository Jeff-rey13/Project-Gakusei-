"""Calibrate the "not found" threshold on held-out questions, never the benchmark samples.

The gate looks at the re-ranker's best score. We pick the highest cut-off that
still lets at least 90% of answerable questions through, then report how many
unanswerable ones it stops. Maximising balanced accuracy instead turned away a
quarter of real questions on SQuAD v2, whose unanswerable questions are written
to look like answerable ones; the model's own refusal handles the rest.
"""

from dataclasses import replace

from bench.datasets import Dataset
from bench.results import Row
from engine.retrieval.methods import RetrievalMethods

HELD_OUT = 200
MIN_ANSWERABLE_KEPT = 0.9
GRID = [-6.0, -4.0, -2.0, -1.0, 0.0, 1.0, 2.0, 4.0]


def held_out(dataset: Dataset, benchmark: Dataset, n: int = HELD_OUT) -> Dataset:
    used = {q.id for q in benchmark.queries}
    return replace(dataset, queries=[q for q in dataset.queries if q.id not in used]).sample(n)


def top_scores(dataset: Dataset, methods: RetrievalMethods) -> list[float]:
    best = []
    for query in dataset.queries:
        hits = methods.rerank.search(query.text, 1)
        best.append(hits[0].score if hits else float("-inf"))
    return best


def calibrate(answerable: list[float], unanswerable: list[float]) -> tuple[float, list[Row]]:
    def row(t: float, chosen: bool) -> Row:
        kept = sum(s >= t for s in answerable) / len(answerable)
        refused = sum(s < t for s in unanswerable) / len(unanswerable)
        return {
            "threshold": round(t, 3),
            "chosen": chosen,
            "answerable_kept": round(kept, 4),
            "unanswerable_refused": round(refused, 4),
            "balanced_accuracy": round((kept + refused) / 2, 4),
        }

    candidates = sorted(set(answerable) | set(unanswerable))
    best = max(t for t in candidates if row(t, False)["answerable_kept"] >= MIN_ANSWERABLE_KEPT)
    rows = [row(t, False) for t in GRID] + [row(best, True)]
    return best, sorted(rows, key=lambda r: r["threshold"])


def run(
    answerable: Dataset,
    unanswerable: Dataset,
    answerable_methods: RetrievalMethods,
    unanswerable_methods: RetrievalMethods,
) -> tuple[float, list[Row]]:
    return calibrate(
        top_scores(answerable, answerable_methods), top_scores(unanswerable, unanswerable_methods)
    )
