from engine.loaders import load
from engine.tables import to_markdown
from tests.factories import make_docx, make_pdf

ROWS = [["Region", "Revenue"], ["North", "120"], ["South", "95"]]
EXPECTED = "| Region | Revenue |\n| --- | --- |\n| North | 120 |\n| South | 95 |"


def test_to_markdown_renders_header_and_rows() -> None:
    assert to_markdown(ROWS) == EXPECTED


def test_to_markdown_cleans_cells() -> None:
    rows: list[list[str | None]] = [["a|b", None], ["multi\nline", "  x  "]]
    assert to_markdown(rows) == "| a\\|b |  |\n| --- | --- |\n| multi line | x |"


def test_to_markdown_pads_ragged_rows() -> None:
    assert to_markdown([["a", "b"], ["c"]]) == "| a | b |\n| --- | --- |\n| c |  |"


def test_to_markdown_rejects_boxes_that_arent_tables() -> None:
    assert to_markdown([["only one row", "x"]]) is None
    assert to_markdown([["one"], ["column"]]) is None
    assert to_markdown([["", ""], [None, None]]) is None


def test_pdf_table_becomes_markdown_and_leaves_the_page_text() -> None:
    (page,) = load(make_pdf(["Quarterly results are below."], table=ROWS))
    assert page.tables == (EXPECTED,)
    assert "Quarterly results" in page.text
    assert "North" not in page.text


def test_docx_table_keeps_its_page() -> None:
    pages = load(make_docx(["intro text on page one", "page two text"], table=ROWS))
    assert pages[0].tables == ()
    assert pages[1].tables == (EXPECTED,)
    assert "North" not in pages[1].text
