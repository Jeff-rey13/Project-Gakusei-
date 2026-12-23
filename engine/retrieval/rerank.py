"""Re-rank the top candidates with a cross-encoder that reads query and passage together."""

from collections.abc import Mapping

from engine.retrieval import Hit, Index
from engine.retrieval.models import Scorer, reranker

# The cross-encoder runs once per candidate, so depth is the cost knob.
RERANK_DEPTH = 20


class RerankIndex:
    def __init__(
        self,
        base: Index,
        texts: Mapping[str, str],
        scorer: Scorer | None = None,
        depth: int = RERANK_DEPTH,
    ) -> None:
        self.ids = base.ids
        self._base = base
        self._texts = texts
        self._scorer = scorer or reranker()
        self._depth = depth

    def search(self, query: str, k: int) -> list[Hit]:
        candidates = self._base.search(query, max(k, self._depth))
        scores = self._scorer.score(query, [self._texts[h.id] for h in candidates])
        ranked = sorted(zip(candidates, scores, strict=True), key=lambda pair: -pair[1])
        return [Hit(hit.id, score) for hit, score in ranked[:k]]
