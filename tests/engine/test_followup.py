import json

from engine.followup import Turn, standalone
from engine.prompts import load_prompt

PROMPT = load_prompt("rewrite", 1)
EARLIER = [Turn("Summarise the book", "January is a month of financial regret [1].")]


class Reply:
    def __init__(self, text: str) -> None:
        self.text = text
        self.users: list[str] = []

    def generate(self, system: str, user: str) -> str:
        self.users.append(user)
        return self.text


def test_no_history_means_no_model_call() -> None:
    llm = Reply("{}")
    assert standalone("what about dieting?", [], llm, PROMPT) == "what about dieting?"
    assert llm.users == []


def test_follow_up_is_rewritten_from_the_conversation() -> None:
    llm = Reply(json.dumps({"question": "What financial regret does she feel in January?"}))
    got = standalone("what kind of financial regret?", EARLIER, llm, PROMPT)
    assert got == "What financial regret does she feel in January?"
    # Citation markers are noise to the rewriter.
    assert "financial regret." in llm.users[0] and "[1]" not in llm.users[0]


def test_unusable_rewrites_fall_back_to_the_question() -> None:
    for bad in ("not json", json.dumps({"question": ""}), json.dumps({"question": "x" * 301})):
        assert standalone("explain that", EARLIER, Reply(bad), PROMPT) == "explain that"
