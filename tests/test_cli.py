"""Command-line tests: argument parsing and the validate / run / select-c6 / evaluate commands.

The model backend is replaced by the scripted oracle, so no model is loaded."""
import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ifablate import cli
from ifablate.backends import ScriptedBackend
from ifablate.config import RunConfig
from ifablate.runner import load_records

from .helpers import TOY_TASKS, oracle_script


def run_cli(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = cli.main(list(argv))
    return code, out.getvalue()


class TestParser(unittest.TestCase):
    def test_defaults_match_run_config(self):
        a = cli.build_parser().parse_args(["run", "--tasks", "t.jsonl", "--split", "test", "--out", "o",
                                           "--model", "m"])
        self.assertEqual(a.max_steps, RunConfig.max_steps)
        self.assertEqual(a.temperature, RunConfig.temperature)
        self.assertEqual(a.top_p, RunConfig.top_p)
        self.assertEqual(a.max_new_tokens, RunConfig.max_new_tokens)
        self.assertEqual(a.seeds, "0,1,2")
        self.assertFalse(a.thinking)
        self.assertEqual(cli._run_cfg(a), RunConfig(max_steps=a.max_steps, max_new_tokens=a.max_new_tokens,
                                                    temperature=a.temperature, top_p=a.top_p))

    def test_required_arguments_and_choices(self):
        p = cli.build_parser()
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                p.parse_args(["run", "--tasks", "t.jsonl", "--out", "o", "--model", "m"])  # no --split
            with self.assertRaises(SystemExit):
                p.parse_args(["run", "--tasks", "t.jsonl", "--split", "train", "--out", "o", "--model", "m"])
            with self.assertRaises(SystemExit):
                p.parse_args(["smoke", "--tasks", "t", "--task-id", "x", "--condition", "C9", "--model", "m"])
            with self.assertRaises(SystemExit):
                p.parse_args([])


class TestCommands(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_validate_ok(self):
        code, out = run_cli("validate", "--tasks", str(TOY_TASKS))
        self.assertEqual(code, 0)
        self.assertIn("3 tasks", out)
        self.assertNotIn("PROBLEM", out)

    def test_validate_reports_missing_repo(self):
        lines = TOY_TASKS.read_text().splitlines()
        bad = json.loads(lines[0])
        bad["repo"] = "repos/does_not_exist"
        tasks = self.tmp / "tasks.jsonl"
        tasks.write_text("\n".join([json.dumps(bad)] + lines[1:]) + "\n")
        for d in ("repos", "hidden"):
            src = TOY_TASKS.parent / d
            if src.exists():
                shutil.copytree(src, self.tmp / d)
        code, out = run_cli("validate", "--tasks", str(tasks))
        self.assertEqual(code, 1)
        self.assertIn("PROBLEM", out)

    def test_run_select_c6_evaluate(self):
        out = self.tmp / "dev"
        with mock.patch.object(cli, "_backend", lambda args: ScriptedBackend(oracle_script)):
            code, _ = run_cli("run", "--tasks", str(TOY_TASKS), "--split", "dev",
                              "--conditions", "C0,C1,C2,C3,C4,C5", "--seeds", "0",
                              "--out", str(out), "--model", "unused")
        self.assertEqual(code, 0)
        recs = load_records(out / "results.jsonl")
        self.assertEqual(len(recs), 3 * 6)
        self.assertTrue(all(r["success"] for r in recs))

        c6 = self.tmp / "c6.json"
        code, printed = run_cli("select-c6", "--runs", str(out), "--out", str(c6))
        self.assertEqual(code, 0)
        spec = json.loads(c6.read_text())
        self.assertEqual(json.loads(printed), spec)
        self.assertLessEqual({"window", "line_numbers", "structured_errors", "search_page_size"}, set(spec))

        code, printed = run_cli("evaluate", "--runs", str(out), "--n-boot", "200")
        self.assertEqual(code, 0)
        self.assertIn("C1 vs C0", printed)
        self.assertTrue((out / "report" / "summary.md").exists())

    def test_run_task_subset(self):
        out = self.tmp / "sub"
        with mock.patch.object(cli, "_backend", lambda args: ScriptedBackend(oracle_script)):
            code, _ = run_cli("run", "--tasks", str(TOY_TASKS), "--split", "dev", "--conditions", "C0",
                              "--seeds", "0,1", "--task-ids", "dev-locate-01", "--out", str(out),
                              "--model", "unused")
        self.assertEqual(code, 0)
        recs = load_records(out / "results.jsonl")
        self.assertEqual(sorted((r["task_id"], r["seed"]) for r in recs),
                         [("dev-locate-01", 0), ("dev-locate-01", 1)])


if __name__ == "__main__":
    unittest.main()
