"""Hybrid retrieval: fuse keyword and embedding rankings with reciprocal rank fusion.

BM25 scores and cosine similarities live on different scales, so they can't be
added. RRF ignores scores and uses only positions: each list contributes
1 / (k + rank) for every document it returned.
"""

from collections import defaultdict
from collections.abc import Iterable, Sequence

from engine.retrieval import Hit, Index

# From Cormack et al. (2009); it damps the gap between rank 1 and rank 2, so
# agreement between methods matters more than one method's favourite.
RRF_K = 60
# How deep each method searches before fusing. A document ranked 40th by one
# method can still win if the other ranks it highly.
CANDIDATES = 50


def reciprocal_rank_fusion(rankings: Iterable[Sequence[Hit]], k: int = RRF_K) -> list[Hit]:
    scores: defaultdict[str, float] = defaultdict(float)
    for ranking in rankings:
        for rank, hit in enumerate(ranking, start=1):
            scores[hit.id] += 1 / (k + rank)
    # Ties are broken by id so results don't depend on dict order.
    return [Hit(i, s) for i, s in sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))]


class HybridIndex:
    def __init__(self, *indexes: Index, candidates: int = CANDIDATES) -> None:
        self.ids = indexes[0].ids
        self._indexes = indexes
        self._candidates = candidates

    def search(self, query: str, k: int) -> list[Hit]:
        depth = max(k, self._candidates)
        return reciprocal_rank_fusion(i.search(query, depth) for i in self._indexes)[:k]
