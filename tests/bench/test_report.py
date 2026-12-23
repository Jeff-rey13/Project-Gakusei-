from bench.report import answers_section, pct, table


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
