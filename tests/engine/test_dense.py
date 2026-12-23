from engine.retrieval.dense import DenseIndex
from tests.engine.fakes import BagOfWords


def test_ranks_by_cosine_similarity() -> None:
    texts = ["owl owl", "tea", "owl cat cat", "owl cat"]
    hits = DenseIndex(["a", "b", "c", "d"], texts, BagOfWords()).search("owl", k=3)
    assert [h.id for h in hits] == ["a", "d", "c"]
    assert hits[0].score == 1.0


def test_queries_are_marked_as_queries() -> None:
    encoder = BagOfWords()
    DenseIndex(["a"], ["owl"], encoder).search("find owls", k=1)
    assert encoder.queries == ["find owls"]


def test_k_is_capped_and_empty_corpus_is_fine() -> None:
    assert len(DenseIndex(["a", "b"], ["owl", "tea"], BagOfWords()).search("owl", k=10)) == 2
    assert DenseIndex([], [], BagOfWords()).search("owl", k=3) == []
