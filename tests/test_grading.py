import unittest

from ifablate.grading import grade, normalize_value, parse_location
from ifablate.tasks import load_tasks, sandbox, task_from_dict

from .helpers import TOY_TASKS


def T(**kw):
    base = {"id": "t", "split": "dev", "repo": "r", "prompt": "p"}
    return task_from_dict({**base, **kw})


class TestGrading(unittest.TestCase):
    def test_locate(self):
        t = T(type="locate", accept=["pkg/a.py:10-12", "pkg/b.py:3"])
        self.assertTrue(grade(t, "./pkg/a.py:11", ".", ".").success)
        self.assertTrue(grade(t, "It is at `pkg/b.py:3`.", ".", ".").success)
        self.assertFalse(grade(t, "pkg/a.py:13", ".", ".").success)
        self.assertFalse(grade(t, "pkg/a.py", ".", ".").success)
        self.assertFalse(grade(t, None, ".", ".").success)
        self.assertEqual(parse_location("pkg/a.py#L7"), ("pkg/a.py", 7))

    def test_trace(self):
        t = T(type="trace", accept=["30"])
        self.assertTrue(grade(t, " '30'. ", ".", ".").success)
        self.assertFalse(grade(t, "30 seconds", ".", ".").success)
        self.assertEqual(normalize_value('`"Hello  World"`'), "hello world")

    def test_fix_uses_hidden_tests(self):
        task = next(t for t in load_tasks(TOY_TASKS) if t.type == "fix")
        with sandbox(task, TOY_TASKS.parent) as root:
            self.assertFalse(grade(task, "done", root, TOY_TASKS.parent).success)  # bug still there
        with sandbox(task, TOY_TASKS.parent) as root:
            p = root / "calc" / "ops.py"
            p.write_text(p.read_text().replace("a - b", "a + b"))
            self.assertTrue(grade(task, None, root, TOY_TASKS.parent).success)
        with sandbox(task, TOY_TASKS.parent) as root:
            p = root / "calc" / "ops.py"
            p.write_text(p.read_text().replace("return a - b", "return a +"))  # syntax error
            g = grade(task, None, root, TOY_TASKS.parent)
            self.assertFalse(g.success)
            self.assertTrue(g.broke_code)

    def test_task_validation(self):
        with self.assertRaises(ValueError):
            T(type="locate")  # no accept list
        with self.assertRaises(ValueError):
            T(type="fix")  # no hidden_test_cmd
        with self.assertRaises(ValueError):
            T(type="locate", accept=["a.py:1"], extra_field=1)
