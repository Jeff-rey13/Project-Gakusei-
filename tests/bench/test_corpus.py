from bench.corpus import chunk_corpus
from engine.retrieval import Hit


def test_long_documents_split_and_map_back() -> None:
    corpus = {"long": " ".join(f"w{i}" for i in range(300)), "short": "tiny doc"}
    chunks = chunk_corpus(corpus, size=200, overlap=40)
    assert chunks.ids == ["long::0", "long::1", "short::0"]
    assert chunks.doc_of["long::1"] == "long"


def test_paragraph_mode_keeps_documents_whole() -> None:
    chunks = chunk_corpus({"a": "one two three"}, size=None)
    assert chunks.texts == ["one two three"]


def test_docs_keep_best_rank_and_drop_repeats() -> None:
    chunks = chunk_corpus({"a": "x " * 300, "b": "y"}, size=200, overlap=40)
    hits = [Hit("a::1", 3), Hit("b::0", 2), Hit("a::0", 1)]
    assert chunks.docs(hits) == ["a", "b"]
