"""Hypothesis wording (reframed, non-directional) and the result-label rule in analysis/hypotheses.py."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "analysis"))

import hypotheses as H  # noqa: E402

EXPECTED = {
    "H1": "Window size (whole file, 100 lines, 30 lines; C0, C1, C2) changes success rate and the number of turns used.",
    "H2": "Line numbers (C3 vs C0) change success rate on fix tasks.",
    "H3": "Structured errors (C4 vs C0) change the rate of invalid or repeated tool calls per episode.",
    "H4": "Paginated search (C5 vs C0) changes success rate on locate and trace tasks.",
    "H5": "The combined condition (C6) differs in success rate from C0 and from every single-change condition.",
}
DIRECTIONAL = ("improve", "better", "worse", "help", "beat", "fewer", "more than", "increase", "decrease")


class TestWording(unittest.TestCase):
    def test_new_wording_exact(self):
        self.assertEqual(H.HYPOTHESES, EXPECTED)

    def test_new_wording_has_no_direction(self):
        for hid, text in H.HYPOTHESES.items():
            for w in DIRECTIONAL:
                self.assertNotIn(w, text.lower(), f"{hid} contains directional word {w!r}")

    def test_original_wording_kept_for_comparison(self):
        self.assertEqual(set(H.ORIGINAL_WORDING), set(EXPECTED))
        self.assertIn("works better than showing whole files", H.ORIGINAL_WORDING["H1"])
        self.assertEqual(H.ORIGINAL_WORDING["H2"], "line numbers help on fix tasks.")

    def test_old_labels_not_used(self):
        self.assertEqual((H.CHANGE, H.NO_CHANGE), ("Change detected", "No change detected"))


class TestLabelRule(unittest.TestCase):
    """Change detected only if Holm-adjusted two-sided p < 0.05 AND the 95% CI excludes zero."""

    def test_both_conditions_met(self):
        self.assertEqual(H.result_label(0.01, 0.05, 0.30, 0.17), H.CHANGE)

    def test_non_directional(self):
        self.assertEqual(H.result_label(0.01, -0.30, -0.05, -0.17), H.CHANGE)

    def test_ci_includes_zero(self):
        self.assertEqual(H.result_label(0.01, -0.02, 0.30, 0.14), H.NO_CHANGE)

    def test_ci_ending_at_zero_does_not_exclude_it(self):
        self.assertEqual(H.result_label(0.01, -0.167, 0.0, -0.067), H.NO_CHANGE)

    def test_p_not_below_alpha(self):
        self.assertEqual(H.result_label(0.05, 0.05, 0.30, 0.17), H.NO_CHANGE)
        self.assertEqual(H.result_label(0.356, -0.233, -0.022, -0.122), H.NO_CHANGE)  # C2 vs C0

    def test_min_effect_off_by_default(self):
        self.assertIsNone(H.MIN_EFFECT)
        self.assertEqual(H.result_label(0.01, 0.01, 0.10, 0.05), H.CHANGE)

    def test_min_effect_when_set(self):
        self.assertEqual(H.result_label(0.01, 0.01, 0.10, 0.05, min_effect=0.15), H.NO_CHANGE)
        self.assertEqual(H.result_label(0.01, -0.40, -0.20, -0.30, min_effect=0.15), H.CHANGE)
        with self.assertRaises(ValueError):
            H.result_label(0.01, 0.01, 0.10, None, min_effect=0.15)

    def test_hypothesis_label(self):
        self.assertEqual(H.hypothesis_label([H.NO_CHANGE, H.NO_CHANGE]), H.NO_CHANGE)
        self.assertEqual(H.hypothesis_label([H.NO_CHANGE, H.CHANGE]), H.CHANGE)
        with self.assertRaises(ValueError):
            H.hypothesis_label([])


@unittest.skipUnless((ROOT / "runs" / "test" / "results.jsonl").exists(), "needs runs/test")
class TestGeneratedTable(unittest.TestCase):
    """Every labelled row of the generated tables must agree with result_label applied to that row."""

    @classmethod
    def setUpClass(cls):
        out = Path(tempfile.mkdtemp()) / "hyp.md"
        subprocess.run([sys.executable, str(ROOT / "analysis" / "hypothesis_tables.py"),
                        "--runs", str(ROOT / "runs" / "test"), "--out", str(out)],
                       check=True, capture_output=True)
        cls.text = out.read_text()

    def rows(self):
        header = None
        for line in self.text.splitlines():
            if not line.startswith("|"):
                header = None
            elif not line.startswith("|---"):
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if header is None:
                    header = cells
                else:
                    yield dict(zip(header, cells))

    def test_labels_follow_rule(self):
        n = 0
        for r in self.rows():
            if "result" in r and "p_holm_within_table" in r:
                want = H.result_label(float(r["p_holm_within_table"]), float(r["ci_lo"]), float(r["ci_hi"]),
                                      float(r["diff"]))
                self.assertEqual(r["result"], want, r["contrast"])
                n += 1
        self.assertEqual(n, 14)  # H1 3 + H2 1 + H3 2 + H4 2 + H5 6

    def test_summary_has_new_wording_and_labels(self):
        for hid, text in EXPECTED.items():
            self.assertIn(f"## {hid}: {text}", self.text)
        summary = [r for r in self.rows() if "hypothesis" in r]
        self.assertEqual([r["hypothesis"] for r in summary], ["H1", "H2", "H3", "H4", "H5"])
        for r in summary:
            self.assertIn(r["result"], (H.CHANGE, H.NO_CHANGE))
        for old in ("Not supported", "not supported", "inconclusive"):
            self.assertNotIn(old, self.text)

    def test_no_placeholders_and_robustness_stated(self):
        self.assertNotIn("TEAM TO", self.text)
        self.assertIn("No tested contrast meets the rule", self.text)


class TestRobustnessNote(unittest.TestCase):
    def setUp(self):
        import hypothesis_tables as T
        self.note = T.robustness_note

    def test_no_change_anywhere(self):
        summary = {"H1": ([{"result": H.NO_CHANGE}], ""), "H5": ([{"result": H.NO_CHANGE}] * 6, "")}
        self.assertTrue(self.note(summary).startswith("No tested contrast meets the rule"))

    def test_some_change(self):
        summary = {"H1": ([{"result": H.CHANGE}], ""), "H5": ([{"result": H.NO_CHANGE}], "")}
        self.assertIn("check them before reporting", self.note(summary))


if __name__ == "__main__":
    unittest.main()
