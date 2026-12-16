import unittest

from ifablate.config import CONDITIONS
from ifablate.interface import Renderer, ToolErrorInfo, condense_test_failure, feature_loc

LINES = [f"line {i}" for i in range(1, 251)]


class TestFileRendering(unittest.TestCase):
    def test_baseline_whole_file_no_header(self):
        out = Renderer(CONDITIONS["C0"]).file("a.py", LINES)
        self.assertEqual(out.splitlines()[0], "line 1")
        self.assertEqual(len(out.splitlines()), 250)

    def test_window_header_and_continuation(self):
        out = Renderer(CONDITIONS["C1"]).file("a.py", LINES, 101).splitlines()
        self.assertEqual(out[0], "[File: a.py | lines 101-200 of 250]")
        self.assertEqual(out[1], "line 101")
        self.assertIn("start_line=201", out[-1])
        last = Renderer(CONDITIONS["C2"]).file("a.py", LINES, 241).splitlines()
        self.assertEqual(last[0], "[File: a.py | lines 241-250 of 250]")
        self.assertEqual(last[-1], "line 250")  # no continuation notice at the end

    def test_line_numbers(self):
        out = Renderer(CONDITIONS["C3"]).file("a.py", LINES[:12]).splitlines()
        self.assertEqual(out[0], " 1 | line 1")
        self.assertEqual(out[11], "12 | line 12")

    def test_baseline_never_truncates(self):
        out = Renderer(CONDITIONS["C0"]).file("big.py", [f"x{i}" for i in range(5000)])
        self.assertEqual(len(out.splitlines()), 5000)

    def test_empty_file(self):
        self.assertEqual(Renderer(CONDITIONS["C1"]).file("e.py", []), "(empty file)")


class TestSearchRendering(unittest.TestCase):
    M = [(f"f{i}.py", i, "hit") for i in range(1, 46)]

    def test_unpaginated(self):
        r = Renderer(CONDITIONS["C0"])
        self.assertEqual(len(r.search(self.M).splitlines()), 45)
        self.assertEqual(r.search(self.M, 2), "No more results.")
        self.assertEqual(r.search([]), "No matches found.")

    def test_paginated(self):
        r = Renderer(CONDITIONS["C5"])
        p1 = r.search(self.M, 1).splitlines()
        self.assertEqual(p1[0], "[Results 1-20 of 45 | page 1 of 3]")
        self.assertEqual(len(p1), 22)
        p3 = r.search(self.M, 3).splitlines()
        self.assertEqual(p3[0], "[Results 41-45 of 45 | page 3 of 3]")
        self.assertEqual(len(p3), 6)
        self.assertIn("3 page", r.search(self.M, 4))


class TestErrors(unittest.TestCase):
    INFO = ToolErrorInfo(raw="Traceback (most recent call last):\n  ...\nValueError: bad", cause="bad thing", hint="do x")

    def test_raw_vs_structured(self):
        self.assertTrue(Renderer(CONDITIONS["C0"]).error(self.INFO).startswith("Traceback"))
        self.assertEqual(Renderer(CONDITIONS["C4"]).error(self.INFO), "Error: bad thing Hint: do x")

    def test_passing_tests_render_the_same_in_both(self):
        a = Renderer(CONDITIONS["C0"]).test_output("OK\n", 0)
        b = Renderer(CONDITIONS["C4"]).test_output("OK\n", 0)
        self.assertEqual(a, b)

    def test_condense_unittest(self):
        out = """F.
======================================================================
FAIL: test_add (tests.test_ops.TestOps.test_add)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "tests/test_ops.py", line 11, in test_add
    self.assertEqual(add(2, 3), 5)
AssertionError: -1 != 5

FAILED (failures=1)"""
        c = condense_test_failure(out)
        self.assertIn("test_add", c)
        self.assertIn("AssertionError: -1 != 5 (at tests/test_ops.py:11)", c)
        self.assertIn("Hint:", c)
        self.assertNotIn("failures=1", c)
        self.assertEqual(len(c.splitlines()), 4)

    def test_condense_pytest(self):
        out = """F                                                                        [100%]
    def test_add():
>       assert add(2, 3) == 5
E       assert -1 == 5
tests/test_ops.py:4: AssertionError
=========================== short test summary info ============================
FAILED tests/test_ops.py::test_add - assert -1 == 5
1 failed in 0.01s"""
        c = condense_test_failure(out)
        self.assertIn("tests/test_ops.py::test_add: assert -1 == 5", c)

    def test_condense_unparseable_falls_back_to_tail(self):
        c = condense_test_failure("weird\noutput\nhere")
        self.assertIn("Could not extract", c)
        self.assertIn("here", c)


class TestComplexity(unittest.TestCase):
    def test_feature_loc_covers_every_factor(self):
        loc = feature_loc()
        self.assertEqual(set(loc), {"window", "line_numbers", "structured_errors", "search_page_size"})
        self.assertTrue(all(v > 1 for v in loc.values()))
