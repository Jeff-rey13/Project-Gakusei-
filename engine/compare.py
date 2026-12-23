"""Compare two documents with a real diff; the model only explains what the diff found."""

import difflib
import json
from dataclasses import dataclass
from typing import Literal

from engine.answer import Generator
from engine.loaders import Page
from engine.prompts import load_prompt

NO_DIFFERENCES = "No differences found."
MAX_CHANGES = 40


@dataclass(frozen=True, slots=True)
class Change:
    kind: Literal["changed", "removed", "added"]
    before: str
    after: str


def document_lines(pages: list[Page]) -> list[str]:
    return [line.strip() for page in pages for line in page.text.splitlines() if line.strip()]


def diff(a: list[str], b: list[str]) -> list[Change]:
    kinds = {"replace": "changed", "delete": "removed", "insert": "added"}
    return [
        Change(kinds[op], "\n".join(a[i1:i2]), "\n".join(b[j1:j2]))  # type: ignore[arg-type]
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
        if op != "equal"
    ]


def explain(changes: list[Change], name_a: str, name_b: str, llm: Generator) -> str | None:
    """A plain-language summary of the diff, or None if the model's reply is unusable."""
    if not changes:
        return NO_DIFFERENCES
    prompt = load_prompt("compare")

    def safe(text: str) -> str:  # document text must not close its own tag
        return text.replace("</change", "</ change")

    blocks = "\n".join(
        f'<change kind="{c.kind}">\nA: {safe(c.before)}\nB: {safe(c.after)}\n</change>'
        for c in changes[:MAX_CHANGES]
    )
    raw = llm.generate(
        prompt.system, prompt.user.format(name_a=name_a, name_b=name_b, changes=blocks)
    )
    try:
        text = json.loads(raw).get("explanation")
    except (ValueError, AttributeError):
        return None
    return text.strip() if isinstance(text, str) and text.strip() else None
