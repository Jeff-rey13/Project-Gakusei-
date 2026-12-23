"""Model names and lazy, process-wide loading (each model loads once, on first use)."""

from functools import cache
from typing import Protocol

import numpy as np
from numpy.typing import NDArray

EMBED_MODEL = "BAAI/bge-small-en-v1.5"
RERANK_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
# BGE was trained with this instruction on queries only, never on passages.
_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


class Encoder(Protocol):
    def encode(self, texts: list[str], *, is_query: bool) -> NDArray[np.float32]:
        """Unit-length vectors, one row per text."""
        ...


class BgeEncoder:
    def __init__(self) -> None:
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(EMBED_MODEL, device="cpu")

    def encode(self, texts: list[str], *, is_query: bool) -> NDArray[np.float32]:
        if is_query:
            texts = [_QUERY_PREFIX + t for t in texts]
        vectors = self._model.encode(texts, batch_size=64, normalize_embeddings=True)
        return np.asarray(vectors, dtype=np.float32)


@cache
def embedder() -> Encoder:
    return BgeEncoder()


class Scorer(Protocol):
    def score(self, query: str, passages: list[str]) -> list[float]:
        """Relevance of each passage to the query; higher is better."""
        ...


class MiniLMScorer:
    def __init__(self) -> None:
        from sentence_transformers import CrossEncoder

        self._model = CrossEncoder(RERANK_MODEL, device="cpu")

    def score(self, query: str, passages: list[str]) -> list[float]:
        if not passages:
            return []
        return [float(s) for s in self._model.predict([(query, p) for p in passages])]


@cache
def reranker() -> Scorer:
    return MiniLMScorer()
