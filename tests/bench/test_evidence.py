from bench.evidence import interval, row


def test_interval_of_a_constant_is_that_constant() -> None:
    assert interval([0.25] * 40) == (0.25, 0.25)


def test_interval_brackets_the_mean() -> None:
    values = [0.0, 1.0] * 50
    low, high = interval(values)
    assert low < 0.5 < high


def test_clear_gap_excludes_zero() -> None:
    r = row("retrieval", "a - b", "recall@1", [1.0] * 30 + [0.0] * 70)
    assert r["value"] == 0.3 and r["ci_low"] > 0 and r["n"] == 100
