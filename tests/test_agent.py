import unittest

from ifablate.agent import run_episode
from ifablate.backends import ScriptedBackend
from ifablate.config import CONDITIONS, RunConfig
from ifablate.interface import Renderer
from ifablate.prompts import PARSE_ERROR_MESSAGE
from ifablate.tasks import load_tasks, sandbox
from ifablate.tools import Workspace

from .helpers import TOY_TASKS, oracle_script, tool_call

TASKS = {t.type: t for t in load_tasks(TOY_TASKS)}


def run(script, cid="C0", task="locate", **cfg):
    t = TASKS[task]
    backend = ScriptedBackend(script)
    with sandbox(t, TOY_TASKS.parent) as root:
        res = run_episode(t, Workspace(root, Renderer(CONDITIONS[cid])), backend, RunConfig(**cfg), seed=0)
    return res, backend


class TestAgent(unittest.TestCase):
    def test_submit(self):
        res, _ = run(oracle_script)
        self.assertEqual((res.stop_reason, res.answer, res.steps), ("submitted", "calc/settings.py:3", 2))
        self.assertEqual(res.tool_counts, {"search": 1, "submit": 1})

    def test_step_limit(self):
        res, _ = run([tool_call("list_dir")], max_steps=4)
        self.assertEqual((res.stop_reason, res.steps, res.answer), ("step_limit", 4, None))

    def test_malformed_loop_and_recovery(self):
        res, b = run(["no call", "still none", tool_call("submit", answer="x")])
        self.assertEqual(res.stop_reason, "submitted")
        self.assertEqual(res.malformed_calls, 2)
        self.assertEqual(b.prompts[1][-1]["content"], PARSE_ERROR_MESSAGE)
        res, _ = run(["no call"])
        self.assertEqual(res.stop_reason, "malformed_loop")

    def test_context_overflow(self):
        res, _ = run([tool_call("view", path="calc/client.py")], max_prompt_tokens=40)
        self.assertEqual(res.stop_reason, "context_overflow")

    def test_tool_errors_and_repeated_calls_counted(self):
        res, _ = run([tool_call("view", path="missing.py"), tool_call("submit", answer="a")])
        self.assertEqual((res.tool_errors, res.repeated_calls), (1, 0))
        res, _ = run([tool_call("list_dir")], max_steps=4)
        self.assertEqual(res.repeated_calls, 3)

    def test_timeout(self):
        res, _ = run([tool_call("list_dir")], episode_timeout_s=-1)
        self.assertEqual((res.stop_reason, res.steps), ("timeout", 0))

    def test_prompt_and_tools_identical_across_conditions(self):
        """The fixed part of the input (system prompt, task message, tool specs) must not depend
        on the condition; only observations may differ."""
        firsts = set()
        for cid in CONDITIONS:
            _, b = run(oracle_script, cid=cid)
            firsts.add(repr((b.prompts[0], b.tools_seen[0])))
        self.assertEqual(len(firsts), 1)
