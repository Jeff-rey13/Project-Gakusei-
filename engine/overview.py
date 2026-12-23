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
    rf"\bhow\s+many\s+{_DOC}\b|\b(?:which|what)\s+{_DOC}\s+(?:have|did|do|are)\b"
    rf"|\b{_DOC}\s+(?:are\s+|were\s+)?uploaded\b|\buploaded\s+(?:right|correctly)\b",
    re.IGNORECASE,
)
_OVERVIEW = re.compile(
    rf"\bsummar(?:y|ise|ize)\b|\boverview\b|\bgist\b|\btl;?dr\b|\bmain\s+(?:points|ideas|topics)\b"
    rf"|\bwhat\s+(?:is|are)\s+(?:this|these|the|my)\s+{_DOC}\s+about\b"
    rf"|\bwhat\s+(?:does|do)\s+(?:this|these|the|my)\s+{_DOC}\s+(?:say|cover|contain)\b",
    re.IGNORECASE,
)


def is_inventory(question: str) -> bool:
    return bool(_INVENTORY.search(question))


def is_overview(question: str) -> bool:
    return bool(_OVERVIEW.search(question))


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
