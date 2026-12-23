"""Versioned prompts. Each change is a new vN.yaml so cached answers and results stay traceable."""

import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import yaml

PROMPTS_DIR = Path(__file__).parent
_VERSION = re.compile(r"^v(\d+)\.yaml$")


@dataclass(frozen=True, slots=True)
class Prompt:
    name: str
    version: int
    system: str
    user: str

    @property
    def id(self) -> str:
        return f"{self.name}/v{self.version}"


@cache
def load_prompt(name: str, version: int | None = None) -> Prompt:
    """The given version, or the highest one on disk."""
    folder = PROMPTS_DIR / name
    versions = {int(m[1]): p for p in folder.iterdir() if (m := _VERSION.match(p.name))}
    if not versions:
        raise FileNotFoundError(f"no prompt versions in {folder}")
    chosen = max(versions) if version is None else version
    data = yaml.safe_load(versions[chosen].read_text(encoding="utf-8"))
    return Prompt(name, chosen, data["system"], data["user"])
