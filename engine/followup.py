"""Follow-up questions. "What kind of regret?" can't be searched on its own: the
words that matter are in the previous answer. A model rewrites the question into
one that stands alone, and the caller searches with both.
"""

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass

from engine.answer import Generator
from engine.prompts import Prompt

MAX_TURNS = 3
MAX_QUERY_CHARS = 300
_MARKER = re.compile(r"\s*\[\d+(?:\s*,\s*\d+)*\]")


@dataclass(frozen=True, slots=True)
class Turn:
    question: str
    answer: str


def _history(turns: Sequence[Turn]) -> str:
    recent = turns[-MAX_TURNS:]
    return "\n".join(f"User: {t.question}\nAssistant: {_MARKER.sub('', t.answer)}" for t in recent)


def standalone(question: str, turns: Sequence[Turn], llm: Generator, prompt: Prompt) -> str:
    """The question rewritten to stand alone; the original if there's nothing to go on."""
    if not turns:
        return question
    reply = llm.generate(
        prompt.system, prompt.user.format(history=_history(turns), question=question)
    )
    try:
        rewritten = json.loads(reply).get("question")
    except (json.JSONDecodeError, AttributeError):
        return question
    # A rewrite that runs long has started answering; the original is safer.
    if not isinstance(rewritten, str) or not 0 < len(rewritten.strip()) <= MAX_QUERY_CHARS:
        return question
    return rewritten.strip()
