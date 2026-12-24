"""Disk cache for model replies, so a crashed benchmark resumes instead of starting over."""

import hashlib
import json
import threading

from bench.data import DATA_DIR
from engine.llm import LLM

CACHE_DIR = DATA_DIR.parent / "cache"


class CachedLLM:
    def __init__(self, llm: LLM, *, fresh: bool = False) -> None:
        self.llm = llm
        self.name = llm.name
        self._fresh = fresh  # bypass reads (the consistency test needs real reruns)
        self._path = CACHE_DIR / f"{llm.name.replace(':', '_').replace('/', '_')}.jsonl"
        self._lock = threading.Lock()
        self._replies: dict[str, str] = {}
        if self._path.exists():
            for line in self._path.read_text(encoding="utf-8").splitlines():
                entry = json.loads(line)
                self._replies[entry["key"]] = entry["reply"]

    def key(self, system: str, user: str) -> str:
        return hashlib.sha256(f"{self.name}\0{system}\0{user}".encode()).hexdigest()

    def cached(self, system: str, user: str) -> str | None:
        return self._replies.get(self.key(system, user))

    def generate(self, system: str, user: str) -> str:
        key = self.key(system, user)
        if not self._fresh and key in self._replies:
            return self._replies[key]
        reply = self.llm.generate(system, user)
        if not self._fresh:
            with self._lock:
                self._replies[key] = reply
                self._path.parent.mkdir(parents=True, exist_ok=True)
                with self._path.open("a", encoding="utf-8") as f:
                    f.write(json.dumps({"key": key, "reply": reply}) + "\n")
        return reply
