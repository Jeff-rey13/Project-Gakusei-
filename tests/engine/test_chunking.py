import pytest

from engine.chunking import chunk_pages, split_table, windows
from engine.loaders import Page


def numbered(n: int) -> str:
    return " ".join(f"w{i}" for i in range(n))


def test_short_text_is_one_window() -> None:
    assert list(windows("a few words", size=200, overlap=40)) == ["a few words"]


def test_empty_text_has_no_windows() -> None:
    assert list(windows("   \n ", size=200, overlap=40)) == []


def test_windows_overlap_by_the_requested_words() -> None:
    parts = [p.split() for p in windows(numbered(500), size=200, overlap=40)]
    assert [len(p) for p in parts] == [200, 200, 180]
    assert parts[0][-40:] == parts[1][:40]
    assert parts[1][-40:] == parts[2][:40]
    assert parts[-1][-1] == "w499"


def test_text_that_fits_exactly_has_no_trailing_sliver() -> None:
    parts = list(windows(numbered(360), size=200, overlap=40))
    assert len(parts) == 2


def test_windows_keep_original_spacing() -> None:
    (part,) = windows("line one\n\nline   two", size=10, overlap=2)
    assert part == "line one\n\nline   two"


def test_overlap_must_be_smaller_than_size() -> None:
    with pytest.raises(ValueError, match="overlap"):
        list(windows("x", size=10, overlap=10))


def test_long_tables_repeat_their_header() -> None:
    table = "| a | b |\n| --- | --- |\n" + "\n".join(f"| {i} | {i} |" for i in range(10))
    pieces = list(split_table(table, size=20))
    assert len(pieces) > 1
    assert all(p.startswith("| a | b |\n| --- | --- |\n| ") for p in pieces)
    rows = [line for p in pieces for line in p.splitlines()[2:]]
    assert rows == table.splitlines()[2:]


def test_chunks_carry_file_and_page_and_never_cross_pages() -> None:
    pages = [
        Page(1, numbered(250)),
        Page(2, "short page", tables=("| x | y |\n| --- | --- |\n| 1 | 2 |",)),
    ]
    chunks = chunk_pages(pages, file_id="f1", file_name="report.pdf")
    assert [(c.page, c.kind) for c in chunks] == [
        (1, "text"),
        (1, "text"),
        (2, "text"),
        (2, "table"),
    ]
    assert all(c.file_name == "report.pdf" for c in chunks)
    assert len({c.id for c in chunks}) == len(chunks)
    assert chunks[2].text == "short page"
