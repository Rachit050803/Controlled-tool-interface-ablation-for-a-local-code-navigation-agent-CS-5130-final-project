"""Interface conditions (the independent variable) and fixed run settings."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, fields, replace
from pathlib import Path
from typing import Iterable, Optional

FACTOR_FIELDS = ("window", "line_numbers", "structured_errors", "search_page_size")


@dataclass(frozen=True)
class InterfaceConfig:
    """One tool-interface condition.

    Only these fields change between conditions. Tool names, arguments,
    descriptions and the system prompt are the same in every condition.
    """

    name: str
    window: Optional[int] = None            # file viewer lines per call; None = whole file
    line_numbers: bool = False              # prefix file lines with their line number
    structured_errors: bool = False         # one-line cause + hint instead of raw traceback
    search_page_size: Optional[int] = None  # search matches per page; None = all at once

    def __post_init__(self) -> None:
        if self.window is not None and self.window < 1:
            raise ValueError("window must be >= 1 or None")
        if self.search_page_size is not None and self.search_page_size < 1:
            raise ValueError("search_page_size must be >= 1 or None")

    def to_dict(self) -> dict:
        return asdict(self)

    def factors(self) -> dict:
        return {f: getattr(self, f) for f in FACTOR_FIELDS}


BASELINE = InterfaceConfig(name="C0")

# Single-factor conditions from proposal v4. C6 (combined) is deliberately not
# defined here: it is chosen from dev-split results only (see
# evaluation.select_c6) and loaded from a JSON file, so test data cannot leak
# into its definition.
CONDITIONS: dict[str, InterfaceConfig] = {
    "C0": BASELINE,
    "C1": replace(BASELINE, name="C1", window=100),
    "C2": replace(BASELINE, name="C2", window=30),
    "C3": replace(BASELINE, name="C3", line_numbers=True),
    "C4": replace(BASELINE, name="C4", structured_errors=True),
    "C5": replace(BASELINE, name="C5", search_page_size=20),
}


def load_c6(path: str | Path) -> InterfaceConfig:
    spec = json.loads(Path(path).read_text())
    unknown = set(spec) - set(FACTOR_FIELDS) - {"name", "source"}
    if unknown:
        raise ValueError(f"unknown keys in C6 spec: {sorted(unknown)}")
    return replace(BASELINE, name="C6", **{k: spec[k] for k in FACTOR_FIELDS if k in spec})


def get_conditions(ids: Iterable[str], c6_path: str | Path | None = None) -> dict[str, InterfaceConfig]:
    out: dict[str, InterfaceConfig] = {}
    for cid in ids:
        cid = cid.strip()
        if cid == "C6":
            if c6_path is None:
                raise ValueError("C6 needs --c6 <file>; run `select-c6` on dev results first")
            out[cid] = load_c6(c6_path)
        elif cid in CONDITIONS:
            out[cid] = CONDITIONS[cid]
        else:
            raise ValueError(f"unknown condition {cid!r}; known: {sorted(CONDITIONS)} + C6")
    return out


@dataclass(frozen=True)
class RunConfig:
    """Settings held fixed across every condition."""

    max_steps: int = 25
    max_prompt_tokens: int = 32768
    max_new_tokens: int = 1024
    temperature: float = 0.7
    top_p: float = 0.8
    max_consecutive_malformed: int = 3
    test_timeout_s: int = 60
    episode_timeout_s: int = 900  # per-run timeout (15 minutes), checked before each model turn

    def to_dict(self) -> dict:
        return {f.name: getattr(self, f.name) for f in fields(self)}
