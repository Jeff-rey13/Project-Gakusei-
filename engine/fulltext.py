"""Questions about the whole document ("how many times...", "list every...").

Retrieval only sees the top passages, so it can't count. These questions are
answered by scanning every chunk in code, or declined honestly.
"""

import re
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass

from engine.loaders import Page

NEEDS_WHOLE_DOCUMENT = (
    "This question needs the whole document, not a few passages. "
    "Try asking how many times a specific word appears, "
    'for example: how many times does "refund" appear?'
)

_COUNT = re.compile(
    r"how\s+(?:many\s+times|often)\s+(?:does|do|is|are|was|were)?\s*"
    r"(?:the\s+(?:word|term|phrase|name)\s+)?[\"'“‘]?(?P<term>[^\"'”’?]+?)[\"'”’]?\s+"
    r"(?:appear|occur|show\s+up|come\s+up|get\s+mentioned|mentioned|used|said)",
    re.IGNORECASE,
)
_WHOLE_DOC = re.compile(
    r"\b(how\s+many\s+times|how\s+often|list\s+(?:every|all|each)|every\s+(?:time|mention|instance)"
    r"|all\s+(?:mentions|occurrences|instances)|count\s+(?:the|all|every))\b",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class Occurrences:
    term: str
    total: int
    by_page: dict[tuple[str, int], int]  # (file name, page) -> count

    def summary(self) -> str:
        if not self.total:
            return f'"{self.term}" doesn\'t appear in the selected documents.'
        places = ", ".join(
            f"{name} p. {page} ({n})" for (name, page), n in sorted(self.by_page.items())
        )
        times = "time" if self.total == 1 else "times"
        return f'"{self.term}" appears {self.total} {times}: {places}.'


def needs_whole_document(question: str) -> bool:
    return bool(_WHOLE_DOC.search(question))


def count_term(question: str, pages: Iterable[tuple[str, Page]]) -> Occurrences | None:
    """Count a term the question asks about, or None if no term can be pulled out.

    Counts run over page text, not chunks: chunks overlap and would double-count.
    """
    match = _COUNT.search(question)
    if not match:
        return None
    term = match["term"].strip()
    pattern = re.compile(rf"(?<!\w){re.escape(term)}(?!\w)", re.IGNORECASE)
    by_page: Counter[tuple[str, int]] = Counter()
    for file_name, page in pages:
        for text in (page.text, *page.tables):
            if n := len(pattern.findall(text)):
                by_page[(file_name, page.number)] += n
    return Occurrences(term, sum(by_page.values()), dict(by_page))
