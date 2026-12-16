"""Rendering of tool output. This module is the only place conditions differ.

Each interface feature lives in its own small function so its implementation
size can be measured (feature_loc) for the performance-vs-complexity table.
Output is never truncated: if it overflows the context limit, the episode ends
and is logged as a context_overflow failure (proposal, Section 3).
"""
from __future__ import annotations

import inspect
import math
import re
from dataclasses import dataclass
from typing import Optional, Sequence

from .config import InterfaceConfig


@dataclass
class ToolErrorInfo:
    raw: str                    # sanitized traceback, as Python printed it
    cause: str                  # one-line cause
    hint: Optional[str] = None  # fixed per error type; never mentions task content


# ------------------------------------------------------------ feature: window
def _window_bounds(n: int, start: int, window: int) -> int:
    """End index (exclusive) of a window of `window` lines starting at index `start`."""
    return min(n, start + window)


def _position_notices(path: str, start: int, end: int, n: int) -> tuple[str, Optional[str]]:
    header = f"[File: {path} | lines {start + 1}-{end} of {n}]"
    footer = f"[{n - end} more lines below. Call view with start_line={end + 1} to continue.]" if end < n else None
    return header, footer


# ------------------------------------------------------ feature: line numbers
def _number_lines(lines: Sequence[str], start: int, n_total: int) -> list[str]:
    width = len(str(n_total))
    return [f"{start + i + 1:>{width}} | {line}" for i, line in enumerate(lines)]


# --------------------------------------------------- feature: paginated search
def _paginate_search(lines: list[str], page: int, size: int) -> str:
    total = len(lines)
    pages = math.ceil(total / size)
    if page > pages:
        return f"No more results (there are {pages} page(s))."
    a, b = (page - 1) * size, min(total, page * size)
    out = [f"[Results {a + 1}-{b} of {total} | page {page} of {pages}]"] + lines[a:b]
    if page < pages:
        out.append(f"[Call search with page={page + 1} for more results.]")
    return "\n".join(out)


# ------------------------------------------------- feature: structured errors
def _hint_table() -> dict[str, str]:
    return {
        "AssertionError": "A test's expected value did not match; compare the expected and actual values with the code that produces them.",
        "SyntaxError": "A file no longer parses; view the lines around the reported location and fix the edit.",
        "IndentationError": "A file has broken indentation; view the lines around the reported location and fix the edit.",
        "NameError": "A name is not defined; check the spelling or a missing import.",
        "ImportError": "An import failed; check the module path and the imported name.",
        "ModuleNotFoundError": "An import failed; check the module path.",
        "AttributeError": "An object does not have that attribute; check the class or module definition.",
        "TypeError": "A function got the wrong number or type of arguments; check its signature.",
        "KeyError": "A dictionary key is missing; check where the key is set.",
        "IndexError": "An index is out of range; check the length and the index arithmetic.",
        "ZeroDivisionError": "A division by zero happened; check the divisor.",
        "ValueError": "A function got a value it cannot handle; check the input.",
    }


EXCEPTION_HINTS = _hint_table()


def hint_for_exception(name: Optional[str]) -> Optional[str]:
    return EXCEPTION_HINTS.get(name.split(".")[-1]) if name else None


def _structured_error(info: ToolErrorInfo) -> str:
    return f"Error: {info.cause}" + (f" Hint: {info.hint}" if info.hint else "")


_PYTEST_SUMMARY = re.compile(r"^(FAILED|ERROR)\s+(\S*(?:::|\.py)\S*)(?:\s+-\s+(.*))?$")
_UNITTEST_HEAD = re.compile(r"^(FAIL|ERROR): (\S+) \((.+)\)")
_FRAME = re.compile(r'File "([^"]+)", line (\d+)')
_PYTEST_FRAME = re.compile(r"^([^\s:]+\.py):(\d+):")
_EXC = re.compile(r"^(?:E\s+)?((?:[A-Za-z_]\w*\.)*(?:[A-Za-z_]\w*(?:Error|Exception)|AssertionError))\b:?\s*(.*)$")


def _is_user_frame(path: str) -> bool:
    return not (path.startswith("/") or path.startswith("<") or "site-packages" in path)


def condense_test_failure(output: str, max_items: int = 5) -> str:
    """Reduce a failing test run to a few lines: what failed, where, and a hint."""
    lines = [ln.rstrip() for ln in output.splitlines()]
    items: list[str] = []
    for ln in lines:
        m = _PYTEST_SUMMARY.match(ln.strip())
        if m:
            items.append(f"{m.group(2)}: {m.group(3) or m.group(1).lower()}")
        m = _UNITTEST_HEAD.match(ln.strip())
        if m:
            items.append(f"{m.group(2)} ({m.group(3)})")
    frames: list[str] = []
    for ln in lines:
        frames += [f"{f}:{n}" for f, n in _FRAME.findall(ln) if _is_user_frame(f)]
        m = _PYTEST_FRAME.match(ln.strip())
        if m and _is_user_frame(m.group(1)):
            frames.append(f"{m.group(1)}:{m.group(2)}")
    exc = None
    for ln in reversed(lines):
        m = _EXC.match(ln.strip())
        if m:
            exc = (m.group(1), m.group(2).strip())
            break
    out = ["Tests failed."]
    if items:
        out += [f"- {x}" for x in items[:max_items]]
        if len(items) > max_items:
            out.append(f"- ... and {len(items) - max_items} more")
    if exc and not any(exc[1] and exc[1] in x for x in items):
        loc = f" (at {frames[-1]})" if frames else ""
        out.append(f"- {exc[0]}: {exc[1]}{loc}".rstrip(": "))
    if len(out) == 1:
        tail = [ln for ln in lines if ln.strip()][-5:]
        out.append("- Could not extract the failure. Last lines of output:")
        out += [f"  {ln}" for ln in tail]
    hint = hint_for_exception(exc[0] if exc else None)
    if hint:
        out.append(f"Hint: {hint}")
    return "\n".join(out)


FEATURE_FUNCTIONS = {
    "window": [_window_bounds, _position_notices],
    "line_numbers": [_number_lines],
    "structured_errors": [_structured_error, _hint_table, hint_for_exception, condense_test_failure, _is_user_frame],
    "search_page_size": [_paginate_search],
}


def feature_loc() -> dict[str, int]:
    """Non-blank, non-comment source lines implementing each feature (plus its call site, +1)."""
    def loc(fn) -> int:
        src = inspect.getsource(fn).splitlines()
        return sum(1 for s in src if s.strip() and not s.strip().startswith("#"))
    return {f: sum(loc(fn) for fn in fns) + 1 for f, fns in FEATURE_FUNCTIONS.items()}


class Renderer:
    def __init__(self, cfg: InterfaceConfig):
        self.cfg = cfg

    def file(self, path: str, lines: Sequence[str], start_line: int = 1) -> str:
        n = len(lines)
        if n == 0:
            return "(empty file)"
        s = start_line - 1  # validated by the caller
        end = n if self.cfg.window is None else _window_bounds(n, s, self.cfg.window)
        body = _number_lines(lines[s:end], s, n) if self.cfg.line_numbers else list(lines[s:end])
        if self.cfg.window is None:
            return "\n".join(body)
        header, footer = _position_notices(path, s, end, n)
        return "\n".join([header, *body] + ([footer] if footer else []))

    def search(self, matches: Sequence[tuple[str, int, str]], page: int = 1) -> str:
        lines = [f"{p}:{ln}:{txt}" for p, ln, txt in matches]
        if not lines:
            return "No matches found."
        if self.cfg.search_page_size is None:
            return "\n".join(lines) if page == 1 else "No more results."
        return _paginate_search(lines, page, self.cfg.search_page_size)

    def error(self, info: ToolErrorInfo) -> str:
        return _structured_error(info) if self.cfg.structured_errors else info.raw.rstrip()

    def test_output(self, output: str, returncode: int) -> str:
        if returncode != 0 and self.cfg.structured_errors:
            return condense_test_failure(output)
        return (output.rstrip() + f"\n[exit code {returncode}]").lstrip()
