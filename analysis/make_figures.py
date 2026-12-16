"""Charts and diagrams for the report and slides. Numbers only; no interpretation in titles.

Usage (repo root, venv with matplotlib):
    python analysis/make_figures.py --runs runs/test --tasks data/tasks.jsonl --out analysis/figures

Charts read runs/test through ifablate.evaluation (same statistics as `ifablate evaluate`:
task-level means, paired bootstrap n_boot=10000, seed 0). The interface-conditions figure is
produced by running the harness's own Renderer/Workspace on a repo from data/repos, so the
text shown is the exact text the model sees.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from ifablate.config import CONDITIONS, InterfaceConfig  # noqa: E402
from ifablate.evaluation import (breakdown, clean_records, complexity_table, condition_summary,  # noqa: E402
                                 failure_category, paired_comparison, task_means, bootstrap_mean_ci,
                                 sign_flip_p)
from ifablate.interface import Renderer  # noqa: E402
from ifablate.runner import load_records  # noqa: E402
from ifablate.tools import Workspace  # noqa: E402

N_BOOT = 10000
NAMES = {"C0": "C0 baseline", "C1": "C1 window-100", "C2": "C2 window-30", "C3": "C3 line numbers",
         "C4": "C4 structured errors", "C5": "C5 paginated search", "C6": "C6 combined"}
INK, MUTED, GRID = "#1f2328", "#6e7781", "#d0d7de"
BASE, ACCENT, WARN = "#8c959f", "#0969da", "#d1661a"
SEQ = "Blues"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
    "xtick.color": INK, "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False,
    "axes.titleweight": "bold", "axes.titlesize": 10, "figure.dpi": 100, "savefig.dpi": 220,
    "savefig.bbox": "tight", "savefig.pad_inches": 0.08,
})
MONO = "Menlo" if any("Menlo" in f.name for f in matplotlib.font_manager.fontManager.ttflist) else "DejaVu Sans Mono"


def save(fig, out: Path, name: str) -> str:
    p = out / name
    fig.savefig(p)
    plt.close(fig)
    return p.name


# ===================================================================== charts
def chart_success(recs, conds, out):
    rows = {r["condition"]: r for r in condition_summary(recs, conds, N_BOOT)}
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    ys = list(range(len(conds)))[::-1]
    for y, c in zip(ys, conds):
        r = rows[c]
        col = BASE if c == "C0" else ACCENT
        ax.plot([r["ci_lo"], r["ci_hi"]], [y, y], color=col, lw=2, solid_capstyle="round")
        ax.plot(r["success"], y, "o", color=col, ms=7, zorder=3)
        ax.text(r["ci_hi"] + 0.012, y, f"{r['success']:.3f}", va="center", fontsize=8, color=INK)
    ax.axvline(rows["C0"]["success"], color=BASE, lw=1, ls=":", zorder=0)
    ax.set_yticks(ys, [NAMES[c] for c in conds])
    ax.set_xlim(0.55, 1.05)
    ax.set_xlabel("Task success (mean over 30 test tasks; 3 seeds each), 95% bootstrap CI")
    ax.set_title("Test-set success by condition")
    ax.grid(axis="x", color=GRID, lw=0.6)
    return save(fig, out, "fig1_success_by_condition.png")


def chart_delta(recs, conds, out):
    variants = [c for c in conds if c != "C0"]
    comps = [paired_comparison(recs, c, "C0", N_BOOT) for c in variants]
    fig, ax = plt.subplots(figsize=(6.4, 2.8))
    ax.axvspan(-0.15, 0.15, color="#f6f8fa", zorder=0)
    for x in (-0.15, 0.15):
        ax.axvline(x, color=MUTED, lw=0.8, ls="--", zorder=1)
    ax.axvline(0, color=INK, lw=1, zorder=1)
    ys = list(range(len(variants)))[::-1]
    for y, c, k in zip(ys, variants, comps):
        ax.plot([k["ci_lo"], k["ci_hi"]], [y, y], color=ACCENT, lw=2, solid_capstyle="round", zorder=2)
        ax.plot(k["diff"], y, "o", color=ACCENT, ms=7, zorder=3)
        ax.text(0.33, y, f"{k['diff']:+.3f}  [{k['ci_lo']:+.3f}, {k['ci_hi']:+.3f}]   "
                         f"{k['tasks_a_better']}/{k['tasks_b_better']}/{k['ties']}",
                va="center", fontsize=7.5, color=INK, family=MONO)
    ax.text(0.33, len(variants) - 0.35, "Δ  [95% CI]           +/−/tie", fontsize=7.5, color=MUTED, family=MONO)
    ax.set_yticks(ys, [NAMES[c] for c in variants])
    ax.set_xlim(-0.3, 0.3)
    ax.set_ylim(-0.6, len(variants) - 0.1)
    ax.set_xlabel("Difference in task success vs C0 (paired over 30 tasks)")
    ax.set_title("Paired difference from baseline")
    fig.text(0.01, -0.06, "Shaded band: ±15 points, the smallest effect the progress report (§3.4) said 30 tasks "
             "could detect.  +/−/tie = tasks where the variant was higher / lower / equal.", fontsize=6.5, color=MUTED)
    return save(fig, out, "fig2_delta_vs_c0.png")


def chart_task_type(recs, conds, out):
    rows = breakdown(recs, conds, "task_type")
    types = ["locate", "trace", "fix"]
    m = [[next(r["success"] for r in rows if r["condition"] == c and r["group"] == t) for c in conds] for t in types]
    fig, ax = plt.subplots(figsize=(6.4, 1.9))
    im = ax.imshow(m, cmap=SEQ, vmin=0.5, vmax=1.0, aspect="auto")
    for i in range(len(types)):
        for j in range(len(conds)):
            v = m[i][j]
            ax.text(j, i, f"{v:.3f}", ha="center", va="center", fontsize=8, color="white" if v > 0.85 else INK)
    ax.set_xticks(range(len(conds)), conds)
    ax.set_yticks(range(len(types)), [f"{t} (10 tasks)" for t in types])
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02)
    cb.ax.tick_params(labelsize=7)
    cb.outline.set_visible(False)
    ax.set_title("Task success by task type and condition")
    return save(fig, out, "fig3_success_by_task_type.png")


def chart_flips(recs, conds, out):
    idx = {(r["task_id"], r["condition"], r["seed"]): r for r in recs}
    variants = [c for c in conds if c != "C0"]
    wins, losses = [], []
    for v in variants:
        w = l = 0
        for (t, c, s), r in idx.items():
            if c == v and (t, "C0", s) in idx:
                b = idx[(t, "C0", s)]
                w += (not b["success"]) and r["success"]
                l += b["success"] and not r["success"]
        wins.append(w)
        losses.append(l)
    fig, ax = plt.subplots(figsize=(6.4, 2.6))
    ys = list(range(len(variants)))[::-1]
    ax.barh(ys, wins, color=ACCENT, height=0.6, label="C0 failed, variant succeeded")
    ax.barh(ys, [-x for x in losses], color=WARN, height=0.6, label="C0 succeeded, variant failed")
    for y, w, l in zip(ys, wins, losses):
        ax.text(w + 0.3, y, str(w), va="center", fontsize=8)
        ax.text(-l - 0.3, y, str(l), va="center", ha="right", fontsize=8)
    ax.axvline(0, color=INK, lw=1)
    ax.set_yticks(ys, [NAMES[c] for c in variants])
    lim = max(max(wins), max(losses)) + 3
    ax.set_xlim(-lim, lim)
    ax.set_xticks(range(-lim + lim % 5, lim, 5), [str(abs(x)) for x in range(-lim + lim % 5, lim, 5)])
    ax.set_xlabel("Episode pairs (same task, same seed; 90 pairs per condition)")
    ax.set_title("Paired outcome flips relative to C0")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2, fontsize=7, frameon=False)
    return save(fig, out, "fig4_paired_flips.png")


def chart_failures(recs, conds, out):
    cats = ["wrong_answer", "step_limit", "tests_fail", "broke_tests", "loop_repeated_action",
            "context_overflow", "invalid_tool_call_format", "timeout"]
    palette = ["#0969da", "#54aeff", "#8250df", "#c297ff", "#d1661a", "#fb8f44", "#57606a", "#afb8c1"]
    counts = {c: Counter(failure_category(r) for r in recs if r["condition"] == c) for c in conds}
    present = [k for k in cats if any(counts[c][k] for c in conds)]
    fig, ax = plt.subplots(figsize=(6.4, 2.9))
    left = [0] * len(conds)
    ys = list(range(len(conds)))[::-1]
    for k in present:
        vals = [counts[c][k] for c in conds]
        ax.barh(ys, vals, left=left, color=palette[cats.index(k)], height=0.62, label=k, edgecolor="white", lw=0.6)
        left = [a + b for a, b in zip(left, vals)]
    for y, tot in zip(ys, left):
        ax.text(tot + 0.3, y, f"{tot} of 90", va="center", fontsize=8)
    ax.set_yticks(ys, [NAMES[c] for c in conds])
    ax.set_xlim(0, max(left) + 6)
    ax.set_xlabel("Failed episodes (automatic category)")
    ax.set_title("Failure categories by condition")
    ax.legend(fontsize=6.5, frameon=False, ncol=4, loc="upper center", bbox_to_anchor=(0.45, -0.22))
    return save(fig, out, "fig5_failure_categories.png")


def chart_cost(recs, conds, out):
    rows = {r["condition"]: r for r in condition_summary(recs, conds, 200)}
    fig, axs = plt.subplots(1, 3, figsize=(6.6, 2.5), sharey=True)
    ys = list(range(len(conds)))[::-1]
    specs = [("median_prompt_tokens", "Median prompt tokens\nper episode", lambda v: f"{v / 1000:.1f}k"),
             ("mean_steps", "Mean steps\nper episode", lambda v: f"{v:.1f}"),
             ("median_wall_s", "Median wall time\nper episode (s)", lambda v: f"{v:.1f}")]
    for ax, (key, label, f) in zip(axs, specs):
        vals = [rows[c][key] for c in conds]
        ax.barh(ys, vals, color=[BASE if c == "C0" else ACCENT for c in conds], height=0.6)
        for y, v in zip(ys, vals):
            ax.text(v, y, " " + f(v), va="center", fontsize=7)
        ax.set_xlim(0, max(vals) * 1.32)
        ax.set_title(label, fontsize=8.5)
        ax.tick_params(axis="x", labelsize=7)
        ax.grid(axis="x", color=GRID, lw=0.5)
    axs[0].set_yticks(ys, conds)
    fig.suptitle("Cost per episode by condition", fontweight="bold", fontsize=10, y=1.13)
    return save(fig, out, "fig6_cost_per_episode.png")


def chart_complexity(recs, out):
    rows = complexity_table(recs)
    fig, axs = plt.subplots(1, 2, figsize=(6.6, 2.7))
    for ax, key, label in ((axs[0], "success_change_vs_C0", "Δ success vs C0"),
                           (axs[1], "token_change_vs_C0", "Δ median prompt tokens vs C0")):
        for r in rows:
            ax.plot(r["feature_loc"], r[key], "o", color=ACCENT, ms=6)
            dy = -10 if (r["condition"] == "C2" and key == "token_change_vs_C0") else 3
            ax.annotate(f"{r['condition']} {r['feature']}", (r["feature_loc"], r[key]), fontsize=7,
                        xytext=(4, dy), textcoords="offset points")
        ax.axhline(0, color=MUTED, lw=0.8)
        ax.set_xlabel("Lines of code implementing the feature")
        ax.set_ylabel(label)
        ax.set_xlim(0, max(r["feature_loc"] for r in rows) * 1.35)
        ax.grid(color=GRID, lw=0.5)
    fig.suptitle("Performance vs. complexity (single-factor conditions)", fontweight="bold", fontsize=10, y=1.02)
    fig.tight_layout()
    return save(fig, out, "fig7_complexity.png")


def _paired(recs, a, b, metric="success"):
    ma, mb = task_means(recs, a, metric), task_means(recs, b, metric)
    common = sorted(set(ma) & set(mb))
    d = [ma[t] - mb[t] for t in common]
    mean, lo, hi = bootstrap_mean_ci(d, N_BOOT, 0)
    return mean, lo, hi, len(common)


def chart_hypotheses(recs, out):
    sub = lambda f: [r for r in recs if f(r)]  # noqa: E731
    fix = sub(lambda r: r["task_type"] == "fix")
    lt = sub(lambda r: r["task_type"] in ("locate", "trace"))
    msh = sub(lambda r: "many_search_hits" in r.get("tags", []))
    succ = [("H1  C1 vs C0", recs, "C1", "C0"), ("H1  C2 vs C1", recs, "C2", "C1"),
            ("H2  C3 vs C0 (fix)", fix, "C3", "C0"), ("H4  C5 vs C0 (locate+trace)", lt, "C5", "C0"),
            ("H4  C5 vs C0 (many_search_hits)", msh, "C5", "C0"), ("H5  C6 vs C0", recs, "C6", "C0")]
    succ += [(f"H5  C6 vs {c}", recs, "C6", c) for c in ("C1", "C2", "C3", "C4", "C5")]
    cnt = [("H3  C4 vs C0: malformed calls", "malformed_calls"), ("H3  C4 vs C0: repeated calls", "repeated_calls")]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(6.4, 4.6), gridspec_kw={"height_ratios": [len(succ), len(cnt) + 0.6]})
    for ax, items, xlabel in ((a1, succ, "Difference in task success (A − B), 95% paired bootstrap CI"),
                              (a2, cnt, "Difference in calls per episode (C4 − C0), 95% paired bootstrap CI")):
        ys = list(range(len(items)))[::-1]
        for y, it in zip(ys, items):
            mean, lo, hi, n = _paired(*it[1:]) if ax is a1 else _paired(recs, "C4", "C0", it[1])
            ax.plot([lo, hi], [y, y], color=ACCENT, lw=2, solid_capstyle="round")
            ax.plot(mean, y, "o", color=ACCENT, ms=6, zorder=3)
            ax.text(1.01, y, f"{mean:+.3f} [{lo:+.3f}, {hi:+.3f}] n={n}", transform=ax.get_yaxis_transform(),
                    va="center", fontsize=7, family=MONO)
        ax.axvline(0, color=INK, lw=1)
        ax.set_ylim(-0.6, len(items) - 0.4)
        ax.set_yticks(ys, [it[0] for it in items], fontsize=7.5)
        ax.set_xlabel(xlabel, fontsize=8)
        ax.grid(axis="x", color=GRID, lw=0.5)
    a1.set_title("Comparisons named by hypotheses H1–H5 (test set)")
    fig.tight_layout()
    return save(fig, out, "fig8_hypothesis_contrasts.png")


# =================================================================== diagrams
def _box(ax, x, y, w, h, title, sub="", fc="#ffffff", ec=MUTED, lw=1.0, title_size=8.5, sub_size=6.8):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.008,rounding_size=0.012",
                                fc=fc, ec=ec, lw=lw, zorder=2))
    ty = y + h / 2 + (0.012 if sub else 0)
    ax.text(x + w / 2, ty, title, ha="center", va="bottom" if sub else "center", fontsize=title_size,
            fontweight="bold", color=INK, zorder=3)
    if sub:
        ax.text(x + w / 2, y + h / 2 - 0.004, sub, ha="center", va="top", fontsize=sub_size, color=MUTED,
                zorder=3, linespacing=1.25)


def _arrow(ax, p, q, label="", both=False, rad=0.0, color=MUTED, lpos=0.5, loff=(0, 0.012)):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="<|-|>" if both else "-|>", mutation_scale=9, color=color,
                                 lw=1.0, connectionstyle=f"arc3,rad={rad}", zorder=1, shrinkA=2, shrinkB=2))
    if label:
        mx, my = p[0] + (q[0] - p[0]) * lpos + loff[0], p[1] + (q[1] - p[1]) * lpos + loff[1]
        ax.text(mx, my, label, ha="center", va="bottom", fontsize=6.3, color=MUTED, zorder=3,
                bbox=dict(fc="white", ec="none", pad=0.4))


def _canvas(w, h):
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    return fig, ax


def diagram_architecture(out):
    fig, ax = _canvas(8.4, 4.8)
    W, H = 0.225, 0.135
    X = [0.01, 0.26, 0.51, 0.76]
    cx = [x + W / 2 for x in X]
    R = [0.82, 0.56, 0.31, 0.03]
    S = 6.2
    _box(ax, X[0], R[0], W, H, "Task suite", "data/tasks.jsonl · 45 tasks (15 dev, 30 test)\nbuilt + verified by build_task_suite.py", sub_size=S)
    _box(ax, X[1], R[0], W, H, "Run orchestrator", "runner.py · task × condition × seed\nshuffled order · resumable", sub_size=S)
    _box(ax, X[2], R[0], W, H, "Agent loop", "agent.py · one tool call per turn\nparsing.py · 25 steps · 15-min timeout", sub_size=S)
    _box(ax, X[3], R[0], W, H, "Model backend", "backends.py · mlx-lm, Qwen3.5-9B 4-bit\nfixed sampling · prompt-cache reuse", sub_size=S)
    _box(ax, X[1], R[1], W, H, "Sandbox", "tasks.py · fresh copy of the\nrepository for every episode", sub_size=S)
    _box(ax, X[2], R[1], W, H, "Tools", "tools.py · list_dir · view · search\nedit · run_tests (+ submit)", sub_size=S)
    _box(ax, X[3], R[1], W, H, "Event logger", "logging_utils.py · one JSONL per episode\nevents/<cond>/<task>__s<seed>.jsonl", sub_size=S)
    _box(ax, X[1], R[2], W, H, "Grader", "grading.py · exact match (locate, trace)\nhidden unit tests (fix)", sub_size=S)
    _box(ax, X[2], R[2], W, H, "Renderer", "interface.py + config.py · the ONLY\ncode that differs by condition (C0–C6)",
         fc="#ddf4ff", ec=ACCENT, lw=2.0, sub_size=S)
    _box(ax, X[0], R[3], W, H, "select-c6", "evaluation.select_c6 · fixed rule\napplied to dev results only", sub_size=S)
    _box(ax, X[1], R[3], W, H, "results.jsonl", "one record per episode\n+ run_meta.json (settings, hashes)", sub_size=S)
    _box(ax, X[2], R[3], W, H, "Evaluation", "evaluation.py · paired bootstrap\nsign-flip + Holm · failure taxonomy", sub_size=S)
    _box(ax, X[3], R[3], W, H, "Report", "report/summary.md + CSVs\n→ analysis/ tables and figures", sub_size=S)
    mid = lambda r: r + H / 2  # noqa: E731
    _arrow(ax, (X[0] + W, mid(R[0])), (X[1], mid(R[0])), "tasks")
    _arrow(ax, (X[1] + W, mid(R[0])), (X[2], mid(R[0])), "episode")
    _arrow(ax, (X[2] + W, mid(R[0])), (X[3], mid(R[0])), "chat ⇄ text", both=True)
    _arrow(ax, (cx[1], R[0]), (cx[1], R[1] + H), "fresh repo")
    _arrow(ax, (cx[2], R[0]), (cx[2], R[1] + H), "call ⇄ observation", both=True)
    _arrow(ax, (X[2] + W, R[0] + 0.01), (X[3] + 0.03, R[1] + H), "every turn, call\nand observation", lpos=0.5, loff=(0.035, -0.02))
    _arrow(ax, (X[1] + W, mid(R[1])), (X[2], mid(R[1])), "files", both=True)
    _arrow(ax, (cx[2], R[1]), (cx[2], R[2] + H), "raw output ⇄ rendered text", both=True)
    _arrow(ax, (cx[1], R[1]), (cx[1], R[2] + H), "final repo state")
    _arrow(ax, (cx[1], R[2]), (cx[1], R[3] + H), "success")
    _arrow(ax, (X[1] + W, mid(R[3])), (X[2], mid(R[3])), "")
    _arrow(ax, (X[2] + W, mid(R[3])), (X[3], mid(R[3])), "")
    _arrow(ax, (X[1], mid(R[3])), (X[0] + W, mid(R[3])), "dev only")
    _arrow(ax, (cx[0], R[3] + H), (X[1] + 0.006, R[0]), "--c6 c6.json\n(C6 definition)", lpos=0.45, loff=(-0.04, 0))
    return save(fig, out, "diagram_architecture.png")


def diagram_agent_loop(out):
    fig, ax = _canvas(8.6, 3.3)
    W, H = 0.165, 0.17
    X = [0.012, 0.212, 0.412, 0.612, 0.812]
    y = 0.55
    _box(ax, X[0], y, W, H, "Messages", "system prompt + task\n+ all previous turns", sub_size=6.3)
    _box(ax, X[1], y, W, H, "Model turn", "backends.generate()\ncontext limit 32,768 tokens", sub_size=6.3)
    _box(ax, X[2], y, W, H, "Parse tool call", "parsing.parse_tool_call()\nfirst call only", sub_size=6.3)
    _box(ax, X[3], y, W, H, "Run tool", "tools.Workspace.dispatch()", sub_size=6.3)
    _box(ax, X[4], y, W, H, "Render output", "interface.Renderer\n(condition C0–C6)", fc="#ddf4ff", ec=ACCENT, lw=2, sub_size=6.3)
    yb, hb = 0.06, 0.15
    _box(ax, X[1], yb, W, hb, "context_overflow", "prompt over 32,768 tokens", fc="#fff1e5", ec=WARN, sub_size=6.3)
    _box(ax, X[2], yb, W, hb, "malformed_loop", "3 unparseable turns in a row", fc="#fff1e5", ec=WARN, sub_size=6.3)
    _box(ax, X[3], yb, W, hb, "submitted", "submit(answer) → grader", fc="#dafbe1", ec="#1a7f37", sub_size=6.3)
    _box(ax, X[4], yb, W, hb, "step_limit / timeout", "25 steps · 15 minutes", fc="#fff1e5", ec=WARN, sub_size=6.3)
    m = y + H / 2
    for i in range(4):
        _arrow(ax, (X[i] + W, m), (X[i + 1], m), "")
    ax.text(X[3] - 0.0175, y + H + 0.03, "valid call", ha="center", va="bottom", fontsize=5.9, color=MUTED)
    top = y + H + 0.012
    ax.plot([X[4] + W / 2, X[4] + W / 2, X[0] + W / 2], [top, 0.93, 0.93], color=ACCENT, lw=1.1, zorder=1)
    _arrow(ax, (X[0] + W / 2, 0.93), (X[0] + W / 2, top), "", color=ACCENT)
    ax.text(0.5, 0.945, "observation appended → next turn  (tool specs and prompt identical in every condition)",
            ha="center", va="bottom", fontsize=6.6, color=ACCENT)
    labels = ["prompt too long", "3rd parse error in a row", "submit called", "limit reached"]
    for i, lab in enumerate(labels):
        _arrow(ax, (X[i + 1] + W / 2, y), (X[i + 1] + W / 2, yb + hb), lab, lpos=0.55)
    ax.text(X[2] + W / 2 + 0.008, 0.30, "1st or 2nd: fixed retry\nmessage, next turn", fontsize=5.9, color=MUTED,
            ha="left", va="center")
    return save(fig, out, "diagram_agent_loop.png")


def diagram_protocol(out, meta_dev, meta_test, c6):
    fig, ax = _canvas(9.6, 2.0)
    steps = [("Task suite", "45 tasks built and\nverified (--check)"),
             ("Smoke + bench", "3 C0 episodes;\nspeed estimate"),
             ("Dev run", "15 tasks × C0–C5\n× seed 0 = 90"),
             ("select-c6", "rule on dev gains\n→ " + c6.replace(" + ", " +\n")),
             ("Freeze", "tasks.jsonl, task_specs.py,\nc6.json hashed\n(no git tag)"),
             ("Test run", "30 tasks × C0–C6\n× seeds 0–2 = 630"),
             ("Evaluate", "paired bootstrap,\nHolm, taxonomy"),
             ("Failure analysis", "stratified sample,\npaired flips, edge cases")]
    n, w = len(steps), 0.098
    gap = (0.98 - n * w) / (n - 1)
    for i, (t, s) in enumerate(steps):
        x = 0.01 + i * (w + gap)
        hi = t == "Test run"
        _box(ax, x, 0.26, w, 0.52, t, s, fc="#ddf4ff" if hi else "#ffffff", ec=ACCENT if hi else MUTED,
             lw=1.8 if hi else 1.0, title_size=7.4, sub_size=5.7)
        if i < n - 1:
            _arrow(ax, (x + w, 0.52), (x + w + gap, 0.52))
    ax.text(0.01, 0.08, "Dev split: calibration and C6 choice only.  Test split: all reported results.  "
                        f"Model {meta_test['backend']['model']}, temperature {meta_test['run_config']['temperature']}, "
                        f"top-p {meta_test['run_config']['top_p']}, thinking off, "
                        f"{meta_test['run_config']['max_steps']}-step limit.", fontsize=6.4, color=MUTED)
    return save(fig, out, "diagram_protocol.png")


def _clip(text: str, n_lines: int, width: int = 62) -> str:
    lines = text.splitlines()
    out = [ln if len(ln) <= width else ln[: width - 1] + "…" for ln in lines[:n_lines]]
    if len(lines) > n_lines:
        out.append(f"… ({len(lines) - n_lines} more lines)")
    return "\n".join(out)


def _with_tail(text: str, head: int, width: int = 62) -> str:
    lines = text.splitlines()
    if len(lines) <= head + 1:
        return _clip(text, head + 1, width)
    body = [ln if len(ln) <= width else ln[: width - 1] + "…" for ln in lines[:head]]
    return "\n".join(body + [f"… ({len(lines) - head - 1} lines)", lines[-1]])


def diagram_conditions(base: Path, out):
    repo = base / "repos" / "pyjwt"
    f, start = "jwt/api_jwt.py", 300
    ws = lambda c: Workspace(repo, Renderer(c))  # noqa: E731
    bad_edit = {"path": f, "old_text": "no such text", "new_text": "x"}
    panels = [
        ("C0 baseline · view(path, start_line=300)",
         _clip(ws(CONDITIONS["C0"]).view(f, start).text, 6) + "\n(everything from start_line to end of file;\n no header, no line numbers)"),
        ("C2 window-30 · same call (C1: same, 100 lines)", _with_tail(ws(CONDITIONS["C2"]).view(f, start).text, 7)),
        ("C3 line numbers · same call", _clip(ws(CONDITIONS["C3"]).view(f, start).text, 7)),
        ("C0 baseline · failed edit (raw traceback)", _clip(ws(CONDITIONS["C0"]).dispatch("edit", bad_edit).text, 7, 64)),
        ("C4 structured errors · same failed edit", _wrap(ws(CONDITIONS["C4"]).dispatch("edit", bad_edit).text, 62)),
        ("C5 paginated search · search('self', 'jwt')", _with_tail(ws(CONDITIONS["C5"]).search("self", "jwt").text, 5)),
    ]
    fig, axs = plt.subplots(3, 2, figsize=(8.4, 5.6))
    for ax, (title, body) in zip(axs.flat, panels):
        ax.axis("off")
        ax.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0,rounding_size=0.02", transform=ax.transAxes,
                                    fc="#f6f8fa", ec=GRID, lw=0.8))
        ax.text(0.03, 0.93, title, transform=ax.transAxes, fontsize=8, fontweight="bold", color=INK, va="top")
        ax.text(0.03, 0.78, body, transform=ax.transAxes, fontsize=6.2, family=MONO, color=INK, va="top",
                linespacing=1.3)
    fig.suptitle("What the model sees in each condition (exact harness output, PyJWT repo)",
                 fontweight="bold", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    return save(fig, out, "diagram_conditions.png")


def _wrap(text: str, width: int) -> str:
    import textwrap
    return "\n".join(textwrap.fill(p, width) for p in text.splitlines())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default="runs/test")
    ap.add_argument("--dev-runs", default="runs/dev")
    ap.add_argument("--tasks", default="data/tasks.jsonl")
    ap.add_argument("--c6", default="runs/c6.json")
    ap.add_argument("--out", default="analysis/figures")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    recs, n_err = clean_records(load_records(Path(a.runs) / "results.jsonl"))
    conds = sorted({r["condition"] for r in recs})
    meta_test = json.loads((Path(a.runs) / "run_meta.json").read_text())
    meta_dev = json.loads((Path(a.dev_runs) / "run_meta.json").read_text()) if (Path(a.dev_runs) / "run_meta.json").exists() else {}
    spec = json.loads(Path(a.c6).read_text())
    c6 = " + ".join(x for x, on in (("window " + str(spec.get("window")), spec.get("window")),
                                    ("line numbers", spec.get("line_numbers")),
                                    ("structured errors", spec.get("structured_errors")),
                                    ("paginated search", spec.get("search_page_size"))) if on) or "baseline"
    made = [chart_success(recs, conds, out), chart_delta(recs, conds, out), chart_task_type(recs, conds, out),
            chart_flips(recs, conds, out), chart_failures(recs, conds, out), chart_cost(recs, conds, out),
            chart_complexity(recs, out), chart_hypotheses(recs, out),
            diagram_architecture(out), diagram_agent_loop(out), diagram_protocol(out, meta_dev, meta_test, c6),
            diagram_conditions(Path(a.tasks).parent, out)]
    print(f"{len(recs)} episodes ({n_err} harness errors excluded); wrote {len(made)} files to {out}:")
    for m in made:
        print("  ", m)


if __name__ == "__main__":
    main()
