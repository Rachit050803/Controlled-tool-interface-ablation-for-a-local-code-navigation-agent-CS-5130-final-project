import json
import subprocess
import sys
import unittest

from ifablate.tasks import load_tasks, validate_paths

from .helpers import ROOT

TASKS = ROOT / "data" / "tasks.jsonl"


class TestTaskSuite(unittest.TestCase):
    def test_suite_shape(self):
        tasks = load_tasks(TASKS)
        self.assertEqual(validate_paths(tasks, TASKS.parent), [])
        counts = {}
        for t in tasks:
            counts[(t.split, t.type)] = counts.get((t.split, t.type), 0) + 1
        self.assertEqual(counts, {("dev", "locate"): 5, ("dev", "trace"): 5, ("dev", "fix"): 5,
                                  ("test", "locate"): 10, ("test", "trace"): 10, ("test", "fix"): 10})

    def test_built_files_match_specs_and_all_answers_verify(self):
        """Re-derives every answer and re-runs every fix check (about 20 s)."""
        out = subprocess.run([sys.executable, str(ROOT / "scripts" / "build_task_suite.py"), "--check"],
                             capture_output=True, text=True, timeout=600)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
