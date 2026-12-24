"""Evidence behind the README's claims, computed without new model calls.

- Method gaps come with 95% paired-bootstrap intervals, so "better" means the
  interval stays above zero, not just a higher average.
- "Not found" is also tested on ordinary off-topic questions: each SQuAD question
  is searched against every paragraph except those from its own article.
- The quote check is judged by comparing answers whose quotes verified with
  answers whose quotes didn't.

Answers are rebuilt from the reply cache that `python -m bench` filled. A reply
missing from the cache is counted, never fetched.
"""

from collections.abc import Sequence
from statistics import fmean

import numpy as np

from bench import answers, threshold
from bench.__main__ import SCIFACT_QUERIES, SQUAD_QUESTIONS
from bench.answer_metrics import exact_match, token_f1
from bench.corpus import ChunkedCorpus, chunk_corpus
from bench.datasets import Dataset, scifact, squad_v1
from bench.llm_cache import CachedLLM
from bench.results import Row, print_table, write_csv
from bench.retrieval_metrics import recall_at_k, reciprocal_rank
from engine.answer import NOT_FOUND_SCORE
from engine.llm import LLM, LLMError
from engine.retrieval.methods import METHODS, RetrievalMethods
from engine.retrieval.models import reranker

RESAMPLES = 2000
SEED = 42
DEPTH = 10
COMPARISONS = [("embeddings", "bm25"), ("hybrid", "bm25"), ("rerank", "bm25"), ("rerank", "hybrid")]


def interval(values: Sequence[float]) -> tuple[float, float]:
    """95% bootstrap interval for the mean. Paired gaps pass per-question differences."""
    data = np.asarray(values, dtype=float)
    rng = np.random.default_rng(SEED)
    means = data[rng.integers(0, len(data), (RESAMPLES, len(data)))].mean(axis=1)
    low, high = np.percentile(means, [2.5, 97.5])
    return round(float(low), 4), round(float(high), 4)


def row(check: str, comparison: str, metric: str, values: Sequence[float]) -> Row:
    low, high = interval(values)
    return {
        "check": check,
        "comparison": comparison,
        "metric": metric,
        "value": round(fmean(values), 4),
        "ci_low": low,
        "ci_high": high,
        "n": len(values),
    }


def gaps(check: str, per_method: dict[str, dict[str, list[float]]]) -> list[Row]:
    rows = []
    for better, base in COMPARISONS:
        if better not in per_method or base not in per_method:
            continue
        for metric in per_method[base]:
            diffs = [
                b - a
                for a, b in zip(per_method[base][metric], per_method[better][metric], strict=True)
            ]
            rows.append(row(check, f"{better} - {base}", metric, diffs))
    return rows


def retrieval_gaps(data: Dataset, chunks: ChunkedCorpus, methods: RetrievalMethods) -> list[Row]:
    per_method: dict[str, dict[str, list[float]]] = {}
    for name in METHODS:
        runs = [
            (chunks.docs(methods.get(name).search(q.text, 20))[:DEPTH], q.relevant)
            for q in data.queries
        ]
        per_method[name] = {
            "recall@1": [recall_at_k(r, rel, 1) for r, rel in runs],
            "mrr@10": [reciprocal_rank(r, rel) for r, rel in runs],
        }
    return gaps(f"retrieval {data.name}", per_method)


def off_topic(data: Dataset, chunks: ChunkedCorpus, methods: RetrievalMethods) -> list[Row]:
    scores = threshold.off_topic_scores(data, chunks, methods, reranker())
    refused = [float(s < NOT_FOUND_SCORE) for s in scores]
    return [row("not found", "question vs other articles", "refused", refused)]


def answer_evidence(data: Dataset, chunks: ChunkedCorpus, methods: RetrievalMethods) -> list[Row]:
    cache = CachedLLM(LLM.from_env("ollama"))

    class CacheOnly:
        name = cache.name

        def generate(self, system: str, user: str) -> str:
            reply = cache.cached(system, user)
            if reply is None:
                raise LLMError("reply not in cache")
            return reply

    scored: dict[str, dict[str, list[float]]] = {}
    statuses: dict[str, list[str]] = {}
    for name in ("bm25", "hybrid", "rerank"):
        passages = answers.retrieve(methods.get(name), chunks, data.queries, answers.TOP_K)
        outcomes = answers.ask_all(CacheOnly(), data.queries, passages)
        preds = [answers.prediction(o) for o in outcomes]
        scored[name] = {
            "f1": [token_f1(p, q.answers) for p, q in zip(preds, data.queries, strict=True)],
            "exact_match": [
                exact_match(p, q.answers) for p, q in zip(preds, data.queries, strict=True)
            ],
        }
        statuses[name] = [o.answer.status for o in outcomes]
    rows = [
        r
        for r in gaps("answers squad_v1", scored)
        if r["comparison"] in ("rerank - bm25", "rerank - hybrid")
    ]

    f1, status = scored["rerank"]["f1"], statuses["rerank"]

    def pick(wanted: str) -> list[float]:
        return [x for x, st in zip(f1, status, strict=True) if st == wanted]

    rows += [
        row("quote check", "quotes verified", "f1", pick("answered")),
        row("quote check", "quotes failed", "f1", pick("unverified")),
    ]
    missing = sum(st == "error" for st in status)
    print(f"answers rebuilt from cache; {missing} questions errored or were missing", flush=True)
    return rows


def main() -> None:
    v1 = squad_v1()
    data, chunks = v1.sample(SQUAD_QUESTIONS), chunk_corpus(v1.corpus)
    methods = RetrievalMethods.build(chunks.ids, chunks.texts)
    rows = retrieval_gaps(data, chunks, methods)
    rows += answer_evidence(data, chunks, methods)
    rows += off_topic(data, chunks, methods)

    sf = scifact()
    sf_data, sf_chunks = sf.sample(SCIFACT_QUERIES), chunk_corpus(sf.corpus)
    rows += retrieval_gaps(
        sf_data, sf_chunks, RetrievalMethods.build(sf_chunks.ids, sf_chunks.texts)
    )

    print_table(rows)
    write_csv("evidence.csv", rows)


if __name__ == "__main__":
    main()
