"""Turn retrieved passages into a cited answer, and refuse when the evidence isn't there.

Two gates keep answers honest. Before the model is called, a low re-ranker
score means "not found". After it answers, every quote is checked word for
word against the passage it cites; citations that fail are dropped and the
answer is flagged.
"""

import json
import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal, Protocol

from engine.prompts import Prompt, load_prompt

NOT_FOUND = "I couldn't find this in your documents."
# Cross-encoder logit below which the best passage is judged irrelevant.
# Calibrated on held-out SQuAD questions by `bench/threshold.py`; see results/threshold.csv.
NOT_FOUND_SCORE = -7.7
MIN_QUOTE_WORDS = 3

Status = Literal["answered", "unverified", "not_found", "error"]


class Generator(Protocol):
    def generate(self, system: str, user: str) -> str: ...


class Passage(Protocol):
    @property
    def id(self) -> str: ...
    @property
    def text(self) -> str: ...


@dataclass(frozen=True, slots=True)
class Citation:
    chunk_id: str
    quote: str


@dataclass(frozen=True, slots=True)
class Answer:
    """``text`` cites as [1], [2]... meaning positions in ``citations``."""

    text: str
    citations: tuple[Citation, ...] = ()
    status: Status = "answered"
    dropped_citations: int = 0
    short_answer: str = ""


def is_answerable(top_score: float | None, threshold: float = NOT_FOUND_SCORE) -> bool:
    return top_score is not None and top_score >= threshold


# Typographic variants a model tends to "fix" when copying; the words must still match.
_LOOKALIKES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-"})


def _normalize(text: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", text).translate(_LOOKALIKES).split())


def quote_matches(quote: str, passage: str) -> bool:
    """True if the quote appears word for word in the passage (whitespace aside)."""
    q = _normalize(quote)
    return len(q.split()) >= MIN_QUOTE_WORDS and q in _normalize(passage)


def build_messages(question: str, passages: Sequence[Passage], prompt: Prompt) -> tuple[str, str]:
    blocks = "\n\n".join(
        # A passage containing "</passage>" must not be able to close its own tag.
        f'<passage id="{i}">\n{p.text.replace("</passage", "</ passage")}\n</passage>'
        for i, p in enumerate(passages, start=1)
    )
    return prompt.system, prompt.user.format(question=question, passages=blocks)


def answer(
    question: str, passages: Sequence[Passage], llm: Generator, prompt: Prompt | None = None
) -> Answer:
    if not passages:
        return Answer(NOT_FOUND, status="not_found")
    raw = llm.generate(*build_messages(question, passages, prompt or load_prompt("answer")))
    return parse_reply(raw, passages)


def parse_reply(raw: str, passages: Sequence[Passage]) -> Answer:
    try:
        reply = json.loads(raw)
        text = reply.get("answer")
        short = reply.get("short_answer")
        cited = reply.get("citations") or []
    except (ValueError, AttributeError):
        return Answer(
            "The model returned an answer we couldn't read. Please try again.", status="error"
        )
    if not isinstance(text, str) or not text.strip():
        return Answer(NOT_FOUND, status="not_found")

    citations: list[Citation] = []
    renumber: dict[int, int] = {}  # passage number -> position in citations
    by_quote: dict[str, int] = {}  # overlapping chunks can hold the same sentence; cite it once
    dropped = 0
    for item in cited if isinstance(cited, list) else []:
        n, quote = _citation_fields(item)
        if (
            n is None
            or not 1 <= n <= len(passages)
            or not quote_matches(quote, passages[n - 1].text)
        ):
            dropped += 1
        elif n not in renumber:  # one quote per passage is enough
            key = _normalize(quote).lower()
            if key not in by_quote:
                by_quote[key] = len(citations) + 1
                citations.append(Citation(passages[n - 1].id, quote.strip()))
            renumber[n] = by_quote[key]

    # Point markers at verified citations, splitting groups like [3, 4] into [3][4];
    # markers for dropped ones vanish with their space.
    def remap(m: re.Match[str]) -> str:
        found = (renumber.get(int(n)) for n in m[2].split(","))
        new = list(dict.fromkeys(n for n in found if n))
        return m[1] + "".join(f"[{n}]" for n in new) if new else ""

    text = re.sub(r"(\s*)\[(\d+(?:\s*,\s*\d+)*)\]", remap, text).strip()
    text = re.sub(r"(\[\d+\])(?:\s*\1)+", r"\1", text)  # two passages merged into one quote
    status: Status = "answered" if citations else "unverified"
    short = short.strip() if isinstance(short, str) else ""
    return Answer(text, tuple(citations), status, dropped, short or text)


def _citation_fields(item: object) -> tuple[int | None, str]:
    if not isinstance(item, dict):
        return None, ""
    passage, quote = item.get("passage"), item.get("quote")
    try:
        return int(passage), quote if isinstance(quote, str) else ""  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None, ""
