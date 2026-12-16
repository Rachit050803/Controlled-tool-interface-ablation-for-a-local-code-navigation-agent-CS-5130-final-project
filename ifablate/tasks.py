"""Task suite loading, validation, and per-episode sandboxes."""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Optional

VALID_TYPES = ("locate", "trace", "fix")
VALID_SPLITS = ("dev", "test")


@dataclass(frozen=True)
class Task:
    id: str
    split: str
    type: str
    repo: str                                  # repo directory, relative to the tasks file
    prompt: str
    accept: tuple = ()                         # locate: "path:line" or "path:lo-hi"; trace: values
    visible_test_cmd: Optional[tuple] = None   # what run_tests runs (fix tasks)
    hidden_test_cmd: Optional[tuple] = None    # grading command (fix tasks)
    hidden_tests: Optional[str] = None         # dir copied into the sandbox before grading
    tags: tuple = ()                           # e.g. "beyond_100_lines", "needs_line_numbers"


def _tuple(v) -> Optional[tuple]:
    return None if v is None else tuple(str(x) for x in v)


def expand_cmd(cmd: Optional[tuple]) -> Optional[list[str]]:
    return None if cmd is None else [sys.executable if x == "{python}" else x for x in cmd]


def task_from_dict(d: dict, where: str = "") -> Task:
    missing = [k for k in ("id", "split", "type", "repo", "prompt") if not d.get(k)]
    if missing:
        raise ValueError(f"{where}: missing fields {missing}")
    unknown = set(d) - set(Task.__dataclass_fields__)
    if unknown:
        raise ValueError(f"{where}: unknown fields {sorted(unknown)}")
    t = Task(id=str(d["id"]), split=d["split"], type=d["type"], repo=d["repo"], prompt=d["prompt"],
             accept=tuple(str(a) for a in d.get("accept", ())), visible_test_cmd=_tuple(d.get("visible_test_cmd")),
             hidden_test_cmd=_tuple(d.get("hidden_test_cmd")), hidden_tests=d.get("hidden_tests"),
             tags=tuple(d.get("tags", ())))
    if t.split not in VALID_SPLITS:
        raise ValueError(f"{where}: split must be one of {VALID_SPLITS}")
    if t.type not in VALID_TYPES:
        raise ValueError(f"{where}: type must be one of {VALID_TYPES}")
    if t.type in ("locate", "trace") and not t.accept:
        raise ValueError(f"{where}: {t.type} tasks need a non-empty 'accept' list")
    if t.type == "fix" and not t.hidden_test_cmd:
        raise ValueError(f"{where}: fix tasks need 'hidden_test_cmd'")
    return t


def load_tasks(path: str | Path, split: Optional[str] = None) -> list[Task]:
    path = Path(path)
    tasks, seen = [], set()
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            d = json.loads(line)
        except json.JSONDecodeError as e:
            raise ValueError(f"{path}:{lineno}: invalid JSON ({e})") from e
        t = task_from_dict(d, f"{path}:{lineno}")
        if t.id in seen:
            raise ValueError(f"{path}:{lineno}: duplicate task id {t.id}")
        seen.add(t.id)
        tasks.append(t)
    return [t for t in tasks if split is None or t.split == split]


def validate_paths(tasks: list[Task], base_dir: str | Path) -> list[str]:
    """Return a list of problems (empty if fine)."""
    base = Path(base_dir).resolve()
    problems = []
    for t in tasks:
        repo = (base / t.repo).resolve()
        if not repo.is_dir():
            problems.append(f"{t.id}: repo not found: {t.repo}")
        if t.hidden_tests:
            hid = (base / t.hidden_tests).resolve()
            if not hid.is_dir():
                problems.append(f"{t.id}: hidden_tests not found: {t.hidden_tests}")
            elif hid == repo or repo in hid.parents:
                problems.append(f"{t.id}: hidden tests are inside the repo, so the agent could read them")
    return problems


def file_sha256(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@contextmanager
def sandbox(task: Task, base_dir: str | Path) -> Iterator[Path]:
    """Fresh copy of the task's repo; edits never leak between episodes."""
    src = Path(base_dir) / task.repo
    tmp = Path(tempfile.mkdtemp(prefix=f"ifab_{task.id}_"))
    dst = tmp / "repo"
    try:
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", ".git", "*.pyc"))
        yield dst
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
