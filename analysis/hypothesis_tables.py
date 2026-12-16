"""Comparisons each hypothesis (H1-H5) needs, from runs/test, with result labels.

Hypothesis wording and the label rule come from analysis/hypotheses.py. H1-H5 were reframed after
the progress report from directional predictions to non-directional
questions; scope is unchanged and the original wording is kept in hypotheses.ORIGINAL_WORDING.

Usage (repo root, venv active):
    python analysis/hypothesis_tables.py --runs runs/test --out analysis/hypothesis_tables.md

Same statistics as `ifablate evaluate`: unit = task (mean over seeds), paired bootstrap over tasks
(n_boot=10000, seed 0) for the 95% CI, two-sided sign-flip permutation p-value (seed 0).
These contrasts were not all in the evaluate default family; raw p-values are reported and
the Holm column is computed only within each table. The `result` column applies
hypotheses.result_label to that within-table Holm p and the CI. Turns and tokens are observed
values only and are never labelled.
"""
from __future__ import annotations

import argparse
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from ifablate.evaluation import bootstrap_mean_ci, clean_records, holm, sign_flip_p, task_means  # noqa: E402
from ifablate.runner import load_records  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hypotheses import (CHANGE, HYPOTHESES, MIN_EFFECT, MIN_EFFECT_NOTE, NO_CHANGE,  # noqa: E402
                        ORIGINAL_WORDING, REFRAMING_NOTE, RULE_TEXT, hypothesis_label, result_label)

HOLM_NOTE = "Labels use the Holm correction within each hypothesis's table (`p_holm_within_table`)."


def robustness_note(summary) -> str:
    """Says whether the alternative label choices could matter, from the computed contrast labels."""
    if not any(r["result"] == CHANGE for rs, _ in summary.values() for r in rs):
        return ("No tested contrast meets the rule, so none of the alternatives (a 15-point minimum effect, "
                "a larger Holm family such as C1-C6 vs C0 in report Table 1, or requiring all six H5 contrasts "
                "to change) would change any label; each can only remove detections.")
    return ("At least one contrast meets the rule: a 15-point minimum effect, a larger Holm family or requiring "
            "all six H5 contrasts could change labels, so check them before reporting.")

N_BOOT = 10000


def paired(records, a, b, metric="success"):
    ma, mb = task_means(records, a, metric), task_means(records, b, metric)
    common = sorted(set(ma) & set(mb))
    d = [ma[t] - mb[t] for t in common]
    mean, lo, hi = bootstrap_mean_ci(d, N_BOOT, 0)
    ceil = sum(1 for t in common if ma[t] == 1.0 and mb[t] == 1.0) if metric == "success" else None
    return {"contrast": f"{a} vs {b}", "metric": metric, "n_tasks": len(common),
            "mean_a": statistics.fmean(ma[t] for t in common) if common else float("nan"),
            "mean_b": statistics.fmean(mb[t] for t in common) if common else float("nan"),
            "diff": mean, "ci_lo": lo, "ci_hi": hi, "p_perm": sign_flip_p(d, N_BOOT, 0),
            "a_higher": sum(x > 0 for x in d), "b_higher": sum(x < 0 for x in d), "ties": sum(x == 0 for x in d),
            "ties_both_1.0": ceil}


def med_tokens(records, cond):
    xs = [r["prompt_tokens"] for r in records if r["condition"] == cond]
    return statistics.median(xs) if xs else float("nan")


def fmt(x):
    if x is None:
        return "–"
    return f"{x:.3f}" if isinstance(x, float) else str(x)


def table(rows, cols, holm_within=True):
    """Markdown table. With holm_within, adds the within-table Holm p and the result label (tested rows)."""
    if holm_within and rows:
        adj = holm({r["contrast"] + r["metric"]: r["p_perm"] for r in rows})
        for r in rows:
            r["p_holm_within_table"] = adj[r["contrast"] + r["metric"]]
            r["result"] = result_label(r["p_holm_within_table"], r["ci_lo"], r["ci_hi"], r["diff"],
                                       min_effect=MIN_EFFECT if r["metric"] == "success" else None)
        cols = cols + ["p_holm_within_table", "result"]
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    out += ["| " + " | ".join(fmt(r.get(c)) for c in cols) + " |" for r in rows]
    return "\n".join(out) + "\n"


COLS = ["contrast", "n_tasks", "mean_a", "mean_b", "diff", "ci_lo", "ci_hi", "p_perm",
        "a_higher", "b_higher", "ties", "ties_both_1.0"]
MCOLS = ["contrast", "metric", "n_tasks", "mean_a", "mean_b", "diff", "ci_lo", "ci_hi", "p_perm",
         "a_higher", "b_higher", "ties"]


def mean_steps(records, cond):
    xs = [r["steps"] for r in records if r["condition"] == cond]
    return statistics.fmean(xs) if xs else float("nan")


def outcome_flips(records, a, b):
    """(pairs, pairs with a different success outcome) over matching (task, seed) runs."""
    sa = {(r["task_id"], r["seed"]): bool(r["success"]) for r in records if r["condition"] == a}
    sb = {(r["task_id"], r["seed"]): bool(r["success"]) for r in records if r["condition"] == b}
    common = set(sa) & set(sb)
    return len(common), sum(sa[k] != sb[k] for k in common)


def heading(hid):
    return [f"## {hid}: {HYPOTHESES[hid]}\n", f"Original directional wording (progress report): \"{ORIGINAL_WORDING[hid]}\"\n"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default="runs/test")
    ap.add_argument("--out", default="analysis/hypothesis_tables.md")
    a = ap.parse_args()
    recs, n_err = clean_records(load_records(Path(a.runs) / "results.jsonl"))
    sub = lambda f: [r for r in recs if f(r)]  # noqa: E731
    conds = sorted({r["condition"] for r in recs})
    md = ["# Hypothesis comparison tables and result labels\n",
          f"Source: `{a.runs}`, {len(recs)} episodes, {n_err} harness errors excluded. "
          "Unit = task (mean success over seeds 0-2). diff = mean over tasks of (A − B); "
          "95% CI = paired bootstrap over tasks (10,000 resamples, seed 0); p_perm = two-sided sign-flip test. "
          "`a_higher`/`b_higher` = tasks where A/B has the larger per-task mean. `ties_both_1.0` = tasks where both conditions succeeded on every seed. "
          "Contrasts here are additional to the `evaluate` family (C1-C6 vs C0); "
          "`p_holm_within_table` adjusts only within the table it appears in.\n",
          REFRAMING_NOTE + "\n",
          f"Result rule: {RULE_TEXT} {MIN_EFFECT_NOTE} {HOLM_NOTE} "
          "Turns and tokens were never tested for significance and are reported as observed values only.\n"]
    summary = {}

    h1 = [paired(recs, "C1", "C0"), paired(recs, "C2", "C1"), paired(recs, "C2", "C0")]
    md += heading("H1") + [table(h1, COLS),
           "\nMean turns per episode (observed, not tested): " + ", ".join(f"{c} {mean_steps(recs, c):.1f}" for c in ("C0", "C1", "C2")) + "\n",
           "\nMedian prompt tokens per episode: " + ", ".join(f"{c} {med_tokens(recs, c):.0f}" for c in ("C0", "C1", "C2")) + "\n"]
    steps = [mean_steps(recs, c) for c in ("C0", "C1", "C2")]
    note = []
    if len(set(round(x, 1) for x in steps)) > 1:
        note.append("turns changed (observed: mean " + ", ".join(f"{c} {x:.1f}" for c, x in zip(("C0", "C1", "C2"), steps)) + ")")
    if all(r["result"] == NO_CHANGE for r in h1):
        note.append("success not significant after Holm")
    summary["H1"] = (h1, "; ".join(note))

    fix = sub(lambda r: r["task_type"] == "fix")
    h2 = [paired(fix, "C3", "C0")]
    md += ["\n"] + heading("H2") + ["Fix tasks only (10 tasks):\n\n", table(h2, COLS),
           "\nFor reference, same contrast on the other task types (not part of H2):\n\n",
           table([paired(sub(lambda r: r["task_type"] == t), "C3", "C0") | {"contrast": f"C3 vs C0 ({t})"}
                  for t in ("locate", "trace")], COLS, holm_within=False),
           "\nMedian prompt tokens per fix episode: " + ", ".join(f"{c} {med_tokens(fix, c):.0f}" for c in ("C0", "C3")) + "\n"]
    summary["H2"] = (h2, "an increase was impossible (C0 solved every fix task)" if h2[0]["mean_b"] == 1.0 else "")

    h3 = [paired(recs, "C4", "C0", m) for m in ("malformed_calls", "repeated_calls")]
    md += ["\n"] + heading("H3") + [
           "Per-episode counts averaged per task, then paired over tasks. `malformed_calls` = unparseable turns "
           "(the 'invalid tool calls' metric in `evaluate`); `repeated_calls` = tool call identical to the previous one; "
           "`tool_errors` = tool calls that returned an error (shown for reference; not named in H3). Negative diff = fewer in C4.\n\n",
           table(h3, MCOLS),
           "\nReference:\n\n", table([paired(recs, "C4", "C0", "tool_errors"), paired(recs, "C4", "C0")],
                                     MCOLS, holm_within=False)]
    n_pairs, n_diff = outcome_flips(recs, "C4", "C0")
    note = []
    if all(r["diff"] > 0 for r in h3) and all(r["result"] == NO_CHANGE for r in h3):
        note.append("call rates rose slightly (CIs include zero)")
    if n_diff == 0:
        note.append(f"outcomes unchanged in all {n_pairs} paired runs")
    summary["H3"] = (h3, "; ".join(note))

    lt = sub(lambda r: r["task_type"] in ("locate", "trace"))
    msh = sub(lambda r: "many_search_hits" in r.get("tags", []))
    h4 = [paired(lt, "C5", "C0") | {"contrast": "C5 vs C0 (locate+trace, 20 tasks)"},
          paired(msh, "C5", "C0") | {"contrast": "C5 vs C0 (many_search_hits, 10 tasks)"}]
    md += ["\n"] + heading("H4") + [table(h4, COLS),
           "\nMedian prompt tokens (locate+trace): " + ", ".join(f"{c} {med_tokens(lt, c):.0f}" for c in ("C0", "C5")) + "\n"]
    summary["H4"] = (h4, "")

    h5 = [paired(recs, "C6", c) for c in ("C0", "C1", "C2", "C3", "C4", "C5")]
    md += ["\n"] + heading("H5") + [
           "C6 against C0 and against every single-factor condition (no 'best single' is picked here, "
           "since choosing it from test results would be post hoc):\n\n",
           table(h5, COLS)]
    summary["H5"] = (h5, f"wide interval vs C0 ({h5[0]['ci_lo']:+.3f} to {h5[0]['ci_hi']:+.3f})")

    rows = ["\n## Result labels\n",
            "One label per hypothesis: \"Change detected\" if any tested contrast in its table meets the rule. "
            + robustness_note(summary) + "\n",
            "| hypothesis | tested contrasts | contrasts with a change | result | note |", "|---|---|---|---|---|"]
    for hid, (rs, note) in summary.items():
        k = sum(r["result"] == CHANGE for r in rs)
        rows.append(f"| {hid} | {len(rs)} | {k} | {hypothesis_label(r['result'] for r in rs)} | {note or '–'} |")
    md += rows

    md += ["\n## Seed variance (same task, same condition, seeds 0-2)\n",
           "| condition | tasks | 3/3 success | 0/3 success | mixed (1/3 or 2/3) | mean within-task SD of success |",
           "|---|---|---|---|---|---|"]
    for c in conds:
        by = defaultdict(list)
        for r in recs:
            if r["condition"] == c:
                by[r["task_id"]].append(float(r["success"]))
        allp = sum(1 for v in by.values() if sum(v) == len(v))
        none = sum(1 for v in by.values() if sum(v) == 0)
        sd = statistics.fmean(statistics.pstdev(v) for v in by.values())
        md.append(f"| {c} | {len(by)} | {allp} | {none} | {len(by) - allp - none} | {sd:.3f} |")

    Path(a.out).write_text("\n".join(md) + "\n", encoding="utf-8")
    print(Path(a.out).read_text())


if __name__ == "__main__":
    main()
