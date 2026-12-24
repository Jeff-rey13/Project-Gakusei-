import pytest

from engine.chunking import Chunk
from engine.overview import inventory, is_inventory, is_overview, opening_chunks


@pytest.mark.parametrize(
    "question",
    [
        "2 source uploaded right?",
        "How many files do I have?",
        "Which documents did I add?",
        "how many pages is it?",
    ],
)
def test_inventory_questions(question: str) -> None:
    assert is_inventory(question)


@pytest.mark.parametrize(
    "question",
    [
        "what does my source say?",
        "Summarise my sources",
        "What is this document about?",
        "give me the main points",
        "how about this source",
        "and the other file?",
        "more detailed",
        "tell me more please",
        "i want the source to summarised deatiled explanation",
        "Who wrote this?",
        "who is the author",
        "who's the author of this novel?",
        "What's the title of this book?",
        "what is the document's title",
    ],
)
def test_overview_questions(question: str) -> None:
    assert is_overview(question)


@pytest.mark.parametrize(
    "question",
    [
        "Give more detail on the 1837 party",
        "When do owls hunt?",
        "What does the owl eat?",
        "Which file mentions pricing?",
        "Who wrote the letter to the council?",
        "What is the title of chapter 3?",
    ],
)
def test_ordinary_questions_go_to_search(question: str) -> None:
    assert not is_inventory(question) and not is_overview(question)


def test_inventory_lists_names_and_pages() -> None:
    assert inventory([("a.pdf", 4), ("b.pdf", 1)]) == (
        "You have 2 sources selected: a.pdf (4 pages) and b.pdf (1 page)."
    )


def test_opening_chunks_take_turns_between_files() -> None:
    def chunks(file: str, n: int) -> list[Chunk]:
        return [Chunk(f"{file}:{i}", file, file, 1, "x", "text") for i in range(n)]

    picked = opening_chunks([chunks("a", 3), chunks("b", 1)], limit=3)
    assert [c.id for c in picked] == ["a:0", "b:0", "a:1"]
