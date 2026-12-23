"""`make bench`: run every benchmark and write results/*.csv.

`--limit N` runs a quick check on N questions per dataset and writes nothing,
so partial numbers never end up in results/.
"""

import argparse
import sys
from collections.abc import Callable
from dataclasses import replace

from bench import answers, retrieval, threshold
from bench.corpus import chunk_corpus
from bench.datasets import scifact, squad_v1, squad_v2_unanswerable
from bench.llm_cache import CachedLLM
from bench.results import Row, print_table, write_csv, write_environment
from engine.llm import LLM
from engine.retrieval.methods import RetrievalMethods
from engine.retrieval.models import reranker

SQUAD_QUESTIONS, UNANSWERABLE, SCIFACT_QUERIES = 500, 200, 300
ABLATION_QUESTIONS, CONSISTENCY_QUESTIONS = 50, 50


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m bench")
    parser.add_argument("--limit", type=int, help="questions per dataset, for a quick dry run")
    parser.add_argument("--suite", choices=["all", "retrieval", "answers", "gate"], default="all")
    args = parser.parse_args()
    limit: int | None = args.limit

    def n(size: int) -> int:
        return min(size, limit) if limit else size

    def save(name: str, rows: list[Row]) -> None:
        print_table(rows)
        if not limit:
            write_csv(name, rows)

    if args.suite in ("all", "retrieval"):
        save(
            "retrieval.csv",
            retrieval.run(
                [squad_v1().sample(n(SQUAD_QUESTIONS)), scifact().sample(n(SCIFACT_QUERIES))]
            ),
        )

    if args.suite in ("all", "answers", "gate"):
        run_answers(n, save, gate_only=args.suite == "gate")

    if not limit:
        write_environment(
            llm=LLM.from_env("ollama").name if args.suite != "retrieval" else "not used"
        )
    return 0


def run_answers(
    n: Callable[[int], int], save: Callable[[str, list[Row]], None], *, gate_only: bool = False
) -> None:
    """Everything that needs the answer model. `gate_only` stops after the not-found gate."""
    v1, v2 = squad_v1(), squad_v2_unanswerable()
    data, unanswerable = v1.sample(n(SQUAD_QUESTIONS)), v2.sample(n(UNANSWERABLE))
    chunks, v2_chunks = chunk_corpus(v1.corpus), chunk_corpus(v2.corpus)
    methods = RetrievalMethods.build(chunks.ids, chunks.texts)
    v2_methods = RetrievalMethods.build(v2_chunks.ids, v2_chunks.texts)

    cutoff, rows = threshold.run(
        threshold.held_out(v1, data, n(threshold.HELD_OUT)),
        threshold.held_out(v2, unanswerable, n(threshold.HELD_OUT)),
        chunks,
        methods,
        v2_methods,
        reranker(),
    )
    save("threshold.csv", rows)

    llm = CachedLLM(LLM.from_env("ollama"))
    save("unanswerable.csv", answers.unanswerable(llm, unanswerable, v2_chunks, v2_methods, cutoff))
    if gate_only:
        return

    answer_rows, outcomes = answers.compare_methods(llm, data, chunks, methods)
    save("answers.csv", answer_rows)
    answer_rows += answers.ceiling_and_floor(llm, data)
    save("answers.csv", answer_rows)

    few = replace(data, queries=data.queries[: n(CONSISTENCY_QUESTIONS)])
    passages = answers.retrieve(methods.rerank, chunks, few.queries, answers.TOP_K)
    fresh = CachedLLM(llm.llm, fresh=True)
    save(
        "consistency.csv",
        [answers.consistency(llm, fresh, few, outcomes["rerank"][: len(few.queries)], passages)],
    )

    subset = replace(data, queries=data.queries[: n(ABLATION_QUESTIONS)])
    baseline = answers.score(
        "ablation: baseline",
        subset.queries,
        outcomes["rerank"][: len(subset.queries)],
        method="rerank",
        chunking="200w",
        k=answers.TOP_K,
    )
    variants = {}
    for label, size in (("paragraph", None), ("100w", 100)):
        c = chunk_corpus(v1.corpus, size=size, overlap=20 if size else 0)
        variants[label] = (c, RetrievalMethods.build(c.ids, c.texts))
    ablations = answers.chunk_ablation(llm, subset, variants, baseline)
    ablations += answers.k_ablation(llm, subset, chunks, methods, baseline)[:-1]
    save("ablations.csv", ablations)


if __name__ == "__main__":
    sys.exit(main())
