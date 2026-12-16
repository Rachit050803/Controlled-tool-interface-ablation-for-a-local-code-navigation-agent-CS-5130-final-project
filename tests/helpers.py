import json
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOY_TASKS = ROOT / "examples" / "toy" / "tasks.jsonl"


def tool_call(name, **args):
    return f"<tool_call>\n{json.dumps({'name': name, 'arguments': args})}\n</tool_call>"


def make_repo(files: dict) -> Path:
    root = Path(tempfile.mkdtemp(prefix="ifab_test_"))
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    return root


ORACLE = {  # scripted "perfect agent" per toy task, used for end-to-end tests
    "DEFAULT_TIMEOUT defined": [tool_call("search", pattern="DEFAULT_TIMEOUT ="),
                                tool_call("submit", answer="calc/settings.py:3")],
    "what timeout value": [tool_call("view", path="calc/client.py"), tool_call("submit", answer="30")],
    "add function": [tool_call("view", path="calc/ops.py"),
                     tool_call("edit", path="calc/ops.py", old_text="return a - b", new_text="return a + b"),
                     tool_call("run_tests"), tool_call("submit", answer="done")],
}


def oracle_script(messages, step):
    prompt = messages[1]["content"]
    for key, steps in ORACLE.items():
        if key in prompt:
            return steps[min(step, len(steps) - 1)]
    raise AssertionError("unknown task")
