import json
from pathlib import Path

import pytest

from bench.datasets import Dataset, Query, squad_v1, squad_v2_unanswerable

SQUAD = {
    "data": [
        {
            "title": "Owls",
            "paragraphs": [
                {
                    "context": "Owls hunt at night.",
                    "qas": [
                        {
                            "id": "q1",
                            "question": "When do owls hunt?",
                            "answers": [
                                {"text": "at night"},
                                {"text": "at night"},
                                {"text": "night"},
                            ],
                        },
                        {
                            "id": "q2",
                            "question": "Do owls swim?",
                            "answers": [],
                            "is_impossible": True,
                        },
                    ],
                },
                {"context": "Owls have large eyes.", "qas": []},
            ],
        }
    ]
}


@pytest.fixture
def squad_file(tmp_path: Path) -> Path:
    path = tmp_path / "squad.json"
    path.write_text(json.dumps(SQUAD))
    return path


def test_squad_v1_keeps_every_paragraph_and_answerable_questions(squad_file: Path) -> None:
    data = squad_v1(squad_file)
    assert data.corpus == {"Owls#0": "Owls hunt at night.", "Owls#1": "Owls have large eyes."}
    (query,) = data.queries
    assert query.relevant == frozenset({"Owls#0"})
    assert query.answers == ("at night", "night")


def test_squad_v2_keeps_only_unanswerable_questions(squad_file: Path) -> None:
    (query,) = squad_v2_unanswerable(squad_file).queries
    assert query.id == "q2"
    assert query.relevant == frozenset()


def test_samples_are_fixed_by_seed() -> None:
    data = Dataset("fake", {}, [Query(str(i), f"q{i}", frozenset()) for i in range(50)])
    assert data.sample(10).queries == data.sample(10).queries
    assert data.sample(10).queries != data.sample(10, seed=7).queries
    assert len(data.sample(500).queries) == 50
