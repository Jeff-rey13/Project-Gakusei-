"""Retrieval benchmark: four methods, recall@k, MRR@10 and latency per dataset."""

import time
from statistics import median

from bench.corpus import ChunkedCorpus, chunk_corpus
from bench.datasets import Dataset
from bench.results import Row
from bench.retrieval_metrics import mean_recall_at_k, mean_reciprocal_rank
from engine.retrieval.methods import METHODS, RetrievalMethods

# Chunks fetched per question; several chunks can belong to one document.
SEARCH_DEPTH = 20
KS = (1, 5, 10)


def evaluate(dataset: Dataset, chunks: ChunkedCorpus, methods: RetrievalMethods) -> list[Row]:
    rows = []
    for name in METHODS:
        index = methods.get(name)
        runs, timings = [], []
        for query in dataset.queries:
            start = time.perf_counter()
            hits = index.search(query.text, SEARCH_DEPTH)
            timings.append((time.perf_counter() - start) * 1000)
            runs.append((chunks.docs(hits)[: max(KS)], query.relevant))
        rows.append(
            {
                "dataset": dataset.name,
                "method": name,
                "queries": len(runs),
                **{f"recall@{k}": round(mean_recall_at_k(runs, k), 4) for k in KS},
                "mrr@10": round(mean_reciprocal_rank(runs), 4),
                "median_ms": round(median(timings), 1),
            }
        )
    return rows


def run(datasets: list[Dataset]) -> list[Row]:
    rows = []
    for dataset in datasets:
        chunks = chunk_corpus(dataset.corpus)
        print(f"{dataset.name}: indexing {len(chunks.ids)} chunks", flush=True)
        rows += evaluate(dataset, chunks, RetrievalMethods.build(chunks.ids, chunks.texts))
    return rows
