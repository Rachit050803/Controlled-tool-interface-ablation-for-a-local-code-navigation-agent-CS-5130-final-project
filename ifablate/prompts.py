"""Fixed prompt text. Nothing here depends on the interface condition."""
from __future__ import annotations

SYSTEM_PROMPT = """You are a software engineering agent working inside a Python repository. You cannot see the repository directly; use the tools to explore it.

Rules:
- Call exactly one tool per turn.
- Paths are relative to the repository root.
- Keep your reasoning short.
- When you are done, call submit with your answer."""

ANSWER_FORMATS = {
    "locate": "When you have found it, call submit with the answer in the form path:line, for example pkg/utils.py:42.",
    "trace": "When you know the answer, call submit with only the final value, for example 30.",
    "fix": "Fix the bug by editing the code. You can run the visible tests with run_tests. When you are done, call submit with the answer 'done'.",
}

# Harness protocol messages. These are identical in every condition; the
# error-format factor only changes how *tool* errors are shown.
PARSE_ERROR_MESSAGE = "Could not find a valid tool call in your last message. Respond with exactly one tool call."
MULTI_CALL_NOTE = "[Note: only the first tool call in your message was run.]"


def task_message(prompt: str, task_type: str) -> str:
    return f"{prompt.strip()}\n\n{ANSWER_FORMATS[task_type]}"
