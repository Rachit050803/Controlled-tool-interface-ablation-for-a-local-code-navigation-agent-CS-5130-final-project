"""Automatic pass/fail checkers for locate, trace, and fix tasks."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .tasks import Task, expand_cmd

_LOC = re.compile(r"([A-Za-z0-9_\-./]+\.py)\s*[:#]\s*L?(\d+)")


@dataclass
class GradeResult:
    success: bool
    detail: str
    broke_code: bool = False  # fix tasks: hidden tests errored (e.g. SyntaxError/ImportError), not just failed


def _norm_path(p: str) -> str:
    p = p.strip().replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    return p.lstrip("/")


def parse_location(answer: str) -> Optional[tuple[str, int]]:
    m = _LOC.search(answer or "")
    return (_norm_path(m.group(1)), int(m.group(2))) if m else None


def _accept_range(entry: str) -> tuple[str, int, int]:
    path, _, lines = entry.rpartition(":")
    lo, _, hi = lines.partition("-")
    return _norm_path(path), int(lo), int(hi or lo)


def normalize_value(s: str) -> str:
    s = (s or "").strip()
    prev = None
    while prev != s:
        prev = s
        s = s.strip().strip("`'\"").strip()
        if s.endswith("."):
            s = s[:-1]
    return re.sub(r"\s+", " ", s).lower()


def grade(task: Task, answer: Optional[str], repo_root: str | Path, base_dir: str | Path,
          timeout_s: int = 120) -> GradeResult:
    if task.type == "locate":
        if answer is None:
            return GradeResult(False, "no answer submitted")
        loc = parse_location(answer)
        if loc is None:
            return GradeResult(False, f"answer is not path:line: {answer[:80]!r}")
        for entry in task.accept:
            path, lo, hi = _accept_range(entry)
            if loc[0] == path and lo <= loc[1] <= hi:
                return GradeResult(True, f"{loc[0]}:{loc[1]}")
        return GradeResult(False, f"wrong location {loc[0]}:{loc[1]}")

    if task.type == "trace":
        if answer is None:
            return GradeResult(False, "no answer submitted")
        got = normalize_value(answer)
        ok = got in {normalize_value(a) for a in task.accept}
        return GradeResult(ok, f"answer {got!r}")

    # fix: graded on the final repo state, whether or not the agent submitted
    root = Path(repo_root)
    if task.hidden_tests:
        shutil.copytree(Path(base_dir) / task.hidden_tests, root, dirs_exist_ok=True)
    try:
        proc = subprocess.run(expand_cmd(task.hidden_test_cmd), cwd=root, capture_output=True, text=True,
                              timeout=timeout_s, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    except subprocess.TimeoutExpired:
        return GradeResult(False, "hidden tests timed out")
    output = proc.stdout + proc.stderr
    tail = " | ".join(output.strip().splitlines()[-2:])
    return GradeResult(proc.returncode == 0, f"hidden tests exit {proc.returncode}: {tail[:200]}",
                       broke_code=proc.returncode != 0 and _tests_errored(output))


def _tests_errored(output: str) -> bool:
    """True if the test run hit errors (code that no longer imports or runs), not only assertion failures."""
    if re.search(r"FAILED \((?:failures=\d+, )?errors=\d+", output):  # unittest
        return True
    if re.search(r"\b\d+ errors?\b", output) and "short test summary" in output:  # pytest
        return True
    return bool(re.search(r"^(?:E\s+)?(SyntaxError|IndentationError|ImportError|ModuleNotFoundError)\b", output, re.M))
