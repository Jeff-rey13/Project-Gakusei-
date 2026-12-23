"""Answer benchmark: EM/F1 per method, ceiling, floor, ablations, refusals, consistency."""

import time
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from statistics import fmean, median
from typing import Any

from bench.answer_metrics import exact_match, token_f1
from bench.corpus import ChunkedCorpus
from bench.datasets import Dataset, Query
from bench.results import Row
from engine.answer import Answer, Generator, answer, is_answerable, parse_reply
from engine.llm import LLMError
from engine.prompts import load_prompt
from engine.retrieval import Index
from engine.retrieval.methods import METHODS, RetrievalMethods

PROMPT = load_prompt("answer", 2)
CLOSED_BOOK = load_prompt("closed_book", 1)
TOP_K = 5
# Ollama serves a few requests at once on one GPU; more just queue.
WORKERS = 4


@dataclass(frozen=True, slots=True)
class Doc:
    id: str
    text: str


@dataclass(frozen=True, slots=True)
class Outcome:
    answer: Answer
    ms: float


def _parallel(fn: Callable[[Any], Outcome], items: Sequence[Any]) -> list[Outcome]:
    with ThreadPoolExecutor(WORKERS) as pool:
        return list(pool.map(fn, items))


def _timed(query: Query, work: Callable[[], Answer]) -> Outcome:
    start = time.perf_counter()
    try:
        result = work()
    except LLMError as exc:
        # One failed request counts as a wrong answer; it shouldn't sink the run.
        print(f"  question {query.id}: {exc}", flush=True)
        result = Answer("", status="error")
    return Outcome(result, (time.perf_counter() - start) * 1000)


def ask_all(
    llm: Generator, queries: Sequence[Query], passages: Sequence[Sequence[Doc]]
) -> list[Outcome]:
    def one(pair: tuple[Query, Sequence[Doc]]) -> Outcome:
        query, docs = pair
        return _timed(query, lambda: answer(query.text, docs, llm, PROMPT))

    return _parallel(one, list(zip(queries, passages, strict=True)))


def closed_book(llm: Generator, queries: Sequence[Query]) -> list[Outcome]:
    def ask(query: Query) -> Answer:
        raw = llm.generate(CLOSED_BOOK.system, CLOSED_BOOK.user.format(question=query.text))
        # Reuse the reply parser for its JSON handling; there are no passages to cite.
        return parse_reply(raw.replace('"short_answer"', '"answer"', 1), [])

    return _parallel(lambda q: _timed(q, lambda: ask(q)), queries)


def retrieve(
    index: Index, chunks: ChunkedCorpus, queries: Sequence[Query], k: int
) -> list[list[Doc]]:
    text = dict(zip(chunks.ids, chunks.texts, strict=True))
    return [[Doc(h.id, text[h.id]) for h in index.search(q.text, k)] for q in queries]


def prediction(outcome: Outcome) -> str:
    a = outcome.answer
    return a.short_answer if a.status in ("answered", "unverified") else ""


def score(setting: str, queries: Sequence[Query], outcomes: Sequence[Outcome], **meta: Any) -> Row:
    answered = [o.answer for o in outcomes if o.answer.status in ("answered", "unverified")]
    return {
        "setting": setting,
        **meta,
        "questions": len(queries),
        "exact_match": round(
            fmean(
                exact_match(prediction(o), q.answers)
                for q, o in zip(queries, outcomes, strict=True)
            ),
            4,
        ),
        "f1": round(
            fmean(
                token_f1(prediction(o), q.answers) for q, o in zip(queries, outcomes, strict=True)
            ),
            4,
        ),
        "answered": round(len(answered) / len(queries), 4),
        "quotes_verified": round(
            sum(a.status == "answered" for a in answered) / max(len(answered), 1), 4
        ),
        "median_generation_ms": round(median(o.ms for o in outcomes), 1),
    }


def compare_methods(
    llm: Generator, data: Dataset, chunks: ChunkedCorpus, methods: RetrievalMethods
) -> tuple[list[Row], dict[str, list[Outcome]]]:
    rows: list[Row] = []
    outcomes: dict[str, list[Outcome]] = {}
    for name in METHODS:
        print(f"answers: {name}", flush=True)
        outcomes[name] = ask_all(
            llm, data.queries, retrieve(methods.get(name), chunks, data.queries, TOP_K)
        )
        rows.append(
            score("method", data.queries, outcomes[name], method=name, chunking="200w", k=TOP_K)
        )
    return rows, outcomes


def ceiling_and_floor(llm: Generator, data: Dataset) -> list[Row]:
    gold = [[Doc(d, data.corpus[d]) for d in sorted(q.relevant)] for q in data.queries]
    print("answers: ceiling and floor", flush=True)
    return [
        score(
            "ceiling (gold paragraph)",
            data.queries,
            ask_all(llm, data.queries, gold),
            method="gold",
            chunking="paragraph",
            k=1,
        ),
        score(
            "floor (no retrieval)",
            data.queries,
            closed_book(llm, data.queries),
            method="none",
            chunking="none",
            k=0,
        ),
    ]


def chunk_ablation(
    llm: Generator,
    subset: Dataset,
    variants: dict[str, tuple[ChunkedCorpus, RetrievalMethods]],
    baseline: Row,
) -> list[Row]:
    rows = [baseline]
    for label, (chunks, methods) in variants.items():
        print(f"ablation: chunking {label}", flush=True)
        outcomes = ask_all(
            llm, subset.queries, retrieve(methods.rerank, chunks, subset.queries, TOP_K)
        )
        rows.append(
            score(
                "ablation: chunk size",
                subset.queries,
                outcomes,
                method="rerank",
                chunking=label,
                k=TOP_K,
            )
        )
    return rows


def k_ablation(
    llm: Generator, subset: Dataset, chunks: ChunkedCorpus, methods: RetrievalMethods, baseline: Row
) -> list[Row]:
    rows = []
    for k in (1, 3):
        print(f"ablation: k={k}", flush=True)
        outcomes = ask_all(llm, subset.queries, retrieve(methods.rerank, chunks, subset.queries, k))
        rows.append(
            score("ablation: k", subset.queries, outcomes, method="rerank", chunking="200w", k=k)
        )
    return [*rows, baseline]


def unanswerable(
    llm: Generator,
    data: Dataset,
    chunks: ChunkedCorpus,
    methods: RetrievalMethods,
    threshold: float,
) -> list[Row]:
    """How often we answer questions that have no answer: lower is better."""
    print("unanswerable", flush=True)
    passages = retrieve(methods.rerank, chunks, data.queries, TOP_K)
    top = [methods.rerank.search(q.text, 1) for q in data.queries]
    outcomes = ask_all(llm, data.queries, passages)
    model_said = [o.answer.status in ("answered", "unverified") for o in outcomes]
    gated = [
        said and is_answerable(t[0].score if t else None, threshold)
        for said, t in zip(model_said, top, strict=True)
    ]
    n = len(data.queries)
    return [
        {
            "setting": "model only",
            "questions": n,
            "wrongly_answered": round(sum(model_said) / n, 4),
        },
        {
            "setting": "threshold gate + model",
            "questions": n,
            "threshold": round(threshold, 3),
            "wrongly_answered": round(sum(gated) / n, 4),
        },
    ]


def consistency(
    llm: Generator, fresh: Generator, data: Dataset, first: list[Outcome], passages: list[list[Doc]]
) -> Row:
    """Ask the same questions three times; temperature 0 should give identical replies."""
    print("consistency", flush=True)
    runs = [[o.answer for o in first]] + [
        [o.answer for o in ask_all(fresh, data.queries, passages)] for _ in range(2)
    ]
    identical = sum(
        len({(a.text, a.short_answer) for a in group}) == 1 for group in zip(*runs, strict=True)
    )
    return {
        "questions": len(data.queries),
        "runs": len(runs),
        "identical_share": round(identical / len(data.queries), 4),
    }
