"""Build Phase 6 failure-analysis material from runs/test (tables, counts, quotes; no conclusions).

Usage (from repo root, venv active):
    python analysis/make_failure_material.py --runs runs/test --tasks data/tasks.jsonl --out analysis

Writes failure_sample.md, paired_flips.md, edge_cases.md, summary_tables.md.
All sampling uses random.Random(0). "Proposed label" values are rule-based suggestions
marked PROPOSED; they are not judgements.
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from ifablate.evaluation import failure_category  # noqa: E402
from ifablate.runner import load_records  # noqa: E402
import task_specs  # noqa: E402

SEED = 0
PAGE_SIZE = 20
LINE_PREFIX = re.compile(r"^\s*\d+\s*\|\s")          # C3/C6 view format: "  42 | text"
OTHER_PREFIX = re.compile(r"^\s*\d+[:\t]\s?\S")         # "42: text" / "42\ttext"


# ------------------------------------------------------------------ loading
def load_events(runs: Path, cond: str, task: str, seed: int) -> list[dict]:
    p = runs / "events" / cond / f"{task}__s{seed}.jsonl"
    with open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def calls(ev: list[dict]) -> list[dict]:
    return [e for e in ev if e["event"] == "tool_call"]


def obs_by_step(ev: list[dict]) -> dict[int, dict]:
    return {e["step"]: e for e in ev if e["event"] == "observation"}


def turns_by_step(ev: list[dict]) -> dict[int, dict]:
    return {e["step"]: e for e in ev if e["event"] == "model_turn"}


def short_call(c: dict, n: int = 40) -> str:
    a = c["arguments"] or {}
    order = ("pattern", "path", "answer") if c["name"] == "search" else ("path", "pattern", "answer")
    key = next((k for k in order if k in a), None)
    parts = []
    if key:
        parts.append(str(a[key])[:n])
    if c["name"] == "view" and "start_line" in a:
        parts.append(f"start_line={a['start_line']}")
    if c["name"] == "search" and "page" in a:
        parts.append(f"page={a['page']}")
    if c["name"] == "search" and key == "pattern" and "path" in a:
        parts.append(f"in {a['path']}")
    return f"{c['name']}({', '.join(parts)})"


def seq(ev: list[dict]) -> str:
    out, pe = [], {e["step"] for e in ev if e["event"] == "parse_error"}
    by = {c["step"]: c for c in calls(ev)}
    steps = sorted(set(by) | pe)
    for s in steps:
        out.append(f"{s}:{short_call(by[s])}" if s in by else f"{s}:<parse_error>")
    return " → ".join(out)


def q(text: str, n: int = 220) -> str:
    t = " ".join(str(text).split())
    return (t[:n] + " …") if len(t) > n else t


def md_cell(s: str) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ")


# ------------------------------------------------------------- task targets
def find_line(repo_dir: Path, file: str, anchor: str, occ=None):
    p = repo_dir / file
    if not p.exists():
        return None
    hits = [i for i, l in enumerate(p.read_text(encoding="utf-8").splitlines(), 1) if anchor in l]
    if not hits:
        return None
    return hits[(occ or 1) - 1] if occ else hits[0]


def targets(base: Path, tasks: dict) -> dict[str, tuple[str, int]]:
    """(file, line) where each task's answer lives, computed like build_task_suite.py."""
    out = {}
    for s in task_specs.LOCATE:
        out[s["id"]] = (s["file"], find_line(base / "repos" / s["repo"], s["file"], s["anchor"], s.get("occ")))
    for s in task_specs.TRACE:
        best = None
        for f, a, o in s["evidence"]:
            ln = find_line(base / "repos" / s["repo"], f, a, o)
            if ln is not None and (best is None or ln > best[1]):
                best = (f, ln)
        out[s["id"]] = best
    for s in task_specs.FIX:
        out[s["id"]] = (s["file"], find_line(base / "repos" / s["repo"], s["file"], s["old"]))
    return {k: v for k, v in out.items() if k in tasks}


# ------------------------------------------------------- evidence selection
def evidence(ev: list[dict], rec: dict, task: dict) -> list[str]:
    """1-3 short quoted excerpts from the event log, chosen by fixed rules."""
    turns, obs = turns_by_step(ev), obs_by_step(ev)
    out = []
    pe = [e for e in ev if e["event"] == "parse_error"]
    ov = [e for e in ev if e["event"] == "context_overflow"]
    err = [o for o in obs.values() if o["is_error"]]
    sub = [c for c in calls(ev) if c["name"] == "submit"]
    if sub:
        s = sub[-1]["step"]
        out.append(f"[step {s}] model: \"{q(turns[s]['text'], 260)}\"")
        if task["type"] != "fix":
            out.append(f"submitted `{q(sub[-1]['arguments'].get('answer', ''), 80)}`; accepted {task.get('accept')}")
    if err:
        o = err[0]
        tail = " ".join(l.strip() for l in o["text"].strip().splitlines()[-2:])
        out.append(f"[step {o['step']}] first error observation (last lines): \"{q(tail, 200)}\"")
    if pe and len(out) < 3:
        s = pe[-1]["step"]
        t = turns.get(s, {})
        out.append(f"[step {s}] parse error ({pe[-1]['reason']}; {t.get('completion_tokens')} tokens), "
                   f"turn ends: \"…{q(t.get('text', '')[-200:], 200)}\"")
    if ov and len(out) < 3:
        out.append(f"[step {ov[0]['step']}] context_overflow: prompt {ov[0]['prompt_tokens']} > {ov[0]['limit']}")
    if not sub and len(out) < 3 and turns:
        s = max(turns)
        out.append(f"[step {s}] last model turn: \"{q(turns[s]['text'], 220)}\"")
    if rec["task_type"] == "fix" and len(out) < 3:
        out.append(f"grade: {q(rec.get('grade_detail', ''), 120)}")
    return out[:3]


def proposed_label(ev: list[dict], rec: dict, task: dict) -> str:
    """Rule-based PROPOSED label. Rules are listed in the output file."""
    cs = calls(ev)
    names = [c["name"] for c in cs]
    obs = obs_by_step(ev)
    edits = [c for c in cs if c["name"] == "edit"]
    failed_edits = [c for c in edits if obs.get(c["step"], {}).get("is_error")]
    pe = [e for e in ev if e["event"] == "parse_error"]
    turns = turns_by_step(ev)
    if task["type"] != "fix" and edits:
        return f"edited code on a {task['type']} task ({len(edits)} edits)"
    if "run" in names or any(c["name"] not in ("list_dir", "view", "search", "edit", "run_tests", "submit")
                             for c in cs):
        bad = sorted({c["name"] for c in cs if c["name"] not in
                      ("list_dir", "view", "search", "edit", "run_tests", "submit")})
        return f"called nonexistent tool(s) {bad}"
    if len(failed_edits) >= 3:
        return f"repeated failed edits ({len(failed_edits)} of {len(edits)})"
    if len(pe) >= 2 and all(turns.get(e["step"], {}).get("completion_tokens") == 1024 for e in pe):
        return f"turns cut at 1,024-token cap ({len(pe)})"
    if rec.get("stop_reason") == "context_overflow":
        return "context filled by repeated views/edits"
    if task["type"] == "locate" and rec.get("answer"):
        acc = task["accept"][0]
        f_acc = acc.split(":")[0]
        if rec["answer"].split(":")[0] == f_acc:
            return "right file, wrong line number"
        return "wrong file"
    if task["type"] == "trace" and rec.get("answer") is not None:
        return "submitted wrong value"
    if task["type"] == "fix" and rec.get("stop_reason") == "submitted":
        return "submitted fix that fails hidden tests"
    if rec.get("stop_reason") == "step_limit":
        return "ran out of steps without submitting"
    return "unclear from rules"


# ---------------------------------------------------------- 1. failure sample
def failure_sample(runs, recs, tasks, conds) -> str:
    rng = random.Random(SEED)
    rows, details = [], []
    n = 0
    for cond in conds:
        fails = [r for r in recs if r["condition"] == cond and not r["success"]]
        fails.sort(key=lambda r: (r["task_id"], r["seed"]))
        rng.shuffle(fails)
        chosen, cats, types = [], set(), set()
        while len(chosen) < 4 and len(chosen) < len(fails):
            best = max((r for r in fails if r not in chosen),
                       key=lambda r: (2 * (failure_category(r) not in cats) + (r["task_type"] not in types),
                                      -fails.index(r)))
            chosen.append(best)
            cats.add(failure_category(best))
            types.add(best["task_type"])
        for r in chosen:
            n += 1
            ev = load_events(runs, cond, r["task_id"], r["seed"])
            t = tasks[r["task_id"]]
            lab = proposed_label(ev, r, t)
            rows.append(f"| {n} | {r['task_id']} | {cond} | {r['seed']} | {failure_category(r)} | {r['task_type']} | "
                        f"{r['steps']} | PROPOSED: {md_cell(lab)} |  |")
            details.append(f"### {n}. {r['task_id']} · {cond} · seed {r['seed']}\n\n"
                           f"- automatic category: `{failure_category(r)}`; stop reason `{r['stop_reason']}`; "
                           f"steps {r['steps']}\n- task: {q(t['prompt'], 200)}\n"
                           f"- tool calls: {seq(ev)}\n- evidence:\n"
                           + "\n".join(f"  - {md_cell(x)}" for x in evidence(ev, r, t))
                           + f"\n- proposed label: **PROPOSED:** {lab}\n- our label: \n")
        if len(chosen) < 4:
            details.append(f"_{cond}: only {len(fails)} failed episode(s) available._\n")
    hdr = ("# Failure sample (stratified, random.Random(0))\n\n"
           f"Source: `{runs}`. {n} failed episodes, up to 4 per condition, chosen to spread across automatic "
           "failure categories first, then task types. Quotes are excerpts selected by fixed rules "
           "(submit turn, first error observation, last parse error, overflow event, last turn).\n\n"
           "Proposed-label rules (first that applies): edits on a non-fix task → nonexistent tool called → "
           "≥3 failed edits → ≥2 parse errors, all at the 1,024-token cap → context overflow → locate: right file "
           "wrong line / wrong file → trace: wrong value → fix: submitted but hidden tests fail → step limit.\n\n"
           "| # | task | condition | seed | automatic category | type | steps | proposed label | our label |\n"
           "|---|---|---|---|---|---|---|---|---|\n")
    return hdr + "\n".join(rows) + "\n\n## Details\n\n" + "\n".join(details), n


# ----------------------------------------------------------- 2. paired flips
def divergence(ev_a, ev_b) -> str:
    ca, cb = calls(ev_a), calls(ev_b)
    oa, ob = obs_by_step(ev_a), obs_by_step(ev_b)
    first_obs = next((s for s in sorted(set(oa) & set(ob)) if oa[s]["text"] != ob[s]["text"]), None)
    k = 0
    while k < min(len(ca), len(cb)) and ca[k]["name"] == cb[k]["name"] and ca[k]["arguments"] == cb[k]["arguments"]:
        k += 1
    if k < min(len(ca), len(cb)):
        call_div = (f"first different tool call at step {ca[k]['step']} (C0) / {cb[k]['step']} (variant): "
                    f"C0 `{short_call(ca[k], 60)}` vs variant `{short_call(cb[k], 60)}`")
    else:
        call_div = f"tool calls identical for the first {k} calls; one run ended earlier"
    obs_div = (f"first different observation at step {first_obs}" if first_obs else "no observation differs in shared steps")
    return f"{obs_div}; {call_div}"


def paired_flips(runs, recs, conds) -> str:
    rng = random.Random(SEED)
    idx = {(r["task_id"], r["condition"], r["seed"]): r for r in recs}
    out = ["# Paired flips vs C0 (same task, same seed)\n",
           f"Source: `{runs}`. A pair is counted only when both episodes exist without harness error.\n",
           "| condition | pairs | C0 fail → variant success | C0 success → variant fail | both succeed | both fail |",
           "|---|---|---|---|---|---|"]
    examples = []
    for v in conds:
        if v == "C0":
            continue
        win, loss, both_s, both_f = [], [], 0, 0
        for (t, c, s), r in sorted(idx.items()):
            if c != v or (t, "C0", s) not in idx:
                continue
            b = idx[(t, "C0", s)]
            if not b["success"] and r["success"]:
                win.append((t, s))
            elif b["success"] and not r["success"]:
                loss.append((t, s))
            elif b["success"]:
                both_s += 1
            else:
                both_f += 1
        out.append(f"| {v} | {len(win) + len(loss) + both_s + both_f} | {len(win)} | {len(loss)} | {both_s} | {both_f} |")
        for label, lst in ((f"C0 fail → {v} success", win), (f"C0 success → {v} fail", loss)):
            pick = rng.sample(lst, min(2, len(lst)))
            examples.append(f"\n### {label} ({len(lst)} pairs)\n")
            if not pick:
                examples.append("_none_\n")
            for t, s in pick:
                e0, ev = load_events(runs, "C0", t, s), load_events(runs, v, t, s)
                r0, rv = idx[(t, "C0", s)], idx[(t, v, s)]
                examples.append(
                    f"**{t}, seed {s}**\n\n- {divergence(e0, ev)}\n"
                    f"- C0 ({r0['stop_reason']}, {r0['steps']} steps, answer `{q(r0.get('answer') or '', 60)}`): {seq(e0)}\n"
                    f"- {v} ({rv['stop_reason']}, {rv['steps']} steps, answer `{q(rv.get('answer') or '', 60)}`): {seq(ev)}\n")
    by_type = ["\n## Flips by task type\n", "| condition | type | C0 fail → variant success | C0 success → variant fail |",
               "|---|---|---|---|"]
    for v in conds:
        if v == "C0":
            continue
        cnt = Counter()
        for (t, c, s), r in idx.items():
            if c == v and (t, "C0", s) in idx:
                b = idx[(t, "C0", s)]
                if b["success"] != r["success"]:
                    cnt[(r["task_type"], "win" if r["success"] else "loss")] += 1
        for ty in ("locate", "trace", "fix"):
            by_type.append(f"| {v} | {ty} | {cnt[(ty, 'win')]} | {cnt[(ty, 'loss')]} |")
    return ("\n".join(out) + "\n" + "\n".join(by_type) + "\n\n## Examples (2 per direction, random.Random(0))\n"
            "Divergence: first step where the observation text differs, and the first tool call that differs.\n"
            + "\n".join(examples))


# ------------------------------------------------------------- 3. edge cases
def edge_cases(runs, recs, tasks, conds, tgt, base) -> str:
    out = [f"# Edge cases ({runs})\n", "Counts and examples only. Harness-error episodes excluded.\n"]
    ep = {c: [r for r in recs if r["condition"] == c] for c in conds}

    # a. context overflows
    out += ["## Context overflows\n", "| condition | episodes | overflows |", "|---|---|---|"]
    out += [f"| {c} | {len(ep[c])} | {sum(r['stop_reason'] == 'context_overflow' for r in ep[c])} |" for c in conds]
    out.append("\n| task | condition | seed | step | prompt tokens | files viewed (times; start_lines) |\n|---|---|---|---|---|---|")
    for r in sorted((r for r in recs if r["stop_reason"] == "context_overflow"),
                    key=lambda r: (r["condition"], r["task_id"], r["seed"])):
        ev = load_events(runs, r["condition"], r["task_id"], r["seed"])
        o = next(e for e in ev if e["event"] == "context_overflow")
        views = defaultdict(list)
        for c in calls(ev):
            if c["name"] == "view":
                views[c["arguments"].get("path")].append(str(c["arguments"].get("start_line", 1)))
        vs = "; ".join(f"{p} ×{len(v)} ({','.join(v)})" for p, v in views.items())
        out.append(f"| {r['task_id']} | {r['condition']} | {r['seed']} | {o['step']} | {o['prompt_tokens']} | {md_cell(vs)} |")

    # b. timeouts
    out += ["\n## Timeouts (15-minute episode limit)\n", "| condition | timeouts |", "|---|---|"]
    out += [f"| {c} | {sum(r['stop_reason'] == 'timeout' for r in ep[c])} |" for c in conds]
    for r in (r for r in recs if r["stop_reason"] == "timeout"):
        out.append(f"- {r['task_id']} · {r['condition']} · seed {r['seed']}: {r['steps']} steps, wall {r['wall_seconds']} s")

    # c. edits with line-number prefixes
    out += ["\n## Edit calls whose old_text contains line-number prefixes\n",
            "`N | ` = the C3/C6 view format; `N:`/`N<tab>` = other numeric prefixes. "
            "An edit is counted if any line of old_text starts with such a prefix.\n",
            "| condition | line numbers shown | edit calls | failed edits | old_text with `N \\| ` prefix | of those, failed | other numeric prefix |",
            "|---|---|---|---|---|---|---|"]
    ex_prefix = []
    meta = json.loads((runs / "run_meta.json").read_text())["conditions"]
    for c in conds:
        tot = fail = pre = pre_fail = other = 0
        for r in ep[c]:
            ev = load_events(runs, c, r["task_id"], r["seed"])
            obs = obs_by_step(ev)
            for e in calls(ev):
                if e["name"] != "edit":
                    continue
                tot += 1
                failed = obs.get(e["step"], {}).get("is_error", False)
                fail += failed
                lines = str(e["arguments"].get("old_text", "")).splitlines()
                if any(LINE_PREFIX.match(l) for l in lines):
                    pre += 1
                    pre_fail += failed
                    if len(ex_prefix) < 6:
                        ex_prefix.append(f"- {r['task_id']} · {c} · seed {r['seed']} · step {e['step']}: old_text "
                                         f"\"{q(e['arguments'].get('old_text', ''), 120)}\" → "
                                         f"\"{q(obs.get(e['step'], {}).get('text', ''), 140)}\"")
                elif any(OTHER_PREFIX.match(l) for l in lines):
                    other += 1
        out.append(f"| {c} | {meta.get(c, {}).get('line_numbers')} | {tot} | {fail} | {pre} | {pre_fail} | {other} |")
    out += ["\nExamples:\n"] + (ex_prefix or ["_none_"])

    # d. repeated identical tool calls
    out += ["\n## Repeated identical tool calls (same name and arguments as the previous call)\n",
            "| condition | episodes | episodes with ≥1 repeat | total repeats | episodes with ≥3 repeats |",
            "|---|---|---|---|---|"]
    for c in conds:
        rc = [r.get("repeated_calls", 0) for r in ep[c]]
        out.append(f"| {c} | {len(rc)} | {sum(x > 0 for x in rc)} | {sum(rc)} | {sum(x >= 3 for x in rc)} |")
    top = sorted(recs, key=lambda r: (-r.get("repeated_calls", 0), r["condition"], r["task_id"], r["seed"]))[:6]
    out.append("\nEpisodes with the most repeats:\n")
    for r in top:
        if not r.get("repeated_calls"):
            break
        ev = load_events(runs, r["condition"], r["task_id"], r["seed"])
        cs = calls(ev)
        reps = Counter(short_call(b, 50) for a, b in zip(cs, cs[1:])
                       if a["name"] == b["name"] and a["arguments"] == b["arguments"])
        out.append(f"- {r['task_id']} · {r['condition']} · seed {r['seed']}: {r['repeated_calls']} repeats; "
                   f"{'success' if r['success'] else 'fail'}; repeated: "
                   + ", ".join(f"`{k}` ×{v}" for k, v in reps.most_common(3)))

    # e. paginated searches where the target was on a later page
    paged = [c for c in conds if meta.get(c, {}).get("search_page_size")]
    out += ["\n## Paginated searches: answer on a later page, page never requested\n",
            f"Conditions with paginated search: {', '.join(paged) or 'none'}. For each search call with more than "
            f"one page, the match list is recomputed on the task's starting repository and checked for the task's "
            f"target line (locate: anchor line; trace: evidence line; fix: mutated line). A case counts when the "
            f"target is on page k > 1 and the agent never searched the same pattern and path with page ≥ k. "
            f"Recomputed match counts that differ from the logged count (e.g. after the agent edited files) are "
            f"flagged and excluded.\n"]
    rows, n_multi, n_target_later, n_never, n_mismatch = [], 0, 0, 0, 0
    for c in paged:
        size = meta[c]["search_page_size"]
        for r in ep[c]:
            ev = load_events(runs, c, r["task_id"], r["seed"])
            obs = obs_by_step(ev)
            cs = calls(ev)
            t = tasks[r["task_id"]]
            tf, tl = tgt.get(r["task_id"]) or (None, None)
            pages_req = defaultdict(set)
            for e in cs:
                if e["name"] == "search":
                    a = e["arguments"]
                    pages_req[(a.get("pattern"), a.get("path", "."))].add(int(a.get("page", 1) or 1))
            seen = set()
            for e in cs:
                if e["name"] != "search":
                    continue
                a = e["arguments"]
                key = (a.get("pattern"), a.get("path", "."))
                m = obs.get(e["step"], {}).get("meta") or {}
                nm = m.get("n_matches", 0)
                if nm <= size or key in seen:
                    continue
                seen.add(key)
                n_multi += 1
                try:
                    from ifablate.interface import Renderer
                    from ifablate.config import CONDITIONS
                    from ifablate.tools import Workspace
                    ws = Workspace(base / t["repo"], Renderer(CONDITIONS["C0"]))
                    o = ws.search(a.get("pattern"), a.get("path", "."))
                    lines = o.text.splitlines() if o.text != "No matches found." else []
                except Exception:
                    lines = []
                if len(lines) != nm:
                    n_mismatch += 1
                    continue
                pos = next((i for i, l in enumerate(lines) if tf and l.startswith(f"{tf}:{tl}:")), None)
                if pos is None or pos < size:
                    continue
                k = pos // size + 1
                n_target_later += 1
                never = max(pages_req[key]) < k
                n_never += never
                if never:
                    rows.append(f"| {r['task_id']} | {c} | {r['seed']} | {e['step']} | `{md_cell(q(a.get('pattern'), 40))}` "
                                f"| {nm} | {k} | {sorted(pages_req[key])} | {'success' if r['success'] else 'fail'} |")
    out.append(f"- searches with more than one page (first occurrence per pattern/path per episode): {n_multi}\n"
               f"- excluded because the recomputed count differed from the log: {n_mismatch}\n"
               f"- target line on a later page: {n_target_later}\n"
               f"- of those, the needed page was never requested: {n_never}\n")
    out += ["| task | condition | seed | step | pattern | matches | target on page | pages requested | episode |",
            "|---|---|---|---|---|---|---|---|---|"] + (rows or ["| _none_ | | | | | | | | |"])
    return "\n".join(out) + "\n"


def summary_tables(runs) -> str:
    rep = runs / "report"
    return (f"# Summary tables (copied verbatim from {runs}/report)\n\n## summary.md\n\n"
            + (rep / "summary.md").read_text(encoding="utf-8")
            + "\n\n## complexity.csv\n\n```csv\n" + (rep / "complexity.csv").read_text(encoding="utf-8") + "```\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default="runs/test")
    ap.add_argument("--tasks", default="data/tasks.jsonl")
    ap.add_argument("--out", default="analysis")
    a = ap.parse_args()
    runs, out, base = Path(a.runs), Path(a.out), Path(a.tasks).parent
    tasks = {json.loads(l)["id"]: json.loads(l) for l in open(a.tasks, encoding="utf-8") if l.strip()}
    recs = [r for r in load_records(runs / "results.jsonl") if not r.get("harness_error")]
    conds = sorted({r["condition"] for r in recs})
    tgt = targets(base, tasks)
    fs, n = failure_sample(runs, recs, tasks, conds)
    (out / "failure_sample.md").write_text(fs, encoding="utf-8")
    (out / "paired_flips.md").write_text(paired_flips(runs, recs, conds), encoding="utf-8")
    (out / "edge_cases.md").write_text(edge_cases(runs, recs, tasks, conds, tgt, base), encoding="utf-8")
    (out / "summary_tables.md").write_text(summary_tables(runs), encoding="utf-8")
    print(f"failure_sample: {n} episodes; conditions {conds}; records {len(recs)}")


if __name__ == "__main__":
    main()
