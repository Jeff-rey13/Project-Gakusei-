"""Retrieval methods share one tiny interface so the API and benchmark can swap them."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class Hit:
    id: str
    score: float


class Retriever(Protocol):
    def search(self, query: str, k: int) -> list[Hit]: ...


class Index(Protocol):
    """A retriever built over a fixed list of (id, text) documents."""

    @property
    def ids(self) -> Sequence[str]: ...

    def search(self, query: str, k: int) -> list[Hit]: ...
