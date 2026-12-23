from engine.retrieval.methods import METHODS, RetrievalMethods
from engine.retrieval.rerank import RerankIndex
from tests.engine.fakes import BagOfWords, LengthScorer
from tests.engine.test_hybrid import Fixed

TEXTS = {"a": "a long passage about owls", "b": "owls", "c": "a medium owl text"}


def test_reranks_only_the_top_candidates() -> None:
    base = Fixed(["a", "c", "b"])
    hits = RerankIndex(base, TEXTS, LengthScorer(), depth=2).search("owls", k=2)
    assert base.asked_for == [2]
    assert [h.id for h in hits] == ["c", "a"]  # b was never a candidate


def test_all_four_methods_share_one_corpus() -> None:
    docs = {
        "owl": "the owl hunts at night",
        "tea": "tea is brewed with hot water",
        "cat": "a cat sleeps all day",
    }
    methods = RetrievalMethods.build(list(docs), list(docs.values()), BagOfWords(), LengthScorer())
    results = methods.search_all("owl night", k=2)
    assert set(results) == set(METHODS)
    assert all(hits[0].id == "owl" for name, hits in results.items() if name != "rerank")
