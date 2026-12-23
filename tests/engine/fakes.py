"""Model stand-ins so retrieval tests never download weights."""

import numpy as np
from numpy.typing import NDArray

VOCAB = ("owl", "tea", "cat", "night", "hunt")


class BagOfWords:
    """Counts of a few marker words, normalised: a toy embedding."""

    def __init__(self) -> None:
        self.queries: list[str] = []

    def encode(self, texts: list[str], *, is_query: bool) -> NDArray[np.float32]:
        if is_query:
            self.queries.extend(texts)
        rows = np.array([[t.lower().count(w) for w in VOCAB] for t in texts], dtype=np.float32)
        norms = np.linalg.norm(rows, axis=1, keepdims=True)
        return (rows / np.where(norms == 0, 1, norms)).astype(np.float32)


class LengthScorer:
    """Prefers shorter passages, so its order visibly differs from the base ranking."""

    def score(self, query: str, passages: list[str]) -> list[float]:
        return [-float(len(p)) for p in passages]
