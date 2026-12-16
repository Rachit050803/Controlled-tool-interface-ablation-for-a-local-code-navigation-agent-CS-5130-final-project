"""Compare conditions: paired bootstrap over tasks, failure taxonomy, report files."""
from __future__ import annotations

import csv
import json
import random
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable, Optional

from .config import CONDITIONS
from .runner import RESULTS_FILE, load_records

DEFAULT_CONTRASTS = [("C1", "C0"), ("C2", "C0"), ("C3", "C0"), ("C4", "C0"), ("C5", "C0"), ("C6", "C0")]


def clean_records(records: list[dict]) -> tuple[list[dict], int]:
    ok = [r for r in records if not r.get("harness_error")]
    return ok, len(records) - len(ok)


def task_means(records: list[dict], condition: str, metric: str = "success") -> dict[str, float]:
    """Per-task mean over seeds. The task, not the episode, is the unit of analysis."""
    by_task: dict[str, list[float]] = defaultdict(list)
    for r in records:
        if r["condition"] == condition and r.get(metric) is not None:
            by_task[r["task_id"]].append(float(r[metric]))
    return {t: sum(v) / len(v) for t, v in by_task.items()}


def bootstrap_mean_ci(values: list[float], n_boot: int = 10000, seed: int = 0, alpha: float = 0.05):
    if not values:
        return (float("nan"),) * 3
    rng = random.Random(seed)
    n = len(values)
    boots = sorted(sum(rng.choice(values) for _ in range(n)) / n for _ in range(n_boot))
    return sum(values) / n, boots[int(alpha / 2 * n_boot)], boots[int((1 - alpha / 2) * n_boot) - 1]


def sign_flip_p(diffs: list[float], n_perm: int = 10000, seed: int = 0) -> float:
    """Two-sided paired permutation test (randomly flip the sign of each task's difference)."""
    if not diffs:
        return float("nan")
    rng = random.Random(seed)
    obs = abs(sum(diffs) / len(diffs))
    hits = sum(abs(sum(d if rng.random() < 0.5 else -d for d in diffs) / len(diffs)) >= obs - 1e-12
               for _ in range(n_perm))
    return (hits + 1) / (n_perm + 1)


def paired_comparison(records: list[dict], a: str, b: str, n_boot: int = 10000, seed: int = 0) -> dict:
    ma, mb = task_means(records, a), task_means(records, b)
    common = sorted(set(ma) & set(mb))
    diffs = [ma[t] - mb[t] for t in common]
    mean, lo, hi = bootstrap_mean_ci(diffs, n_boot, seed)
    return {"contrast": f"{a} vs {b}", "a": a, "b": b, "n_tasks": len(common),
            "missing_tasks": len(set(ma) ^ set(mb)), "diff": mean, "ci_lo": lo, "ci_hi": hi,
            "p_perm": sign_flip_p(diffs, n_boot, seed), "tasks_a_better": sum(d > 0 for d in diffs),
            "tasks_b_better": sum(d < 0 for d in diffs), "ties": sum(d == 0 for d in diffs)}


def holm(pvals: dict[str, float]) -> dict[str, float]:
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    m, out, running = len(items), {}, 0.0
    for i, (k, p) in enumerate(items):
        running = max(running, min(1.0, (m - i) * p))
        out[k] = running
    return out


def _median(xs: list[float]) -> float:
    return statistics.median(xs) if xs else float("nan")


def condition_summary(records: list[dict], condition_ids: Iterable[str], n_boot: int = 10000) -> list[dict]:
    rows = []
    for cid in condition_ids:
        rs = [r for r in records if r["condition"] == cid]
        if not rs:
            continue
        mean, lo, hi = bootstrap_mean_ci(list(task_means(records, cid).values()), n_boot)
        rows.append({
            "condition": cid, "n_tasks": len({r["task_id"] for r in rs}), "n_episodes": len(rs),
            "success": mean, "ci_lo": lo, "ci_hi": hi,
            "mean_steps": statistics.fmean(r["steps"] for r in rs),
            "median_prompt_tokens": _median([r["prompt_tokens"] for r in rs]),
            "median_completion_tokens": _median([r["completion_tokens"] for r in rs]),
            "median_wall_s": _median([r["wall_seconds"] for r in rs]),
            "tool_errors_per_ep": statistics.fmean(r["tool_errors"] for r in rs),
            "invalid_calls_per_ep": statistics.fmean(r["malformed_calls"] for r in rs),
            "repeated_calls_per_ep": statistics.fmean(r.get("repeated_calls", 0) for r in rs),
            "context_overflow_rate": statistics.fmean(r["stop_reason"] == "context_overflow" for r in rs),
        })
    return rows


LOOP_THRESHOLD = 3  # repeated identical calls in a failed, unsubmitted episode


def failure_category(r: dict) -> Optional[str]:
    """Automatic label following the proposal's taxonomy. Check a sample by hand in the event logs.

    invalid_tool_call_format, loop_repeated_action, context_overflow, step_limit, wrong_answer,
    broke_tests (fix: code no longer imports/runs), tests_fail (fix: code runs, hidden tests fail),
    timeout, backend_error.
    """
    if r.get("success"):
        return None
    stop = r.get("stop_reason")
    if stop == "malformed_loop":
        return "invalid_tool_call_format"
    if stop in ("context_overflow", "timeout", "backend_error"):
        return stop
    if r["task_type"] == "fix":
        return "broke_tests" if r.get("broke_code") else "tests_fail"
    if stop == "submitted":
        return "wrong_answer"
    if r.get("repeated_calls", 0) >= LOOP_THRESHOLD:
        return "loop_repeated_action"
    return "step_limit"


def failure_table(records: list[dict], condition_ids: Iterable[str]) -> list[dict]:
    rows = []
    for cid in condition_ids:
        c = Counter(failure_category(r) for r in records if r["condition"] == cid)
        c.pop(None, None)
        rows += [{"condition": cid, "category": k, "count": v} for k, v in sorted(c.items())]
    return rows


def breakdown(records: list[dict], condition_ids: Iterable[str], key: str = "task_type") -> list[dict]:
    """Success by task type, or by tag when key='tag:<name>' (e.g. tag:beyond_100_lines)."""
    def group(r):
        if key.startswith("tag:"):
            return "with tag" if key[4:] in r.get("tags", []) else "without tag"
        return r.get(key)
    rows = []
    for cid in condition_ids:
        groups = defaultdict(list)
        for r in records:
            if r["condition"] == cid:
                groups[group(r)].append(r)
        for g, rs in sorted(groups.items(), key=lambda kv: str(kv[0])):
            tm = task_means(rs, cid)
            rows.append({"condition": cid, "group": g, "n_tasks": len(tm),
                         "success": sum(tm.values()) / len(tm) if tm else float("nan")})
    return rows


def complexity_table(records: list[dict]) -> list[dict]:
    """Performance vs. complexity: implementation size of each feature against its token-cost
    change and success change relative to C0 (single-factor conditions only)."""
    from .interface import feature_loc
    loc = feature_loc()
    feature_of = {"C1": "window", "C2": "window", "C3": "line_numbers", "C4": "structured_errors",
                  "C5": "search_page_size"}
    base_tokens = _median([r["prompt_tokens"] for r in records if r["condition"] == "C0"])
    rows = []
    for cid, feat in feature_of.items():
        if not task_means(records, cid) or not task_means(records, "C0"):
            continue
        tokens = _median([r["prompt_tokens"] for r in records if r["condition"] == cid])
        rows.append({"condition": cid, "feature": feat, "feature_loc": loc[feat],
                     "median_prompt_tokens": tokens, "token_change_vs_C0": tokens - base_tokens,
                     "success_change_vs_C0": paired_comparison(records, cid, "C0", n_boot=200)["diff"]})
    return rows


def select_c6(records: list[dict]) -> dict:
    """Pre-registered rule for the combined condition, applied to DEV results only:
    for each factor, take the level whose paired gain over C0 is largest, and only if it is > 0;
    otherwise keep the baseline level. Ties go to the baseline level."""
    if any(r.get("split") != "dev" for r in records):
        raise ValueError("select_c6 must only see dev-split results")
    missing = [c for c in ("C0", "C1", "C2", "C3", "C4", "C5") if not task_means(records, c)]
    if missing:
        raise ValueError(f"dev results are missing conditions {missing}")
    gains = {cid: paired_comparison(records, cid, "C0", n_boot=200)["diff"]
             for cid in ("C1", "C2", "C3", "C4", "C5")}
    spec = {"window": None, "line_numbers": False, "structured_errors": False, "search_page_size": None}
    best_w = max(("C1", "C2"), key=lambda c: gains[c])
    if gains[best_w] > 0:
        spec["window"] = CONDITIONS[best_w].window
    if gains["C3"] > 0:
        spec["line_numbers"] = True
    if gains["C4"] > 0:
        spec["structured_errors"] = True
    if gains["C5"] > 0:
        spec["search_page_size"] = CONDITIONS["C5"].search_page_size
    spec["source"] = {"dev_gains_vs_C0": gains, "rule": " ".join(select_c6.__doc__.split())}
    return spec


def _write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        path.write_text("")
        return
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def _fmt(x) -> str:
    return f"{x:.3f}" if isinstance(x, float) else str(x)


def _md_table(rows: list[dict]) -> str:
    if not rows:
        return "_none_\n"
    cols = list(rows[0])
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    out += ["| " + " | ".join(_fmt(r[c]) for c in cols) + " |" for r in rows]
    return "\n".join(out) + "\n"


def write_report(run_dir: str | Path, contrasts: Optional[list[tuple[str, str]]] = None,
                 n_boot: int = 10000, tags: Iterable[str] = ()) -> Path:
    run_dir = Path(run_dir)
    records, n_err = clean_records(load_records(run_dir / RESULTS_FILE))
    present = sorted({r["condition"] for r in records})
    contrasts = [(a, b) for a, b in (contrasts or DEFAULT_CONTRASTS) if a in present and b in present]
    comps = [paired_comparison(records, a, b, n_boot) for a, b in contrasts]
    adj = holm({c["contrast"]: c["p_perm"] for c in comps})
    for c in comps:
        c["p_holm"] = adj[c["contrast"]]
    summary = condition_summary(records, present, n_boot)
    failures = failure_table(records, present)
    by_type = breakdown(records, present, "task_type")
    complexity = complexity_table(records)
    out = run_dir / "report"
    out.mkdir(exist_ok=True)
    _write_csv(out / "conditions.csv", summary)
    _write_csv(out / "contrasts.csv", comps)
    _write_csv(out / "failures.csv", failures)
    _write_csv(out / "by_task_type.csv", by_type)
    _write_csv(out / "complexity.csv", complexity)
    md = ["# Results summary (auto-generated; interpret it yourselves)\n",
          f"Episodes used: {len(records)}. Harness errors excluded: {n_err}"
          + (" (re-run them before reporting)" if n_err else "") + ".\n",
          "## Success by condition (task-level mean over seeds, 95% bootstrap CI over tasks)\n",
          _md_table(summary), "\n## Paired contrasts (difference in success, A minus B)\n", _md_table(comps),
          "\n## Success by task type\n", _md_table(by_type), "\n## Automatic failure categories\n",
          _md_table(failures), "\n## Performance vs. complexity (single-factor conditions vs C0)\n",
          _md_table(complexity)]
    for tag in tags:
        md += [f"\n## Success split by tag `{tag}`\n", _md_table(breakdown(records, present, f"tag:{tag}"))]
    (out / "summary.md").write_text("\n".join(md), encoding="utf-8")
    return out / "summary.md"


def write_c6(run_dir: str | Path, out_path: str | Path) -> dict:
    records, _ = clean_records(load_records(Path(run_dir) / RESULTS_FILE))
    spec = select_c6(records)
    Path(out_path).write_text(json.dumps(spec, indent=2))
    return spec
