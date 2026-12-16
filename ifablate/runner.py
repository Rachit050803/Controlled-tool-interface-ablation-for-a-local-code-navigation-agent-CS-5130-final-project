"""Run the condition x task x seed grid. Resumable and order-randomized."""
from __future__ import annotations

import json
import platform
import random
import subprocess
import sys
import time
import traceback
from pathlib import Path
from typing import Callable, Optional

from .agent import run_episode
from .config import InterfaceConfig, RunConfig
from .grading import grade
from .interface import Renderer
from .logging_utils import EventLogger
from .tasks import Task, expand_cmd, file_sha256, sandbox
from .tools import Workspace

RESULTS_FILE = "results.jsonl"
META_FILE = "run_meta.json"


def episode_key(task_id: str, condition: str, seed: int) -> str:
    return f"{task_id}|{condition}|{seed}"


def plan_grid(tasks: list[Task], condition_ids: list[str], seeds: list[int], order_seed: int = 0) -> list[tuple]:
    """Shuffled so every condition is spread across the whole run. On a laptop,
    thermal throttling or other load late in a run must not line up with one condition."""
    items = [(t, c, s) for t in tasks for s in seeds for c in condition_ids]
    random.Random(order_seed).shuffle(items)
    return items


def load_records(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _git_commit() -> Optional[str]:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                              cwd=Path(__file__).parent, timeout=5).stdout.strip() or None
    except Exception:
        return None


def _check_meta(out_dir: Path, meta: dict) -> None:
    """Refuse to resume a run directory with different fixed settings."""
    path = out_dir / META_FILE
    if not path.exists():
        path.write_text(json.dumps(meta, indent=2))
        return
    old = json.loads(path.read_text())
    for key in ("backend", "run_config", "tasks_sha256"):
        if old.get(key) != meta.get(key):
            raise ValueError(f"{path}: '{key}' differs from this run; use a new --out directory")
    for cid, cfg in meta["conditions"].items():
        if cid in old["conditions"] and old["conditions"][cid] != cfg:
            raise ValueError(f"{path}: condition {cid} was defined differently in this directory")
    old["conditions"].update(meta["conditions"])
    old["seeds"] = sorted(set(old.get("seeds", [])) | set(meta["seeds"]))
    path.write_text(json.dumps(old, indent=2))


def run_grid(tasks: list[Task], conditions: dict[str, InterfaceConfig], seeds: list[int], backend,
             run_cfg: RunConfig, base_dir: str | Path, out_dir: str | Path, tasks_file: str | Path,
             order_seed: int = 0, limit: Optional[int] = None,
             progress: Callable[[str], None] = print) -> list[dict]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    _check_meta(out_dir, {
        "backend": backend.describe(), "run_config": run_cfg.to_dict(),
        "conditions": {c: cfg.to_dict() for c, cfg in conditions.items()}, "seeds": list(seeds),
        "tasks_sha256": file_sha256(tasks_file), "python": sys.version.split()[0],
        "platform": platform.platform(), "git_commit": _git_commit(), "order_seed": order_seed})

    results_path = out_dir / RESULTS_FILE
    done = {episode_key(r["task_id"], r["condition"], r["seed"])
            for r in load_records(results_path) if not r.get("harness_error")}
    todo = [x for x in plan_grid(tasks, list(conditions), list(seeds), order_seed)
            if episode_key(x[0].id, x[1], x[2]) not in done]
    if limit is not None:
        todo = todo[:limit]
    progress(f"{len(done)} episodes already done, {len(todo)} to run")

    new_records = []
    with open(results_path, "a", encoding="utf-8") as rf:
        for i, (task, cid, seed) in enumerate(todo, 1):
            cfg = conditions[cid]
            rec = {"task_id": task.id, "condition": cid, "seed": seed, "task_type": task.type,
                   "split": task.split, "tags": list(task.tags)}
            t0 = time.monotonic()
            try:
                with sandbox(task, base_dir) as root, \
                        EventLogger(out_dir / "events" / cid / f"{task.id}__s{seed}.jsonl") as ev:
                    ev.log("episode_start", task_id=task.id, condition=cfg.to_dict(), seed=seed,
                           run_config=run_cfg.to_dict())
                    ws = Workspace(root, Renderer(cfg), expand_cmd(task.visible_test_cmd), run_cfg.test_timeout_s)
                    res = run_episode(task, ws, backend, run_cfg, seed, ev)
                    g = grade(task, res.answer, root, base_dir)
                    ev.log("episode_end", success=g.success, grade_detail=g.detail, broke_code=g.broke_code, **res.to_dict())
                rec.update(res.to_dict())
                rec.update(success=g.success, grade_detail=g.detail, broke_code=g.broke_code, harness_error=False)
            except Exception:
                rec.update(success=False, harness_error=True, error=traceback.format_exc(limit=6))
            rec["wall_seconds"] = round(time.monotonic() - t0, 2)
            rf.write(json.dumps(rec) + "\n")
            rf.flush()
            new_records.append(rec)
            status = "HARNESS ERROR" if rec["harness_error"] else ("pass" if rec["success"] else "fail")
            progress(f"[{i}/{len(todo)}] {cid} {task.id} s{seed}: {status} "
                     f"({rec.get('stop_reason', '-')}, {rec.get('steps', '-')} steps, {rec['wall_seconds']:.0f}s)")
    return new_records
