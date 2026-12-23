"""Per-visitor state. Everything a visitor uploads lives inside their Session object,
so a search can only ever see that session's chunks."""

import re
import secrets
import threading
import time
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from numpy.typing import NDArray

from engine.chunking import Chunk
from engine.loaders import FileKind, Page

SESSION_TTL_SECONDS = 24 * 60 * 60
MAX_FILES = 5
MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_PAGES = 300
_SESSION_ID = re.compile(r"[0-9a-f]{32}")


@dataclass
class StoredFile:
    id: str  # random UUID; the uploaded name is display text only
    name: str
    kind: FileKind
    data: bytes
    pages: list[Page]
    chunks: list[Chunk]
    vectors: NDArray[np.float32]
    warnings: list[str]


@dataclass
class Session:
    id: str
    created_at: float
    files: dict[str, StoredFile] = field(default_factory=dict)
    # Citation numbers stay fixed for a chunk for the whole session.
    citation_numbers: dict[str, int] = field(default_factory=dict)
    answers: dict[tuple[Any, ...], Any] = field(default_factory=dict)

    @property
    def pages_used(self) -> int:
        return sum(len(f.pages) for f in self.files.values())

    def citation_number(self, chunk_id: str) -> int:
        return self.citation_numbers.setdefault(chunk_id, len(self.citation_numbers) + 1)

    def forget_files(self, file_ids: list[str]) -> None:
        for file_id in file_ids:
            self.files.pop(file_id, None)
        # Cached answers may quote deleted files, so they go too.
        self.answers.clear()


class SessionStore:
    def __init__(self, ttl: float = SESSION_TTL_SECONDS) -> None:
        self.ttl = ttl
        self._sessions: dict[str, Session] = {}
        self._lock = threading.Lock()

    def get(self, session_id: str | None) -> Session | None:
        if not session_id or not _SESSION_ID.fullmatch(session_id):
            return None
        self.purge()
        with self._lock:
            return self._sessions.get(session_id)

    def create(self) -> Session:
        session = Session(secrets.token_hex(16), time.time())  # 128 random bits
        with self._lock:
            self._sessions[session.id] = session
        return session

    def purge(self, now: float | None = None) -> int:
        """Drop sessions older than the TTL, files and vectors included."""
        cutoff = (time.time() if now is None else now) - self.ttl
        with self._lock:
            expired = [sid for sid, s in self._sessions.items() if s.created_at < cutoff]
            for sid in expired:
                del self._sessions[sid]
        return len(expired)
