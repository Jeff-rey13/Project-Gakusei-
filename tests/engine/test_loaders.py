import io
import zipfile

import pytest
from pypdf import PdfReader, PdfWriter

from engine.loaders import FileKind, UnsupportedFileError, load, page_warnings, sniff
from tests.factories import make_docx, make_pdf

LOREM = "The quick brown fox jumps over the lazy dog."


def test_pdf_keeps_page_numbers() -> None:
    pages = load(make_pdf(["first page " + LOREM, "second page " + LOREM]))
    assert [p.number for p in pages] == [1, 2]
    assert "first page" in pages[0].text
    assert "second page" in pages[1].text


def test_scanned_page_is_flagged() -> None:
    pages = load(make_pdf([LOREM, None]))
    assert pages[0].has_text_layer
    assert not pages[1].has_text_layer
    assert page_warnings(pages) == [
        "Page 2 has no text layer (looks like a scan), so it can't be searched."
    ]


def test_images_on_text_pages_get_a_softer_warning() -> None:
    pages = load(make_pdf([LOREM], image_on=frozenset({1})))
    assert page_warnings(pages) == ["Page 1 has 1 image; text inside images can't be read."]


def test_docx_pages_follow_page_breaks() -> None:
    pages = load(make_docx(["alpha " + LOREM, "beta " + LOREM, "gamma " + LOREM]))
    assert [p.number for p in pages] == [1, 2, 3]
    assert pages[2].text.startswith("gamma")


def test_txt_splits_on_form_feed_and_strips_bom() -> None:
    pages = load("﻿one\ftwo".encode())
    assert [(p.number, p.text) for p in pages] == [(1, "one"), (2, "two")]


def test_empty_text_file_yields_one_blank_page() -> None:
    assert [p.text for p in load(b"")] == [""]


@pytest.mark.parametrize(
    ("data", "kind"),
    [(b"%PDF-1.7 ...", FileKind.PDF), ("héllo wörld".encode(), FileKind.TXT)],
)
def test_sniff_reads_magic_bytes(data: bytes, kind: FileKind) -> None:
    assert sniff(data) is kind


def test_sniff_ignores_a_split_utf8_char_at_the_boundary() -> None:
    data = b"a" * 8191 + "é".encode()
    assert sniff(data) is FileKind.TXT


@pytest.mark.parametrize(
    "data",
    [
        b"MZ\x90\x00\x03\x00\x00\x00",  # a Windows .exe renamed to .pdf or .txt
        b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1",  # encrypted Office file
        b"PK\x03\x04 not really a zip",
    ],
)
def test_sniff_rejects_other_files(data: bytes) -> None:
    with pytest.raises(UnsupportedFileError):
        sniff(data)


def test_docx_with_macros_is_rejected() -> None:
    buf = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(make_docx([LOREM]))) as src, zipfile.ZipFile(buf, "w") as dst:
        for item in src.infolist():
            dst.writestr(item, src.read(item))
        dst.writestr("word/vbaProject.bin", b"\x00")
    with pytest.raises(UnsupportedFileError, match="macros"):
        load(buf.getvalue())


def test_encrypted_pdf_is_rejected() -> None:
    writer = PdfWriter()
    writer.append(PdfReader(io.BytesIO(make_pdf([LOREM]))))
    writer.encrypt("secret")
    buf = io.BytesIO()
    writer.write(buf)
    with pytest.raises(UnsupportedFileError, match="Password"):
        load(buf.getvalue())
