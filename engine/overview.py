"""Questions that aren't about any one passage.

"How many files did I upload?" is a fact about the session, so code answers it.
"Summarise this" has no passage that matches it better than the rest, so the
re-ranker scores everything low and the not-found gate would refuse. For those
we hand the model the opening passages of each file instead of search results;
the quote check still applies to whatever it writes.
"""

import re
from collections.abc import Sequence
from itertools import chain, zip_longest

from engine.chunking import Chunk

OPENING_PASSAGES = 5

_DOC = r"(?:document|doc|file|pdf|source|paper|text|report)s?"
_INVENTORY = re.compile(
    rf"\bhow\s+many\s+(?:{_DOC}|pages)\b|\b(?:which|what)\s+{_DOC}\s+(?:have|did|do|are)\b"
    rf"|\b{_DOC}\s+(?:are\s+|were\s+)?uploaded\b|\buploaded\s+(?:right|correctly)\b",
    re.IGNORECASE,
)
_OVERVIEW = re.compile(
    rf"\bsummar(?:y|i[sz](?:e|ed|ing))\b|\boverview\b|\bgist\b|\btl;?dr\b|\bmain\s+(?:points|ideas|topics)\b"
    rf"|\bwhat\s+(?:is|are)\s+(?:this|these|the|my)\s+{_DOC}\s+about\b"
    rf"|\bwhat\s+(?:does|do)\s+(?:this|these|the|my)\s+{_DOC}\s+(?:say|cover|contain)\b",
    re.IGNORECASE,
)
# Title pages and bylines sit at the start of a file, where search rarely looks.
_WORK = rf"(?:{_DOC}|books?|novels?|articles?|essays?|stor(?:y|ies))"
_FRONT_MATTER = re.compile(
    r"\bwho\s+(?:wrote|authored)\s+(?:this|these|it)\b|\bwho\s+(?:is|are)\s+the\s+authors?\W*$"
    rf"|\bwho\s+(?:wrote|authored)\s+(?:the|my)\s+{_WORK}\W*$"
    rf"|\bauthors?\s+of\s+(?:this|these|it\b|(?:the|my)\s+{_WORK}\b)"
    rf"|\bwhat(?:'s|\s+is)\s+the\s+(?:title|name)\s+of\s+(?:this|the|my)\s+{_WORK}\b"
    rf"|\b(?:this|the|my)\s+{_WORK}(?:'s)?\s+(?:title|author)s?\b",
    re.IGNORECASE,
)
# With history, follow-ups are rewritten before they get here. Without it, a bare
# "more detailed" has nothing to search for, so the opening passages are the best guess.
_FOLLOW_UP = re.compile(
    r"^\W*(?:(?:give\s+me\s+|i\s+want\s+)?(?:more|more\s+detail(?:s|ed)?|in\s+(?:more\s+)?detail"
    r"|elaborate|tell\s+me\s+more|go\s+on|continue|explain\s+(?:more|further))"
    r"(?:\s+please)?)\W*$",
    re.IGNORECASE,
)


def is_inventory(question: str) -> bool:
    return bool(_INVENTORY.search(question))


# Words that carry no topic. A question made only of these plus "source"/"file"
# ("how about this source?") is asking for an overview, not for a fact.
_FILLER = frozenset(
    (
        "a",
        "about",
        "all",
        "and",
        "another",
        "any",
        "anything",
        "are",
        "can",
        "could",
        "describe",
        "do",
        "does",
        "explain",
        "first",
        "give",
        "how",
        "in",
        "is",
        "it",
        "me",
        "my",
        "of",
        "on",
        "one",
        "other",
        "please",
        "read",
        "say",
        "says",
        "second",
        "show",
        "so",
        "tell",
        "that",
        "the",
        "then",
        "these",
        "this",
        "what",
        "whats",
        "us",
        "you",
    )
)
_DOC_WORD = re.compile(rf"{_DOC}$")


def is_overview(question: str) -> bool:
    if any(p.search(question) for p in (_OVERVIEW, _FRONT_MATTER)) or _FOLLOW_UP.match(question):
        return True
    words = re.findall(r"[a-z]+", question.lower())
    docs = [w for w in words if _DOC_WORD.match(w)]
    return bool(docs) and all(w in _FILLER or _DOC_WORD.match(w) for w in words)


def inventory(files: Sequence[tuple[str, int]]) -> str:
    """`files` is (name, page count) for each selected file."""
    names = [f"{name} ({pages} {'page' if pages == 1 else 'pages'})" for name, pages in files]
    listed = names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"
    count = "1 source" if len(files) == 1 else f"{len(files)} sources"
    return f"You have {count} selected: {listed}."


def opening_chunks(
    per_file: Sequence[Sequence[Chunk]], limit: int = OPENING_PASSAGES
) -> list[Chunk]:
    """Take each file's first chunk, then each file's second, and so on, so every file is heard."""
    interleaved = chain.from_iterable(zip_longest(*per_file))
    return [c for c in interleaved if c is not None][:limit]
