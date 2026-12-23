from engine.fulltext import count_term, needs_whole_document
from engine.loaders import Page

PAGES = [
    ("a.pdf", Page(1, "Refunds are rare. A refund needs a receipt.")),
    ("a.pdf", Page(2, "No refund after 30 days. Refundable items are listed.")),
]


def test_counts_whole_words_per_page() -> None:
    found = count_term('How many times does "refund" appear?', PAGES)
    assert found is not None
    assert found.total == 2  # "Refunds" and "Refundable" are different words
    assert found.by_page == {("a.pdf", 1): 1, ("a.pdf", 2): 1}
    assert found.summary() == '"refund" appears 2 times: a.pdf p. 1 (1), a.pdf p. 2 (1).'


def test_unquoted_terms_and_zero_counts() -> None:
    found = count_term("how often is the word warranty mentioned", PAGES)
    assert found is not None
    assert found.summary() == '"warranty" doesn\'t appear in the selected documents.'


def test_whole_document_questions_are_detected() -> None:
    assert needs_whole_document("List every deadline in the contract")
    assert needs_whole_document("How many times is Alice mentioned?")
    assert not needs_whole_document("When is the deadline?")
    assert count_term("List every deadline", PAGES) is None
