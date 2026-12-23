"""An API wired to fake models: no downloads, no Ollama, parsing in-process."""

import json
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field

import httpx2
import pytest
from fastapi.testclient import TestClient

from api.main import Services, create_app
from engine.answer import NOT_FOUND_SCORE
from engine.llm import LLM
from engine.loaders import load
from tests.engine.fakes import BagOfWords


class KeywordScorer:
    """Scores a passage by how many query words it contains, offset so a passage sharing
    no words with the question falls just under the not-found threshold."""

    def score(self, query: str, passages: list[str]) -> list[float]:
        words = set(query.lower().split())
        return [len(words & set(p.lower().split())) + NOT_FOUND_SCORE - 0.5 for p in passages]


@dataclass
class ScriptedLLM:
    """Replies with whatever `reply` builds from the prompt it was sent."""

    reply: Callable[[str], str] = lambda user: json.dumps({"answer": None})
    calls: list[str] = field(default_factory=list)

    def llm(self) -> LLM:
        def handler(request: httpx2.Request) -> httpx2.Response:
            user = json.loads(request.content)["messages"][1]["content"]
            self.calls.append(user)
            return httpx2.Response(200, json={"message": {"content": self.reply(user)}})

        return LLM("ollama", "fake", "http://fake", transport=httpx2.MockTransport(handler))


@pytest.fixture
def model() -> ScriptedLLM:
    return ScriptedLLM()


@pytest.fixture
def services(model: ScriptedLLM) -> Services:
    encoder, scorer = BagOfWords(), KeywordScorer()
    return Services(encoder=lambda: encoder, scorer=lambda: scorer, llm=model.llm, parse=load)


@pytest.fixture
def client(services: Services) -> Iterator[TestClient]:
    # https so the Secure cookie is sent back, like a real browser would.
    with TestClient(create_app(services), base_url="https://testserver") as c:
        yield c


def upload(client: TestClient, name: str, data: bytes) -> httpx2.Response:
    return client.post("/api/files", files={"file": (name, data, "application/octet-stream")})
