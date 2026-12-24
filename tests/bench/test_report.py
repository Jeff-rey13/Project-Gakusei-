from bench.report import answers_section, evidence_section, pct, table


def test_pct_and_table() -> None:
    assert pct("0.8875") == "88.8%"
    assert table(["a", "b"], [["1", "2"]]) == "| a | b |\n|---|---|\n| 1 | 2 |"


def test_best_method_is_bold() -> None:
    row = {
        "setting": "method",
        "chunking": "200w",
        "k": "5",
        "questions": "2",
        "answered": "1.0",
        "quotes_verified": "1.0",
    }
    rows = [
        {**row, "method": "bm25", "exact_match": "0.5", "f1": "0.6"},
        {**row, "method": "rerank", "exact_match": "0.7", "f1": "0.8"},
    ]
    text = answers_section(rows)
    assert "| Hybrid + re-ranker | **70.0%** | **80.0%** |" in text
    assert "| BM25 | 50.0% | 60.0% |" in text


def test_a_gap_is_real_only_when_its_interval_excludes_zero() -> None:
    row = {"check": "retrieval squad_v1", "metric": "recall@1", "n": "500"}
    rows = [
        {
            **row,
            "comparison": "rerank - bm25",
            "value": "0.11",
            "ci_low": "0.08",
            "ci_high": "0.15",
        },
        {
            **row,
            "comparison": "hybrid - bm25",
            "value": "0.01",
            "ci_low": "-0.02",
            "ci_high": "0.04",
        },
    ]
    text = evidence_section(rows)
    assert (
        "| Hybrid + re-ranker vs BM25 | recall@1 | +11.0 pt | +8.0 pt to +15.0 pt | yes |" in text
    )
    assert "| Hybrid (RRF) vs BM25 | recall@1 | +1.0 pt | -2.0 pt to +4.0 pt | no |" in text
