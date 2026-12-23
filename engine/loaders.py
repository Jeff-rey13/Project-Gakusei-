"""Turn uploaded bytes into pages of text, keeping page numbers.

The file type comes from magic bytes, never the file name. DOCX has no real
pages, so page numbers follow the page breaks Word stores in the XML.
"""

import io
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass
from enum import StrEnum

import docx
from docx.oxml.ns import qn
from pypdf import PdfReader
from pypdf.errors import PdfReadError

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

    @property
    def has_text_layer(self) -> bool:
        return len("".join(self.text.split())) >= MIN_TEXT_CHARS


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
    return [
        Page(number=i, text=page.extract_text() or "", image_count=_count_pdf_images(page))
        for i, page in enumerate(reader.pages, start=1)
    ]


def _count_pdf_images(page: object) -> int:
    # pypdf decodes every image to list them; a broken image shouldn't sink the page.
    try:
        return len(page.images)  # type: ignore[attr-defined]
    except Exception:
        return 0


def _load_txt(data: bytes) -> list[Page]:
    text = data.decode("utf-8-sig", errors="replace")
    # Form feeds are the only page marker plain text has.
    return [Page(number=i, text=part) for i, part in enumerate(text.split("\f"), start=1)]


def _load_docx(data: bytes) -> list[Page]:
    body = docx.Document(io.BytesIO(data)).element.body
    pages: list[Page] = []
    text: list[str] = []
    images = 0

    def flush() -> None:
        nonlocal text, images
        pages.append(Page(number=len(pages) + 1, text="".join(text).strip(), image_count=images))
        text, images = [], 0

    for event in _docx_events(body):
        if event == "break":
            # Word often writes both an explicit break and a rendered one at the
            # same spot; skipping breaks on an empty page avoids counting it twice.
            if "".join(text).strip() or images:
                flush()
        elif event == "image":
            images += 1
        else:
            text.append(event)
    flush()
    return pages


_PAGE_BREAKS = {qn("w:lastRenderedPageBreak")}
_BR, _TEXT, _TAB, _PARA, _CELL = qn("w:br"), qn("w:t"), qn("w:tab"), qn("w:p"), qn("w:tc")
_DRAWINGS = {qn("w:drawing"), qn("w:pict")}


def _docx_events(body: object) -> Iterator[str]:
    """Walk the document in reading order, yielding text, "break" and "image"."""
    for el in body.iter():  # type: ignore[attr-defined]
        tag = el.tag
        if tag == _TEXT:
            yield el.text or ""
        elif tag == _TAB:
            yield "\t"
        elif tag in _PAGE_BREAKS or (tag == _BR and el.get(qn("w:type")) == "page"):
            yield "break"
        elif tag in _DRAWINGS:
            yield "image"
        elif tag == _PARA:
            yield "\n"
        elif tag == _CELL:
            yield " | "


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
