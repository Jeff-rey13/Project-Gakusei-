"""Split pages into overlapping word windows that never cross a page."""

import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from typing import Literal

from engine.loaders import Page

CHUNK_WORDS = 200
OVERLAP_WORDS = 40

_WORD = re.compile(r"\S+")


@dataclass(frozen=True, slots=True)
class Chunk:
    id: str
    file_id: str
    file_name: str
    page: int
    text: str
    kind: Literal["text", "table"] = "text"


def windows(text: str, size: int = CHUNK_WORDS, overlap: int = OVERLAP_WORDS) -> Iterator[str]:
    """Yield slices of ``text`` holding ``size`` words, ``overlap`` shared with the last.

    Slicing the original string (rather than re-joining words) keeps line breaks
    and spacing, so a quote copied from a chunk matches the source exactly.
    """
    if not 0 <= overlap < size:
        raise ValueError("overlap must be smaller than size")
    spans = [m.span() for m in _WORD.finditer(text)]
    step = size - overlap
    for start in range(0, len(spans), step):
        window = spans[start : start + size]
        yield text[window[0][0] : window[-1][1]]
        if start + size >= len(spans):
            break


def split_table(markdown: str, size: int = CHUNK_WORDS) -> Iterator[str]:
    """Split a long Markdown table by rows, repeating the header on each piece."""
    header, rule, *rows = markdown.splitlines()
    piece: list[str] = []
    words = 0
    for row in rows:
        row_words = len(row.split())
        if piece and words + row_words > size:
            yield "\n".join([header, rule, *piece])
            piece, words = [], 0
        piece.append(row)
        words += row_words
    yield "\n".join([header, rule, *piece])


def chunk_pages(
    pages: Iterable[Page],
    file_id: str,
    file_name: str,
    size: int = CHUNK_WORDS,
    overlap: int = OVERLAP_WORDS,
) -> list[Chunk]:
    chunks: list[Chunk] = []

    def add(page: int, text: str, kind: Literal["text", "table"]) -> None:
        chunks.append(Chunk(f"{file_id}:{len(chunks)}", file_id, file_name, page, text, kind))

    for page in pages:
        for text in windows(page.text, size, overlap):
            add(page.number, text, "text")
        for table in page.tables:
            for piece in split_table(table, size):
                add(page.number, piece, "table")
    return chunks
