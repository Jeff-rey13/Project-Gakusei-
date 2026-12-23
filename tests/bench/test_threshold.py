from bench.threshold import calibrate


def test_picks_the_highest_cutoff_that_keeps_nearly_all_answerable() -> None:
    answerable = [float(s) for s in range(200)]  # 0..199
    off_topic = [-5.0, 0.5, 3.0, 8.0]
    unanswerable = [-1.0, 0.5]
    cutoff, rows = calibrate(answerable, unanswerable, off_topic)
    # t = 1.0 keeps 199 of 200 (99.5%); anything higher keeps fewer.
    assert cutoff == 1.0
    chosen = next(r for r in rows if r["chosen"])
    assert chosen["answerable_kept"] == 0.995
    assert chosen["off_topic_refused"] == 0.5
    assert chosen["unanswerable_refused"] == 1.0
