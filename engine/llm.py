"""One `generate()` for every answer model: Groq for the public demo, Ollama locally.

Both run at temperature 0 and in JSON mode, so the same input gives the same
output and the reply can be parsed without guesswork.
"""

import os
from dataclasses import dataclass, field
from typing import Any, Literal

import httpx2

Provider = Literal["groq", "ollama"]

DEFAULTS: dict[Provider, tuple[str, str]] = {
    "groq": ("https://api.groq.com/openai/v1", "llama-3.1-8b-instant"),
    "ollama": ("http://localhost:11434", "qwen3:4b"),
}


class LLMError(RuntimeError):
    """The model couldn't be reached or returned something unusable."""


@dataclass(frozen=True)
class LLM:
    provider: Provider
    model: str
    base_url: str
    api_key: str | None = field(default=None, repr=False)
    timeout: float = 120.0
    transport: httpx2.BaseTransport | None = field(default=None, repr=False, compare=False)

    @property
    def name(self) -> str:
        return f"{self.provider}:{self.model}"

    @classmethod
    def from_env(cls, provider: str | None = None) -> "LLM":
        chosen = provider or os.environ.get("LLM_PROVIDER") or "ollama"
        if chosen == "groq":
            key = os.environ.get("GROQ_API_KEY")
            if not key:
                raise LLMError("GROQ_API_KEY is not set")
            url, model = DEFAULTS["groq"]
            return cls("groq", os.environ.get("GROQ_MODEL") or model, url, key)
        if chosen == "ollama":
            url, model = DEFAULTS["ollama"]
            host = os.environ.get("OLLAMA_HOST") or url
            return cls("ollama", os.environ.get("OLLAMA_MODEL") or model, host)
        raise LLMError(f"unknown LLM_PROVIDER {chosen!r}")

    def generate(self, system: str, user: str) -> str:
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        if self.provider == "groq":
            path, body = (
                "/chat/completions",
                {
                    "model": self.model,
                    "messages": messages,
                    "temperature": 0,
                    "seed": 42,
                    "response_format": {"type": "json_object"},
                },
            )
        else:
            path, body = (
                "/api/chat",
                {
                    "model": self.model,
                    "messages": messages,
                    "stream": False,
                    "format": "json",
                    # qwen3 "thinks" out loud by default; that's slow and breaks JSON mode.
                    "think": False,
                    "options": {"temperature": 0, "seed": 42},
                },
            )
        data = self._post(path, body)
        try:
            if self.provider == "groq":
                return str(data["choices"][0]["message"]["content"])
            return str(data["message"]["content"])
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError("unexpected response shape") from exc

    def _post(self, path: str, body: dict[str, Any]) -> Any:
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        try:
            with httpx2.Client(timeout=self.timeout, transport=self.transport) as client:
                response = client.post(self.base_url.rstrip("/") + path, json=body, headers=headers)
                response.raise_for_status()
                return response.json()
        except (httpx2.HTTPError, ValueError) as exc:
            # Never echo the response body: it can contain the prompt, i.e. user text.
            raise LLMError(f"{self.name} request failed: {type(exc).__name__}") from exc
