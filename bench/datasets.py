"""Benchmark datasets in one shape: a corpus of documents and queries with gold labels."""

import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from bench.data import SQUAD_V1, SQUAD_V2, require

SEED = 42


@dataclass(frozen=True, slots=True)
class Query:
    id: str
    text: str
    relevant: frozenset[str]  # ids of gold documents; empty when unanswerable
    answers: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Dataset:
    name: str
    corpus: dict[str, str]
    queries: list[Query]

    def sample(self, n: int, seed: int = SEED) -> "Dataset":
        """A fixed random subset of queries; the corpus stays whole."""
        picked = random.Random(seed).sample(self.queries, min(n, len(self.queries)))
        return Dataset(self.name, self.corpus, picked)


def _squad(path: Path, name: str, *, unanswerable: bool) -> Dataset:
    corpus: dict[str, str] = {}
    queries: list[Query] = []
    for article in json.loads(path.read_text(encoding="utf-8"))["data"]:
        for i, paragraph in enumerate(article["paragraphs"]):
            doc_id = f"{article['title']}#{i}"
            corpus[doc_id] = paragraph["context"]
            for qa in paragraph["qas"]:
                if qa.get("is_impossible", False) != unanswerable:
                    continue
                queries.append(_squad_query(qa, doc_id))
    return Dataset(name, corpus, queries)


def _squad_query(qa: dict[str, Any], doc_id: str) -> Query:
    if qa.get("is_impossible"):
        return Query(qa["id"], qa["question"], frozenset())
    answers = tuple(dict.fromkeys(a["text"] for a in qa["answers"]))
    return Query(qa["id"], qa["question"], frozenset({doc_id}), answers)


def squad_v1(path: Path | None = None) -> Dataset:
    """SQuAD v1.1 dev: every paragraph is the corpus, every question has a gold paragraph."""
    return _squad(path or require(SQUAD_V1), "squad_v1", unanswerable=False)


def squad_v2_unanswerable(path: Path | None = None) -> Dataset:
    """SQuAD v2 dev questions written to have no answer in the corpus."""
    return _squad(path or require(SQUAD_V2), "squad_v2_unanswerable", unanswerable=True)
