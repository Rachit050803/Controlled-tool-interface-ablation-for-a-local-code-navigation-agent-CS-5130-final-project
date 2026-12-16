"""The agent loop: model turn -> parse one tool call -> run it -> observation."""
from __future__ import annotations

import json
import time
from collections import Counter
from dataclasses import asdict, dataclass, field
from typing import Optional

from .backends import ContextLimitExceeded
from .config import RunConfig
from .parsing import ParseError, parse_tool_call
from .prompts import MULTI_CALL_NOTE, PARSE_ERROR_MESSAGE, SYSTEM_PROMPT, task_message
from .tools import TOOL_SPECS, Workspace

STOP_REASONS = ("submitted", "step_limit", "context_overflow", "malformed_loop", "timeout", "backend_error")


@dataclass
class EpisodeResult:
    answer: Optional[str]
    stop_reason: str
    steps: int = 0
    prompt_tokens: int = 0       # sum over turns of the full prompt length
    prefill_tokens: int = 0      # sum over turns of tokens actually prefilled
    completion_tokens: int = 0
    model_seconds: float = 0.0
    tool_seconds: float = 0.0
    malformed_calls: int = 0
    tool_errors: int = 0
    repeated_calls: int = 0      # tool call identical (name + arguments) to the previous one
    tool_counts: dict = field(default_factory=dict)
    error: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)


def initial_messages(task) -> list[dict]:
    return [{"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": task_message(task.prompt, task.type)}]


def run_episode(task, workspace: Workspace, backend, run_cfg: RunConfig, seed: int, logger=None) -> EpisodeResult:
    log = logger.log if logger is not None else (lambda *a, **k: None)
    messages = initial_messages(task)
    backend.start_episode(seed)
    res = EpisodeResult(answer=None, stop_reason="step_limit")
    counts: Counter = Counter()
    consecutive_bad = 0
    previous_call = None
    t_start = time.monotonic()

    for step in range(1, run_cfg.max_steps + 1):
        if time.monotonic() - t_start > run_cfg.episode_timeout_s:
            res.stop_reason = "timeout"
            log("timeout", step=step, limit_s=run_cfg.episode_timeout_s)
            break
        try:
            gen = backend.generate(messages, TOOL_SPECS, max_prompt_tokens=run_cfg.max_prompt_tokens)
        except ContextLimitExceeded as e:
            res.stop_reason = "context_overflow"
            log("context_overflow", step=step, prompt_tokens=e.n_tokens, limit=e.limit)
            break
        except Exception as e:  # keep the grid running; the record says what happened
            res.stop_reason, res.error = "backend_error", repr(e)
            log("backend_error", step=step, error=repr(e))
            break
        res.steps = step
        res.prompt_tokens += gen.prompt_tokens
        res.prefill_tokens += gen.prefill_tokens
        res.completion_tokens += gen.completion_tokens
        res.model_seconds += gen.seconds
        log("model_turn", step=step, text=gen.text, prompt_tokens=gen.prompt_tokens,
            prefill_tokens=gen.prefill_tokens, completion_tokens=gen.completion_tokens, seconds=round(gen.seconds, 3))
        messages.append({"role": "assistant", "content": gen.text})

        try:
            call = parse_tool_call(gen.text)
        except ParseError as e:
            res.malformed_calls += 1
            consecutive_bad += 1
            log("parse_error", step=step, reason=str(e))
            if consecutive_bad >= run_cfg.max_consecutive_malformed:
                res.stop_reason = "malformed_loop"
                break
            messages.append({"role": "tool", "content": PARSE_ERROR_MESSAGE})
            continue
        consecutive_bad = 0
        counts[call.name] += 1
        signature = (call.name, json.dumps(call.arguments, sort_keys=True, default=str))
        res.repeated_calls += int(signature == previous_call)
        previous_call = signature
        log("tool_call", step=step, name=call.name, arguments=call.arguments, n_calls_in_turn=call.n_calls)

        if call.name == "submit":
            res.answer = str(call.arguments.get("answer", ""))
            res.stop_reason = "submitted"
            break

        t0 = time.perf_counter()
        outcome = workspace.dispatch(call.name, call.arguments)
        res.tool_seconds += time.perf_counter() - t0
        res.tool_errors += int(outcome.is_error)
        obs = outcome.text + ("\n" + MULTI_CALL_NOTE if call.n_calls > 1 else "")
        log("observation", step=step, text=obs, is_error=outcome.is_error, meta=outcome.meta)
        messages.append({"role": "tool", "content": obs})

    res.tool_counts = dict(counts)
    res.model_seconds = round(res.model_seconds, 3)
    res.tool_seconds = round(res.tool_seconds, 3)
    return res
