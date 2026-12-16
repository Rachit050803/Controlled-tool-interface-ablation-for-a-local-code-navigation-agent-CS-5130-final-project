import json
import shutil
import tempfile
import unittest
from pathlib import Path

from ifablate.backends import ScriptedBackend, common_prefix_len
from ifablate.config import CONDITIONS, RunConfig
from ifablate.evaluation import (failure_category, holm, paired_comparison, select_c6, sign_flip_p,
                                 write_report)
from ifablate.runner import load_records, plan_grid, run_grid
from ifablate.tasks import load_tasks

from .helpers import TOY_TASKS, oracle_script


def quiet(_):
    pass


class TestRunner(unittest.TestCase):
    def setUp(self):
        self.out = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.out, ignore_errors=True)

    def _run(self, conds=("C0", "C1"), seeds=(0, 1), cfg=RunConfig(), limit=None):
        tasks = load_tasks(TOY_TASKS)
        return run_grid(tasks, {c: CONDITIONS[c] for c in conds}, list(seeds), ScriptedBackend(oracle_script),
                        cfg, TOY_TASKS.parent, self.out, TOY_TASKS, limit=limit, progress=quiet)

    def test_end_to_end_and_resume(self):
        self._run(limit=5)
        self.assertEqual(len(load_records(self.out / "results.jsonl")), 5)
        self._run()  # resumes: only the remaining 7 run
        recs = load_records(self.out / "results.jsonl")
        self.assertEqual(len(recs), 12)
        self.assertTrue(all(r["success"] for r in recs), [r for r in recs if not r["success"]])
        self.assertTrue((self.out / "events" / "C1").is_dir())
        report = write_report(self.out, n_boot=200).read_text()
        self.assertIn("C1 vs C0", report)
        self.assertIn("Performance vs. complexity", report)
        self.assertTrue((self.out / "report" / "complexity.csv").read_text().startswith("condition,feature"))

    def test_refuses_to_mix_settings(self):
        self._run(limit=1)
        with self.assertRaises(ValueError):
            self._run(cfg=RunConfig(max_steps=5))

    def test_plan_is_shuffled_but_complete_and_deterministic(self):
        tasks = load_tasks(TOY_TASKS)
        a = plan_grid(tasks, ["C0", "C1", "C2"], [0, 1, 2], order_seed=1)
        b = plan_grid(tasks, ["C0", "C1", "C2"], [0, 1, 2], order_seed=1)
        self.assertEqual([(t.id, c, s) for t, c, s in a], [(t.id, c, s) for t, c, s in b])
        self.assertEqual(len({(t.id, c, s) for t, c, s in a}), 27)


def recs(cond, successes, split="dev", task_type="locate"):
    return [{"task_id": f"t{i}", "condition": cond, "seed": 0, "success": s, "split": split,
             "task_type": task_type} for i, s in enumerate(successes)]


class TestEvaluation(unittest.TestCase):
    def test_paired_comparison_known_effect(self):
        r = recs("C0", [0] * 20) + recs("C1", [1] * 10 + [0] * 10)
        c = paired_comparison(r, "C1", "C0", n_boot=2000)
        self.assertAlmostEqual(c["diff"], 0.5)
        self.assertGreater(c["ci_lo"], 0.2)
        self.assertLess(c["p_perm"], 0.01)
        self.assertEqual((c["tasks_a_better"], c["ties"]), (10, 10))

    def test_null_effect(self):
        r = recs("C0", [1, 0] * 10) + recs("C1", [0, 1] * 10)
        c = paired_comparison(r, "C1", "C0", n_boot=2000)
        self.assertLess(c["ci_lo"], 0)
        self.assertGreater(c["ci_hi"], 0)
        self.assertGreater(c["p_perm"], 0.5)

    def test_sign_flip_and_holm(self):
        self.assertEqual(sign_flip_p([0.0] * 5, n_perm=100), 1.0)
        adj = holm({"a": 0.01, "b": 0.04, "c": 0.03})
        self.assertAlmostEqual(adj["a"], 0.03)
        self.assertAlmostEqual(adj["c"], 0.06)
        self.assertAlmostEqual(adj["b"], 0.06)

    def test_select_c6(self):
        r = recs("C0", [0, 0, 0, 0]) + recs("C1", [1, 0, 0, 0]) + recs("C2", [1, 1, 0, 0]) \
            + recs("C3", [0, 0, 0, 0]) + recs("C4", [1, 0, 0, 0]) + recs("C5", [0, 0, 0, 0])
        spec = select_c6(r)
        self.assertEqual((spec["window"], spec["line_numbers"], spec["structured_errors"], spec["search_page_size"]),
                         (30, False, True, None))
        with self.assertRaises(ValueError):
            select_c6(r + recs("C0", [1], split="test"))
        with self.assertRaises(ValueError):
            select_c6(recs("C0", [1]))

    def test_failure_category(self):
        self.assertIsNone(failure_category({"success": True}))
        self.assertEqual(failure_category({"success": False, "stop_reason": "submitted", "task_type": "trace"}),
                         "wrong_answer")
        self.assertEqual(failure_category({"success": False, "stop_reason": "step_limit", "task_type": "fix"}),
                         "tests_fail")
        self.assertEqual(failure_category({"success": False, "stop_reason": "submitted", "task_type": "fix",
                                           "broke_code": True}), "broke_tests")
        self.assertEqual(failure_category({"success": False, "stop_reason": "step_limit", "task_type": "locate",
                                           "repeated_calls": 5}), "loop_repeated_action")
        self.assertEqual(failure_category({"success": False, "stop_reason": "step_limit", "task_type": "locate",
                                           "repeated_calls": 0}), "step_limit")
        self.assertEqual(failure_category({"success": False, "stop_reason": "malformed_loop", "task_type": "trace"}),
                         "invalid_tool_call_format")

    def test_common_prefix(self):
        self.assertEqual(common_prefix_len([1, 2, 3], [1, 2, 4, 5]), 2)
        self.assertEqual(common_prefix_len([], [1]), 0)
