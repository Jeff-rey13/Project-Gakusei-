import pytest

from bench.answer_metrics import exact_match, normalize, token_f1


def test_normalize_matches_the_squad_script() -> None:
    assert normalize("The  Denver Broncos!") == "denver broncos"


def test_exact_match_takes_the_best_gold() -> None:
    assert exact_match("the Broncos", ["Denver Broncos", "Broncos"]) == 1.0
    assert exact_match("Broncos win", ["Broncos"]) == 0.0


def test_token_f1_by_hand() -> None:
    # pred {denver, broncos, team} vs gold {denver, broncos}: P = 2/3, R = 1, F1 = 0.8
    assert token_f1("Denver Broncos team", ["Denver Broncos"]) == pytest.approx(0.8)
    assert token_f1("Panthers", ["Denver Broncos"]) == 0.0
    assert token_f1("", ["x"]) == 0.0
