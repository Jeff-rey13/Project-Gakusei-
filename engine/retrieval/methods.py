"""The four retrieval methods, built once over the same corpus."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from engine.retrieval import Hit, Index
from engine.retrieval.bm25 import BM25Index
from engine.retrieval.dense import DenseIndex
from engine.retrieval.hybrid import HybridIndex
from engine.retrieval.models import Encoder, Scorer
from engine.retrieval.rerank import RerankIndex

Method = Literal["bm25", "embeddings", "hybrid", "rerank"]
METHODS: tuple[Method, ...] = ("bm25", "embeddings", "hybrid", "rerank")


@dataclass(frozen=True, slots=True)
class RetrievalMethods:
    bm25: Index
    embeddings: Index
    hybrid: Index
    rerank: Index

    @classmethod
    def build(
        cls,
        ids: Sequence[str],
        texts: Sequence[str],
        encoder: Encoder | None = None,
        scorer: Scorer | None = None,
        dense: Index | None = None,
    ) -> "RetrievalMethods":
        bm25 = BM25Index(ids, texts)
        dense = dense or DenseIndex(ids, texts, encoder)
        hybrid = HybridIndex(bm25, dense)
        rerank = RerankIndex(hybrid, dict(zip(ids, texts, strict=True)), scorer)
        return cls(bm25, dense, hybrid, rerank)

    def get(self, method: Method) -> Index:
        index: Index = getattr(self, method)
        return index

    def search_all(self, query: str, k: int) -> dict[Method, list[Hit]]:
        return {m: self.get(m).search(query, k) for m in METHODS}
