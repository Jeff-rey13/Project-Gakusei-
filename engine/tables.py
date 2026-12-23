"""Extract tables as Markdown so rows and columns survive chunking."""

import io
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

import pdfplumber

Rows = Sequence[Sequence[str | None]]


@dataclass(frozen=True, slots=True)
class PdfPageTables:
    tables: tuple[str, ...]
    text_outside: str


def to_markdown(rows: Rows) -> str | None:
    """Render rows as a Markdown table, or None if it isn't really a table."""
    cleaned = [[_cell(c) for c in row] for row in rows if any(c and c.strip() for c in row)]
    width = max((len(r) for r in cleaned), default=0)
    # One row or one column is usually a ruled box around text, not a table.
    if len(cleaned) < 2 or width < 2:
        return None
    cleaned = [r + [""] * (width - len(r)) for r in cleaned]
    header, *body = cleaned
    lines = [_row(header), _row(["---"] * width), *(_row(r) for r in body)]
    return "\n".join(lines)


def _cell(value: str | None) -> str:
    return " ".join((value or "").split()).replace("|", "\\|")


def _row(cells: list[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def pdf_tables(data: bytes) -> dict[int, PdfPageTables]:
    """Tables per 1-based page number, only for pages that have any."""
    found: dict[int, PdfPageTables] = {}
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for number, page in enumerate(pdf.pages, start=1):
            tables = page.find_tables()
            markdown = tuple(md for t in tables if (md := to_markdown(t.extract())))
            if not markdown:
                continue
            outside = page.filter(_outside([t.bbox for t in tables]))
            found[number] = PdfPageTables(markdown, outside.extract_text() or "")
    return found


Box = tuple[float, float, float, float]


def _outside(boxes: list[Box]) -> Callable[[dict[str, Any]], bool]:
    """Keep page objects whose centre falls outside every table box."""

    def keep(obj: dict[str, Any]) -> bool:
        if "x0" not in obj:
            return True
        cx, cy = (obj["x0"] + obj["x1"]) / 2, (obj["top"] + obj["bottom"]) / 2
        return not any(x0 <= cx <= x1 and top <= cy <= bottom for x0, top, x1, bottom in boxes)

    return keep
