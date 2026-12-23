"""Write the README's results section from results/*.csv, so no number is typed by hand.

Run by `make bench` after the benchmarks; `python -m bench.report` regenerates it alone.
Everything between the two markers in README.md is replaced.
"""

import csv
import re
import sys
from collections.abc import Callable

from bench.results import RESULTS_DIR

README = RESULTS_DIR.parent / "README.md"
START, END = "<!-- results:start -->", "<!-- results:end -->"

METHOD_NAMES = {
    "bm25": "BM25",
    "embeddings": "Embeddings",
    "hybrid": "Hybrid (RRF)",
    "rerank": "Hybrid + re-ranker",
    "gold": "Gold paragraph",
    "none": "No retrieval",
}
DATASET_NAMES = {"squad_v1": "SQuAD v1.1 dev", "scifact": "BEIR SciFact"}

Row = dict[str, str]


def read(name: str) -> list[Row] | None:
    path = RESULTS_DIR / name
    if not path.exists():
        return None
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def pct(value: str) -> str:
    return f"{float(value) * 100:.1f}%"


def table(headers: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines)


def best(rows: list[Row], key: str) -> Callable[[Row, str], str]:
    """Bold the best value in a column."""
    top = max(float(r[key]) for r in rows)

    def fmt(row: Row, text: str) -> str:
        return f"**{text}**" if float(row[key]) == top else text

    return fmt


def retrieval_section(rows: list[Row]) -> str:
    parts = ["### Retrieval", ""]
    for dataset in dict.fromkeys(r["dataset"] for r in rows):
        group = [r for r in rows if r["dataset"] == dataset]
        cols = ["recall@1", "recall@5", "recall@10", "mrr@10"]
        bold = {c: best(group, c) for c in cols}
        parts += [
            f"**{DATASET_NAMES.get(dataset, dataset)}** ({group[0]['queries']} questions)",
            "",
            table(
                ["Method", "Recall@1", "Recall@5", "Recall@10", "MRR@10", "Median ms"],
                [
                    [METHOD_NAMES[r["method"]]]
                    + [
                        bold[c](r, pct(r[c]) if c != "mrr@10" else f"{float(r[c]):.3f}")
                        for c in cols
                    ]
                    + [r["median_ms"]]
                    for r in group
                ],
            ),
            "",
        ]
    return "\n".join(parts)


def answers_section(rows: list[Row]) -> str:
    methods = [r for r in rows if r["setting"] == "method"]
    bounds = [r for r in rows if r["setting"] != "method"]
    bold_em, bold_f1 = best(methods, "exact_match"), best(methods, "f1")
    body = [
        [
            METHOD_NAMES[r["method"]],
            bold_em(r, pct(r["exact_match"])),
            bold_f1(r, pct(r["f1"])),
            pct(r["answered"]),
            pct(r["quotes_verified"]),
        ]
        for r in methods
    ]
    body += [
        [
            f"_{r['setting']}_",
            pct(r["exact_match"]),
            pct(r["f1"]),
            pct(r["answered"]),
            pct(r["quotes_verified"]) if r["method"] == "gold" else "n/a",
        ]
        for r in bounds
    ]
    return "\n".join(
        [
            f"### Answers (SQuAD v1.1, {methods[0]['questions']} questions, "
            f"top {methods[0]['k']} passages)",
            "",
            table(["Method", "Exact match", "Token F1", "Answered", "Quotes verified"], body),
            "",
            "_Answered_ is the share of questions the app answered rather than declining; "
            "_quotes verified_ is the share of those answers whose quote was found word for word.",
            "",
        ]
    )


def honesty_section(unanswerable: list[Row] | None, threshold: list[Row] | None) -> str:
    parts = ['### Saying "not found"', ""]
    if unanswerable:
        parts += [
            f"SQuAD v2 unanswerable questions ({unanswerable[0]['questions']}): lower is better.",
            "",
            table(
                ["Setting", "Wrongly answered"],
                [[r["setting"], pct(r["wrongly_answered"])] for r in unanswerable],
            ),
            "",
        ]
    if threshold:
        chosen = next(r for r in threshold if r["chosen"] == "True")
        parts += [
            f"The threshold ({float(chosen['threshold']):.2f}, a cross-encoder score) was "
            "calibrated on held-out questions: it lets through "
            f"{pct(chosen['answerable_kept'])} of answerable ones and stops "
            f"{pct(chosen['unanswerable_refused'])} of unanswerable ones "
            "before the model is called.",
            "",
        ]
    return "\n".join(parts)


def ablations_section(rows: list[Row], consistency: list[Row] | None) -> str:
    body = [
        [
            r["setting"].removeprefix("ablation: "),
            r["chunking"],
            r["k"],
            pct(r["exact_match"]),
            pct(r["f1"]),
        ]
        for r in rows
    ]
    parts = [
        f"### Ablations (hybrid + re-ranker, first {rows[0]['questions']} questions of the sample)",
        "",
        table(["Varied", "Chunking", "k", "Exact match", "Token F1"], body),
        "",
    ]
    if consistency:
        c = consistency[0]
        parts += [
            f"**Consistency:** {c['questions']} questions asked {c['runs']} times "
            "at temperature 0 gave identical "
            f"answers {pct(c['identical_share'])} of the time.",
            "",
        ]
    return "\n".join(parts)


def render() -> str:
    sections = []
    if retrieval := read("retrieval.csv"):
        sections.append(retrieval_section(retrieval))
    if answers := read("answers.csv"):
        sections.append(answers_section(answers))
    unanswerable, threshold = read("unanswerable.csv"), read("threshold.csv")
    if unanswerable or threshold:
        sections.append(honesty_section(unanswerable, threshold))
    if ablations := read("ablations.csv"):
        sections.append(ablations_section(ablations, read("consistency.csv")))
    sections.append("Hardware and library versions: [results/README.md](results/README.md).")
    return "\n".join(sections)


def main() -> int:
    readme = README.read_text(encoding="utf-8")
    if START not in readme or END not in readme:
        raise SystemExit(f"README.md needs {START} and {END} markers")
    note = "<!-- Generated by `python -m bench.report` from results/*.csv. Don't edit by hand. -->"
    block = f"{START}\n{note}\n\n{render()}\n{END}"
    README.write_text(
        re.sub(f"{START}.*?{END}", lambda _: block, readme, flags=re.DOTALL), encoding="utf-8"
    )
    print("README results section updated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
