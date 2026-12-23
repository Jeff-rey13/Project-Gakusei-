"""`make data`: download the benchmark datasets and verify their checksums.

Nothing here is committed; the hashes are what make results reproducible.
"""

import hashlib
import sys
import urllib.request
from dataclasses import dataclass
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"


@dataclass(frozen=True)
class Source:
    url: str
    sha256: str

    @property
    def path(self) -> Path:
        return DATA_DIR / self.url.rsplit("/", 1)[-1]


SQUAD_V1 = Source(
    "https://rajpurkar.github.io/SQuAD-explorer/dataset/dev-v1.1.json",
    "95aa6a52d5d6a735563366753ca50492a658031da74f301ac5238b03966972c9",
)
SQUAD_V2 = Source(
    "https://rajpurkar.github.io/SQuAD-explorer/dataset/dev-v2.0.json",
    "80a5225e94905956a6446d296ca1093975c4d3b3260f1d6c8f68bc2ab77182d8",
)
SCIFACT = Source(
    "https://public.ukp.informatik.tu-darmstadt.de/thakur/BEIR/datasets/scifact.zip",
    "536e14446a0ba56ed1398ab1055f39fe852686ecad24a6306c80c490fa8e0165",
)
SOURCES = (SQUAD_V1, SQUAD_V2, SCIFACT)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fetch(source: Source) -> Path:
    if source.path.exists() and _sha256(source.path) == source.sha256:
        return source.path
    source.path.parent.mkdir(parents=True, exist_ok=True)
    tmp = source.path.with_suffix(".part")
    with urllib.request.urlopen(source.url, timeout=60) as response:  # noqa: S310 (fixed https URLs)
        tmp.write_bytes(response.read())
    if (digest := _sha256(tmp)) != source.sha256:
        tmp.unlink()
        raise RuntimeError(f"{source.url} changed upstream (sha256 {digest})")
    tmp.replace(source.path)
    return source.path


def require(source: Source) -> Path:
    """Path to a dataset that `make data` must already have fetched."""
    if not source.path.exists():
        raise SystemExit(f"Missing {source.path.name}. Run `make data` first.")
    return source.path


def main() -> int:
    for source in SOURCES:
        print(f"{fetch(source).name} ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
