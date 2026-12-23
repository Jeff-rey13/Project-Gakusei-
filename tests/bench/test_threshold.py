from bench.threshold import calibrate


def test_picks_the_highest_cutoff_that_keeps_90_percent_of_answerable() -> None:
    answerable = [float(s) for s in range(10)]  # 0..9
    unanswerable = [-1.0, 0.5, 3.0, 8.0]
    cutoff, rows = calibrate(answerable, unanswerable)
    # t = 1.0 keeps 9 of 10 answerable; anything higher keeps fewer.
    assert cutoff == 1.0
    chosen = next(r for r in rows if r["chosen"])
    assert chosen["answerable_kept"] == 0.9
    assert chosen["unanswerable_refused"] == 0.5
