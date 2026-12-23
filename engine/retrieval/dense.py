"""Embedding retrieval: cosine similarity between unit vectors is a dot product."""

from collections.abc import Sequence

import numpy as np
from numpy.typing import NDArray

from engine.retrieval import Hit
from engine.retrieval.models import Encoder, embedder


class DenseIndex:
    def __init__(
        self, ids: Sequence[str], texts: Sequence[str], encoder: Encoder | None = None
    ) -> None:
        self.ids = list(ids)
        self._encoder = encoder or embedder()
        self._vectors = (
            self._encoder.encode(list(texts), is_query=False)
            if self.ids
            else np.empty((0, 0), dtype=np.float32)
        )

    @classmethod
    def from_vectors(
        cls, ids: Sequence[str], vectors: NDArray[np.float32], encoder: Encoder | None = None
    ) -> "DenseIndex":
        """Reuse vectors computed earlier, e.g. once per uploaded file."""
        index = cls.__new__(cls)
        index.ids, index._encoder, index._vectors = list(ids), encoder or embedder(), vectors
        return index

    def search(self, query: str, k: int) -> list[Hit]:
        k = min(k, len(self.ids))
        if k <= 0:
            return []
        scores = self._vectors @ self._encoder.encode([query], is_query=True)[0]
        # argpartition finds the top k in linear time; only those k get sorted.
        top = np.argpartition(-scores, k - 1)[:k]
        top = top[np.argsort(-scores[top])]
        return [Hit(self.ids[i], float(scores[i])) for i in top]
