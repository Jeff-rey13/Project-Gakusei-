"""Write result tables and the machine they came from. Nothing in results/ is typed by hand."""

import csv
import platform
from collections.abc import Sequence
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from typing import Any

RESULTS_DIR = Path(__file__).resolve().parents[1] / "results"

Row = dict[str, Any]


def _columns(rows: Sequence[Row]) -> list[str]:
    # Rows may carry extra fields (the gated row has a threshold); keep first-seen order.
    return list(dict.fromkeys(k for row in rows for k in row))


def write_csv(name: str, rows: Sequence[Row]) -> Path:
    path = RESULTS_DIR / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=_columns(rows))
        writer.writeheader()
        writer.writerows(rows)
    return path


def print_table(rows: Sequence[Row]) -> None:
    widths = {k: max(len(k), *(len(str(r.get(k, ""))) for r in rows)) for k in _columns(rows)}
    print("  ".join(k.ljust(w) for k, w in widths.items()))
    for row in rows:
        print("  ".join(str(row.get(k, "")).ljust(w) for k, w in widths.items()))


def _gpu() -> str:
    import torch

    return torch.cuda.get_device_name(0) if torch.cuda.is_available() else "none (CPU inference)"


def write_environment(llm: str) -> Path:
    packages = ["torch", "sentence-transformers", "transformers", "bm25s", "numpy"]
    lines = [
        "# Benchmark environment",
        "",
        "Written by `make bench`. Rerun on similar hardware and the numbers should match",
        "within the tolerance stated in the main README.",
        "",
        f"- Run finished: {datetime.now(UTC):%Y-%m-%d %H:%M} UTC",
        f"- OS: {platform.platform()}",
        f"- CPU: {platform.processor() or platform.machine()}",
        f"- GPU used for retrieval: {_gpu()}",
        f"- Python: {platform.python_version()}",
        *(f"- {p}: {version(p)}" for p in packages),
        f"- Answer model: {llm}",
        "",
    ]
    path = RESULTS_DIR / "README.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path
