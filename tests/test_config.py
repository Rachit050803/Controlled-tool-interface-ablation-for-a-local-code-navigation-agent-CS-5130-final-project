import json
import tempfile
import unittest
from pathlib import Path

from ifablate.config import BASELINE, CONDITIONS, FACTOR_FIELDS, get_conditions, load_c6


class TestConditions(unittest.TestCase):
    def test_each_single_factor_condition_changes_exactly_one_factor(self):
        base = BASELINE.to_dict()
        for cid, cfg in CONDITIONS.items():
            changed = [k for k, v in cfg.to_dict().items() if k != "name" and v != base[k]]
            if cid == "C0":
                self.assertEqual(changed, [])
            else:
                self.assertEqual(len(changed), 1, f"{cid} changes {changed}")
                self.assertIn(changed[0], FACTOR_FIELDS)

    def test_only_factor_fields_exist(self):
        self.assertEqual(set(BASELINE.to_dict()) - {"name"}, set(FACTOR_FIELDS))

    def test_c6_requires_file_and_rejects_unknown_keys(self):
        with self.assertRaises(ValueError):
            get_conditions(["C6"])
        d = Path(tempfile.mkdtemp())
        (d / "bad.json").write_text(json.dumps({"window": 30, "temperature": 0}))
        with self.assertRaises(ValueError):
            load_c6(d / "bad.json")
        (d / "c6.json").write_text(json.dumps({"window": 30, "line_numbers": True}))
        c6 = get_conditions(["C6"], d / "c6.json")["C6"]
        self.assertEqual((c6.window, c6.line_numbers, c6.structured_errors), (30, True, False))

    def test_unknown_condition(self):
        with self.assertRaises(ValueError):
            get_conditions(["C9"])
