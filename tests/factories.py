"""Build small real documents in memory so tests never depend on binary fixtures."""

import io

import docx
from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas


def _image() -> ImageReader:
    buf = io.BytesIO()
    Image.new("RGB", (40, 40), "gray").save(buf, format="PNG")
    buf.seek(0)
    return ImageReader(buf)


def make_pdf(
    pages: list[str | None],
    *,
    image_on: frozenset[int] = frozenset(),
    table: list[list[str]] | None = None,
) -> bytes:
    """One entry per page; None makes an image-only page, like a scan.

    ``table`` draws a ruled grid on page 1 so pdfplumber can find it.
    """
    buf = io.BytesIO()
    canvas = Canvas(buf, pagesize=A4)
    _, height = A4
    for number, text in enumerate(pages, start=1):
        if text is None or number in image_on:
            canvas.drawImage(_image(), 72, 72, 200, 200)
        y = height - 72
        for line in (text or "").splitlines():
            canvas.drawString(72, y, line)
            y -= 14
        if table and number == 1:
            _draw_table(canvas, table, top=y - 20)
        canvas.showPage()
    canvas.save()
    return buf.getvalue()


def _draw_table(canvas: Canvas, rows: list[list[str]], *, top: float) -> None:
    col_w, row_h, left = 120, 20, 72
    width, depth = col_w * len(rows[0]), row_h * len(rows)
    for r in range(len(rows) + 1):
        canvas.line(left, top - r * row_h, left + width, top - r * row_h)
    for c in range(len(rows[0]) + 1):
        canvas.line(left + c * col_w, top, left + c * col_w, top - depth)
    for r, row in enumerate(rows):
        for c, cell in enumerate(row):
            canvas.drawString(left + c * col_w + 4, top - (r + 1) * row_h + 6, cell)


def make_docx(pages: list[str], *, table: list[list[str]] | None = None) -> bytes:
    """Paragraphs per page, separated by explicit page breaks."""
    document = docx.Document()
    for i, text in enumerate(pages):
        if i:
            document.add_page_break()
        for line in text.splitlines():
            document.add_paragraph(line)
    if table:
        grid = document.add_table(rows=len(table), cols=len(table[0]))
        for r, row in enumerate(table):
            for c, cell in enumerate(row):
                grid.cell(r, c).text = cell
    buf = io.BytesIO()
    document.save(buf)
    return buf.getvalue()
