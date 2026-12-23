from engine.retrieval.bm25 import BM25Index

DOCS = {
    "owl": "Owls hunt small mammals at night with silent flight.",
    "cat": "Cats sleep for most of the day and hunt at dusk.",
    "tea": "Green tea is brewed at a lower temperature than black tea.",
}


def index() -> BM25Index:
    return BM25Index(list(DOCS), list(DOCS.values()))


def test_ranks_the_matching_document_first() -> None:
    hits = index().search("when do owls hunt", k=3)
    assert hits[0].id == "owl"
    assert [h.score for h in hits] == sorted((h.score for h in hits), reverse=True)


def test_stemming_matches_word_forms() -> None:
    assert index().search("brewing", k=1)[0].id == "tea"


def test_documents_with_no_shared_words_are_dropped() -> None:
    assert [h.id for h in index().search("owls", k=3)] == ["owl"]
    assert index().search("zebra xylophone", k=3) == []


def test_k_larger_than_corpus_is_fine() -> None:
    assert len(index().search("hunt", k=50)) == 2


def test_empty_corpus_returns_nothing() -> None:
    assert BM25Index([], []).search("anything", k=5) == []
