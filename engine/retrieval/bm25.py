"""Keyword retrieval with BM25 (bm25s precomputes scores into a sparse matrix)."""

from collections.abc import Sequence

import bm25s
import Stemmer

from engine.retrieval import Hit

_stemmer = Stemmer.Stemmer("english")


def _tokenize(texts: list[str]) -> list[list[str]]:
    # Strings, not ids: bm25s maps them through the index's own vocabulary.
    tokens: list[list[str]] = bm25s.tokenize(
        texts, stopwords="en", stemmer=_stemmer, return_ids=False, show_progress=False
    )
    return tokens


class BM25Index:
    def __init__(self, ids: Sequence[str], texts: Sequence[str]) -> None:
        self.ids = list(ids)
        self._bm25 = bm25s.BM25()
        if self.ids:  # bm25s can't index an empty corpus
            self._bm25.index(
                bm25s.tokenize(list(texts), stopwords="en", stemmer=_stemmer, show_progress=False),
                show_progress=False,
            )

    def search(self, query: str, k: int) -> list[Hit]:
        k = min(k, len(self.ids))
        if k <= 0:
            return []
        docs, scores = self._bm25.retrieve(_tokenize([query]), k=k, show_progress=False)
        # bm25s pads with zero-score documents; those share no words with the query.
        return [
            Hit(self.ids[d], float(s)) for d, s in zip(docs[0], scores[0], strict=True) if s > 0
        ]
