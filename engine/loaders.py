"""Turn uploaded bytes into pages of text, keeping page numbers.

The file type comes from magic bytes, never the file name. DOCX has no real
pages, so page numbers follow the page breaks Word stores in the XML.
"""

import io
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

import docx
from docx.oxml.ns import qn
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from engine.tables import pdf_tables, to_markdown

# A page with less real text than this is treated as having no text layer.
MIN_TEXT_CHARS = 10


class FileKind(StrEnum):
    PDF = "pdf"
    DOCX = "docx"
    TXT = "txt"


class UnsupportedFileError(ValueError):
    """Raised for files we refuse to parse. The message is safe to show users."""


@dataclass(frozen=True, slots=True)
class Page:
    number: int
    text: str
    image_count: int = 0
    tables: tuple[str, ...] = ()

    @property
    def has_text_layer(self) -> bool:
        return bool(self.tables) or len("".join(self.text.split())) >= MIN_TEXT_CHARS


def sniff(data: bytes) -> FileKind:
    if data.startswith(b"%PDF-"):
        return FileKind.PDF
    if data.startswith(b"PK\x03\x04"):
        return _sniff_zip(data)
    if data.startswith(b"\xd0\xcf\x11\xe0"):
        # OLE container: legacy .doc or a password-protected Office file.
        raise UnsupportedFileError("Encrypted or legacy Word files aren't supported.")
    head = data[:8192]
    if b"\x00" not in head:
        try:
            head.decode("utf-8")
            return FileKind.TXT
        except UnicodeDecodeError as exc:
            # A multi-byte character cut off at the 8 KB boundary is still text.
            if exc.start >= len(head) - 3:
                return FileKind.TXT
    raise UnsupportedFileError("Only PDF, DOCX and TXT files are supported.")


def _sniff_zip(data: bytes) -> FileKind:
    try:
        names = set(zipfile.ZipFile(io.BytesIO(data)).namelist())
    except zipfile.BadZipFile as exc:
        raise UnsupportedFileError("The file looks damaged.") from exc
    if "word/document.xml" not in names:
        raise UnsupportedFileError("Only PDF, DOCX and TXT files are supported.")
    if any(name.lower().endswith("vbaproject.bin") for name in names):
        raise UnsupportedFileError("Files with macros aren't accepted.")
    return FileKind.DOCX


def load(data: bytes) -> list[Page]:
    kind = sniff(data)
    pages = {FileKind.PDF: _load_pdf, FileKind.DOCX: _load_docx, FileKind.TXT: _load_txt}[kind](
        data
    )
    return pages or [Page(number=1, text="")]


def _load_pdf(data: bytes) -> list[Page]:
    try:
        reader = PdfReader(io.BytesIO(data))
    except PdfReadError as exc:
        raise UnsupportedFileError("The PDF looks damaged.") from exc
    if reader.is_encrypted:
        raise UnsupportedFileError("Password-protected PDFs aren't supported.")
    tables = pdf_tables(data)
    pages = []
    for number, page in enumerate(reader.pages, start=1):
        found = tables.get(number)
        # On pages with tables, keep only the text outside them so table
        # contents aren't indexed twice.
        text = found.text_outside if found else page.extract_text() or ""
        pages.append(Page(number, text, _count_pdf_images(page), found.tables if found else ()))
    return pages


def _count_pdf_images(page: Any) -> int:
    # pypdf decodes every image to list them; a broken image shouldn't sink the page.
    try:
        return len(page.images)
    except Exception:
        return 0


def _load_txt(data: bytes) -> list[Page]:
    text = data.decode("utf-8-sig", errors="replace")
    # Form feeds are the only page marker plain text has.
    return [Page(number=i, text=part) for i, part in enumerate(text.split("\f"), start=1)]


class _Break:
    pass


class _Image:
    pass


_BREAK, _IMAGE = _Break(), _Image()
_W = {name: qn(f"w:{name}") for name in ("t", "tab", "br", "p", "tbl", "tr", "tc", "type")}
_RENDERED_BREAK = qn("w:lastRenderedPageBreak")
_DRAWINGS = {qn("w:drawing"), qn("w:pict")}


def _load_docx(data: bytes) -> list[Page]:
    pages: list[Page] = []
    text: list[str] = []
    tables: list[str] = []
    images = 0

    def flush() -> None:
        nonlocal images
        pages.append(Page(len(pages) + 1, "".join(text).strip(), images, tuple(tables)))
        text.clear()
        tables.clear()
        images = 0

    for event in _walk(docx.Document(io.BytesIO(data)).element.body):
        if isinstance(event, str):
            text.append(event)
        elif isinstance(event, tuple):
            if md := to_markdown(event):
                tables.append(md)
        elif event is _IMAGE:
            images += 1
        # Word often writes an explicit break and a rendered one at the same
        # spot; ignoring breaks on an empty page avoids counting it twice.
        elif "".join(text).strip() or tables or images:
            flush()
    flush()
    return pages


def _walk(el: Any) -> Iterator[str | _Break | _Image | tuple[tuple[str, ...], ...]]:
    """Yield text, breaks, images and table rows in reading order."""
    for child in el:
        tag = child.tag
        if tag == _W["t"]:
            yield child.text or ""
        elif tag == _W["tab"]:
            yield "\t"
        elif tag == _RENDERED_BREAK or (tag == _W["br"] and child.get(_W["type"]) == "page"):
            yield _BREAK
        elif tag in _DRAWINGS:
            yield _IMAGE
        elif tag == _W["tbl"]:
            yield _table_rows(child)
        else:
            if tag == _W["p"]:
                yield "\n"
            yield from _walk(child)


def _table_rows(tbl: Any) -> tuple[tuple[str, ...], ...]:
    return tuple(
        tuple("".join(t.text or "" for t in tc.iter(_W["t"])) for tc in tr.iter(_W["tc"]))
        for tr in tbl.iter(_W["tr"])
    )


def page_warnings(pages: list[Page]) -> list[str]:
    warnings = []
    for page in pages:
        if page.image_count and not page.has_text_layer:
            warnings.append(
                f"Page {page.number} has no text layer (looks like a scan), "
                "so it can't be searched."
            )
        elif page.image_count:
            noun = "image" if page.image_count == 1 else "images"
            warnings.append(
                f"Page {page.number} has {page.image_count} {noun}; "
                "text inside images can't be read."
            )
    return warnings
