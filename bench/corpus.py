"""Chunk a benchmark corpus the way the app chunks uploads, and map hits back to documents."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from engine.chunking import CHUNK_WORDS, OVERLAP_WORDS, windows
from engine.retrieval import Hit


@dataclass(frozen=True, slots=True)
class ChunkedCorpus:
    ids: list[str]
    texts: list[str]
    doc_of: dict[str, str]

    def docs(self, hits: Iterable[Hit]) -> list[str]:
        """Document ids in rank order, each kept at its best-ranked chunk."""
        return list(dict.fromkeys(self.doc_of[h.id] for h in hits))


def chunk_corpus(
    corpus: Mapping[str, str], size: int | None = CHUNK_WORDS, overlap: int = OVERLAP_WORDS
) -> ChunkedCorpus:
    """``size=None`` keeps each document whole (the paragraph ablation)."""
    ids, texts, doc_of = [], [], {}
    for doc_id, text in corpus.items():
        parts = [text] if size is None else list(windows(text, size, overlap)) or [text]
        for i, part in enumerate(parts):
            chunk_id = f"{doc_id}::{i}"
            ids.append(chunk_id)
            texts.append(part)
            doc_of[chunk_id] = doc_id
    return ChunkedCorpus(ids, texts, doc_of)
