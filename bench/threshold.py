"""Calibrate the "not found" threshold on held-out questions, never the benchmark samples.

The gate looks at the re-ranker's best score. Its one job is to stop questions
that have nothing to do with the documents without ever blocking a real one, so
we pick the highest cut-off that still lets 99.5% of answerable questions
through. Whatever passes but isn't answered by the passages is the model's job;
the prompt tells it to return null.

Two earlier rules were too strict for real use. Keeping 90% of answerable SQuAD
questions put the cut-off near 0, and refusing 95% of SQuAD questions searched
against other articles put it near -1.4. Both look fine on SQuAD, whose
questions reuse the paragraph's words, but people paraphrase: "how much did it
cost?" against "the project cost 1.42 million pounds" scores about -3.
"""

from dataclasses import replace

from bench.corpus import ChunkedCorpus
from bench.datasets import Dataset
from bench.results import Row
from engine.retrieval.methods import RetrievalMethods
from engine.retrieval.models import Scorer

HELD_OUT = 200
MIN_ANSWERABLE_KEPT = 0.995
GRID = [-10.0, -8.0, -6.0, -4.0, -2.0, 0.0, 2.0]
# Off-topic search: hybrid candidates from other articles, the best 20 re-ranked, as in the app.
CANDIDATES, RERANK_DEPTH = 60, 20


def held_out(dataset: Dataset, benchmark: Dataset, n: int = HELD_OUT) -> Dataset:
    used = {q.id for q in benchmark.queries}
    return replace(dataset, queries=[q for q in dataset.queries if q.id not in used]).sample(n)


def top_scores(dataset: Dataset, methods: RetrievalMethods) -> list[float]:
    best = []
    for query in dataset.queries:
        hits = methods.rerank.search(query.text, 1)
        best.append(hits[0].score if hits else float("-inf"))
    return best


def off_topic_scores(
    dataset: Dataset, chunks: ChunkedCorpus, methods: RetrievalMethods, scorer: Scorer
) -> list[float]:
    """Best re-ranker score for each question when its own article is taken away."""
    text = dict(zip(chunks.ids, chunks.texts, strict=True))

    def article(doc_id: str) -> str:
        return doc_id.split("#")[0]  # SQuAD ids are "Title#paragraph"

    best = []
    for q in dataset.queries:
        own = article(next(iter(q.relevant)))
        hits = methods.get("hybrid").search(q.text, CANDIDATES)
        others = [text[h.id] for h in hits if article(chunks.doc_of[h.id]) != own]
        best.append(max(scorer.score(q.text, others[:RERANK_DEPTH]), default=float("-inf")))
    return best


def calibrate(
    answerable: list[float], unanswerable: list[float], off_topic: list[float]
) -> tuple[float, list[Row]]:
    def share(scores: list[float], keep: bool, t: float) -> float:
        return round(sum((s >= t) == keep for s in scores) / len(scores), 4)

    def row(t: float, chosen: bool) -> Row:
        return {
            "threshold": round(t, 3),
            "chosen": chosen,
            "answerable_kept": share(answerable, True, t),
            "off_topic_refused": share(off_topic, False, t),
            "unanswerable_refused": share(unanswerable, False, t),
        }

    candidates = [s for s in answerable if s > float("-inf")]
    best = max(t for t in candidates if share(answerable, True, t) >= MIN_ANSWERABLE_KEPT)
    rows = [row(t, False) for t in GRID] + [row(best, True)]
    return best, sorted(rows, key=lambda r: r["threshold"])


def run(
    answerable: Dataset,
    unanswerable: Dataset,
    chunks: ChunkedCorpus,
    answerable_methods: RetrievalMethods,
    unanswerable_methods: RetrievalMethods,
    scorer: Scorer,
) -> tuple[float, list[Row]]:
    return calibrate(
        top_scores(answerable, answerable_methods),
        top_scores(unanswerable, unanswerable_methods),
        off_topic_scores(answerable, chunks, answerable_methods, scorer),
    )
