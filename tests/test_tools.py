import unittest

from ifablate.config import CONDITIONS
from ifablate.interface import Renderer
from ifablate.tools import TOOL_SPECS, Workspace, coerce_args

from .helpers import make_repo

FILES = {"pkg/__init__.py": "", "pkg/mod.py": "\n".join(f"x{i} = {i}" for i in range(1, 121)) + "\n",
         "README.md": "hello\n", ".hidden/secret.py": "S = 1\n"}


def ws(cid="C0", files=FILES):
    return Workspace(make_repo(files), Renderer(CONDITIONS[cid]))


class TestTools(unittest.TestCase):
    def test_list_dir_hides_hidden(self):
        out = ws().dispatch("list_dir", {}).text
        self.assertEqual(out.splitlines(), ["README.md", "pkg/"])

    def test_view_windowed_and_start_line_as_string(self):
        out = ws("C1").dispatch("view", {"path": "pkg/mod.py", "start_line": "101"})
        self.assertFalse(out.is_error)
        self.assertTrue(out.text.startswith("[File: pkg/mod.py | lines 101-120 of 120]"))

    def test_search_and_pagination(self):
        w = ws("C5")
        out = w.dispatch("search", {"pattern": r"^x1\d = "}).text
        self.assertTrue(out.startswith("[Results 1-10 of 10 | page 1 of 1]"), out)
        self.assertIn("pkg/mod.py:10:x10 = 10", out)
        self.assertNotIn("secret", ws().dispatch("search", {"pattern": "S ="}).text)

    def test_edit_string_replace(self):
        w = ws()
        out = w.dispatch("edit", {"path": "pkg/mod.py", "old_text": "x1 = 1\nx2 = 2\n", "new_text": "y = 0\n"})
        self.assertFalse(out.is_error, out.text)
        self.assertEqual((w.root / "pkg/mod.py").read_text().splitlines()[:2], ["y = 0", "x3 = 3"])

    def test_edit_requires_unique_match(self):
        w = ws("C4")
        self.assertIn("occurs 0 times", w.dispatch("edit", {"path": "pkg/mod.py", "old_text": "nope", "new_text": ""}).text)
        self.assertRegex(w.dispatch("edit", {"path": "pkg/mod.py", "old_text": "x1", "new_text": ""}).text, r"occurs \d+ times")
        self.assertIn("without line-number prefixes",
                      w.dispatch("edit", {"path": "pkg/mod.py", "old_text": "1 | x1 = 1", "new_text": ""}).text)

    def test_path_traversal_blocked(self):
        out = ws("C4").dispatch("view", {"path": "../../etc/passwd"})
        self.assertTrue(out.is_error)
        self.assertTrue(out.text.startswith("Error: path is outside the repository"))

    def test_error_formats_differ_only_in_rendering(self):
        raw = ws("C0").dispatch("view", {"path": "nope.py"})
        st = ws("C4").dispatch("view", {"path": "nope.py"})
        self.assertTrue(raw.is_error and st.is_error)
        self.assertIn("Traceback (most recent call last)", raw.text)
        self.assertIn("FileNotFoundError", raw.text)
        self.assertEqual(st.text, "Error: no such file or directory: nope.py Hint: Use list_dir to see which files exist.")
        self.assertNotIn("/tmp", raw.text)  # sandbox path is hidden

    def test_bad_arguments_and_unknown_tool(self):
        self.assertIn("Usage: view(path, start_line)",
                      ws("C4").dispatch("view", {"file": "a.py"}).text)
        self.assertIn("Available tools", ws("C4").dispatch("open", {}).text)
        self.assertIn("invalid regular expression", ws("C4").dispatch("search", {"pattern": "foo("}).text)
        self.assertIn("out of range", ws("C4").dispatch("view", {"path": "pkg/mod.py", "start_line": 500}).text)
        self.assertIn("old_text is empty",
                      ws("C4").dispatch("edit", {"path": "pkg/mod.py", "old_text": "", "new_text": "a"}).text)

    def test_coerce_rejects_non_integer(self):
        with self.assertRaises(ValueError):
            coerce_args("view", {"path": "a", "start_line": "ten"})

    def test_run_tests_without_command(self):
        self.assertIn("no visible tests", ws("C4").dispatch("run_tests", {}).text)

    def test_tool_specs_have_unique_names(self):
        names = [s["function"]["name"] for s in TOOL_SPECS]
        self.assertEqual(len(names), len(set(names)))
