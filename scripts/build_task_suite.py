"""Build and verify the task suite in data/ from scripts/task_specs.py.

  python scripts/build_task_suite.py            # build data/tasks.jsonl, fix repos, hidden tests
  python scripts/build_task_suite.py --check    # verify only; fail if data/ is out of date

Every answer is computed or checked, never typed by hand:
  - locate answers come from literal anchors, so line numbers are exact;
  - trace answers are checked by running code against the clean repo;
  - fix tasks: visible and hidden tests must pass on the clean repo and fail on the buggy copy.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from ifablate.grading import normalize_value  # noqa: E402
from task_specs import FIX, LOCATE, TRACE, UNITTEST, UNITTEST_HIDDEN  # noqa: E402

DATA = ROOT / "data"
REPOS = DATA / "repos"
MANY_HITS = 20  # more than one page of paginated search (C5)


def run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=120,
                          env={"PYTHONDONTWRITEBYTECODE": "1", "PATH": "/usr/bin:/bin", "PYTHONWARNINGS": "ignore"})


def find_line(repo: str, file: str, anchor: str, occ: int | None = None) -> int:
    lines = (REPOS / repo / file).read_text(encoding="utf-8").splitlines()
    hits = [i for i, line in enumerate(lines, 1) if anchor in line]
    if occ is None:
        if len(hits) != 1:
            raise ValueError(f"{repo}/{file}: anchor {anchor!r} matches {len(hits)} lines; set occ")
        return hits[0]
    if len(hits) < occ:
        raise ValueError(f"{repo}/{file}: anchor {anchor!r} has only {len(hits)} matches")
    return hits[occ - 1]


def search_hits(repo: str, term: str) -> int:
    rx = re.compile(re.escape(term))
    return sum(1 for f in (REPOS / repo).rglob("*.py") for line in f.read_text(encoding="utf-8").splitlines()
               if rx.search(line))


def tags_for(repo: str, line: int, key: str) -> list[str]:
    tags = []
    if line > 30:
        tags.append("beyond_30_lines")
    if line > 100:
        tags.append("beyond_100_lines")
    if search_hits(repo, key) > MANY_HITS:
        tags.append("many_search_hits")
    return tags


def write_tests(dest: Path, code: str, name: str) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "__init__.py").write_text("")
    (dest / name).write_text(code)


def build_locate(spec: dict) -> dict:
    line = find_line(spec["repo"], spec["file"], spec["anchor"], spec.get("occ"))
    lo, hi = line + spec.get("lo", 0), line + spec.get("hi", 0)
    accept = f"{spec['file']}:{lo}" if lo == hi else f"{spec['file']}:{lo}-{hi}"
    return {"id": spec["id"], "split": spec["split"], "type": "locate", "repo": f"repos/{spec['repo']}",
            "prompt": spec["prompt"], "accept": [accept], "tags": tags_for(spec["repo"], line, spec["key"])}


def build_trace(spec: dict) -> dict:
    out = run([sys.executable, "-c", spec["check"]], REPOS / spec["repo"])
    got = out.stdout.strip().splitlines()[-1] if out.stdout.strip() else f"<no output> {out.stderr[-300:]}"
    if normalize_value(got) != normalize_value(spec["accept"][0]):
        raise ValueError(f"{spec['id']}: expected {spec['accept'][0]!r}, code says {got!r}")
    line = max(find_line(spec["repo"], f, a, o) for f, a, o in spec["evidence"])
    return {"id": spec["id"], "split": spec["split"], "type": "trace", "repo": f"repos/{spec['repo']}",
            "prompt": spec["prompt"], "accept": spec["accept"], "tags": tags_for(spec["repo"], line, spec["key"])}


def _tests_pass(repo_dir: Path, cmd: list[str]) -> tuple[bool, str]:
    out = run([sys.executable if x == "{python}" else x for x in cmd], repo_dir)
    return out.returncode == 0, (out.stdout + out.stderr)[-400:]


def build_fix(spec: dict, write: bool) -> dict:
    tid, repo = spec["id"], spec["repo"]
    src = (REPOS / repo / spec["file"]).read_text(encoding="utf-8")
    if src.count(spec["old"]) != 1:
        raise ValueError(f"{tid}: 'old' occurs {src.count(spec['old'])} times in {spec['file']}")
    line = find_line(repo, spec["file"], spec["old"])
    test_name = "test_regression.py"

    with tempfile.TemporaryDirectory() as tmp:
        clean, buggy = Path(tmp) / "clean", Path(tmp) / "buggy"
        shutil.copytree(REPOS / repo, clean)
        write_tests(clean / "tests", spec["visible"], test_name)
        write_tests(clean / "tests_hidden", spec["hidden"], test_name)
        for label, cmd in (("visible", UNITTEST), ("hidden", UNITTEST_HIDDEN)):
            ok, log = _tests_pass(clean, cmd)
            if not ok:
                raise ValueError(f"{tid}: {label} tests fail on the CLEAN repo:\n{log}")
        shutil.copytree(REPOS / repo, buggy)
        (buggy / spec["file"]).write_text(src.replace(spec["old"], spec["new"]), encoding="utf-8")
        write_tests(buggy / "tests", spec["visible"], test_name)
        shutil.copytree(clean / "tests_hidden", buggy / "tests_hidden")
        for label, cmd in (("visible", UNITTEST), ("hidden", UNITTEST_HIDDEN)):
            ok, _ = _tests_pass(buggy, cmd)
            if ok:
                raise ValueError(f"{tid}: {label} tests PASS on the buggy repo, so they cannot detect the bug")
        if write:
            dest = REPOS / "fix" / tid
            shutil.rmtree(dest, ignore_errors=True)
            shutil.copytree(buggy, dest, ignore=shutil.ignore_patterns("tests_hidden", "__pycache__"))
            hdest = DATA / "hidden" / tid
            shutil.rmtree(hdest, ignore_errors=True)
            shutil.copytree(clean / "tests_hidden", hdest / "tests_hidden")

    return {"id": tid, "split": spec["split"], "type": "fix", "repo": f"repos/fix/{tid}", "prompt": spec["prompt"],
            "visible_test_cmd": UNITTEST, "hidden_test_cmd": UNITTEST_HIDDEN, "hidden_tests": f"hidden/{tid}",
            "tags": tags_for(repo, line, spec["key"])}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="verify without writing; fail if tasks.jsonl differs")
    args = ap.parse_args()

    tasks = [build_locate(s) for s in LOCATE] + [build_trace(s) for s in TRACE] \
        + [build_fix(s, write=not args.check) for s in FIX]
    ids = [t["id"] for t in tasks]
    assert len(ids) == len(set(ids)), "duplicate ids"
    order = {"dev": 0, "test": 1}
    tasks.sort(key=lambda t: (order[t["split"]], t["id"]))
    text = "".join(json.dumps(t, ensure_ascii=False) + "\n" for t in tasks)

    if args.check:
        current = (DATA / "tasks.jsonl").read_text(encoding="utf-8") if (DATA / "tasks.jsonl").exists() else ""
        if current != text:
            print("data/tasks.jsonl is out of date; run without --check")
            return 1
    else:
        (DATA / "tasks.jsonl").write_text(text, encoding="utf-8")

    counts: dict = {}
    for t in tasks:
        counts[(t["split"], t["type"])] = counts.get((t["split"], t["type"]), 0) + 1
        for g in t["tags"]:
            counts[(t["split"], g)] = counts.get((t["split"], g), 0) + 1
    print(f"OK: {len(tasks)} tasks verified")
    for k in sorted(counts):
        print(f"  {k[0]:5s} {k[1]:18s} {counts[k]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
