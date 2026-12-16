"""Tools the agent can call. Behaviour is identical in every condition;
only the text shown to the model goes through the condition's Renderer."""
from __future__ import annotations

import errno
import os
import re
import subprocess
import traceback
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional, Sequence

from .interface import Renderer, ToolErrorInfo


def _fn(name: str, description: str, properties: dict, required: list[str]) -> dict:
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "properties": properties, "required": required}}}


# Passed to the chat template unchanged in every condition.
TOOL_SPECS: list[dict] = [
    _fn("list_dir", "List the files and folders in a directory of the repository.",
        {"path": {"type": "string", "description": "Directory relative to the repository root. Default '.'."}}, []),
    _fn("view", "Show the contents of a file, starting at start_line. If the output says there is more, "
                "call view again with the start_line it gives.",
        {"path": {"type": "string", "description": "File path relative to the repository root."},
         "start_line": {"type": "integer", "description": "First line to show (1-based). Default 1."}}, ["path"]),
    _fn("search", "Search files for a Python regular expression. Each match is printed as path:line:text. "
                  "If the output says there are more results, call search again with the next page.",
        {"pattern": {"type": "string", "description": "Python regular expression to search for."},
         "path": {"type": "string", "description": "File or directory to search. Default '.'."},
         "page": {"type": "integer", "description": "Page of results to show. Default 1."}}, ["pattern"]),
    _fn("edit", "Replace old_text with new_text in a file. old_text must match the file exactly, including "
                "indentation, and must occur exactly once. Use an empty new_text to delete old_text.",
        {"path": {"type": "string", "description": "File path relative to the repository root."},
         "old_text": {"type": "string", "description": "Exact text to replace; may span several lines."},
         "new_text": {"type": "string", "description": "Replacement text; may span several lines."}},
        ["path", "old_text", "new_text"]),
    _fn("run_tests", "Run the repository's visible test suite and show the result.", {}, []),
    _fn("submit", "Finish the task and give your final answer.",
        {"answer": {"type": "string", "description": "Your final answer, in the format the task asks for."}},
        ["answer"]),
]

TOOL_NAMES = [s["function"]["name"] for s in TOOL_SPECS]
_PARAM_TYPES = {s["function"]["name"]: {k: v["type"] for k, v in s["function"]["parameters"]["properties"].items()}
                for s in TOOL_SPECS}
USAGE = {s["function"]["name"]: f"{s['function']['name']}(" + ", ".join(s["function"]["parameters"]["properties"]) + ")"
         for s in TOOL_SPECS}
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".venv", "venv", "node_modules"}


class PathOutsideWorkspace(PermissionError):
    pass


class LineRangeError(ValueError):
    pass


class EditMatchError(ValueError):
    pass


class UnknownToolError(LookupError):
    pass


class NoTestsError(RuntimeError):
    pass


def coerce_args(tool: str, args: dict) -> dict:
    """Models (and XML-style tool calls) often send integers as strings."""
    types = _PARAM_TYPES.get(tool, {})
    out = {}
    for k, v in args.items():
        t = types.get(k)
        if t == "integer" and not isinstance(v, bool):
            if isinstance(v, str) and re.fullmatch(r"\s*-?\d+\s*", v):
                v = int(v)
            elif isinstance(v, float) and v.is_integer():
                v = int(v)
            elif not isinstance(v, int):
                raise ValueError(f"{k} must be an integer, got {v!r}")
        elif t == "string" and not isinstance(v, str):
            v = str(v)
        out[k] = v
    return out


@dataclass
class ToolOutcome:
    text: str
    is_error: bool = False
    meta: dict = field(default_factory=dict)


class Workspace:
    def __init__(self, root: str | Path, renderer: Renderer,
                 test_cmd: Optional[Sequence[str]] = None, test_timeout_s: int = 60):
        self._root_given = str(root)
        self.root = Path(root).resolve()
        self.renderer = renderer
        self.test_cmd = list(test_cmd) if test_cmd else None
        self.test_timeout_s = test_timeout_s
        self._tools = {"list_dir": self.list_dir, "view": self.view, "search": self.search,
                       "edit": self.edit, "run_tests": self.run_tests}

    # -------------------------------------------------------------- helpers
    def _resolve(self, path: str) -> Path:
        rel = str(path).strip().lstrip("/") or "."
        p = (self.root / rel).resolve()
        if p != self.root and self.root not in p.parents:
            raise PathOutsideWorkspace(f"path is outside the repository: {path}")
        return p

    def _rel(self, p: Path) -> str:
        r = p.relative_to(self.root).as_posix()
        return r if r else "."

    def _read_lines(self, p: Path, shown: str) -> list[str]:
        if not p.exists():
            raise FileNotFoundError(errno.ENOENT, "No such file or directory", shown)
        if p.is_dir():
            raise IsADirectoryError(errno.EISDIR, "Is a directory", shown)
        return p.read_text(encoding="utf-8", errors="replace").splitlines()

    def sanitize(self, text: str) -> str:
        """Hide sandbox and harness paths (reproducibility and privacy)."""
        for root in {str(self.root), self._root_given}:
            text = text.replace(root + os.sep, "").replace(root, ".")
        return re.sub(r'File "(/[^"]+)"', lambda m: f'File "{os.path.basename(m.group(1))}"', text)

    # ---------------------------------------------------------------- tools
    def list_dir(self, path: str = ".") -> ToolOutcome:
        p = self._resolve(path)
        if not p.exists():
            raise FileNotFoundError(errno.ENOENT, "No such file or directory", path)
        if not p.is_dir():
            raise NotADirectoryError(errno.ENOTDIR, "Not a directory", path)
        entries = [c.name + ("/" if c.is_dir() else "") for c in sorted(p.iterdir())
                   if not c.name.startswith(".") and c.name not in SKIP_DIRS]
        return ToolOutcome("\n".join(entries) or "(empty directory)")

    def view(self, path: str, start_line: int = 1) -> ToolOutcome:
        p = self._resolve(path)
        lines = self._read_lines(p, path)
        n = len(lines)
        if n and not 1 <= start_line <= n:
            raise LineRangeError(f"start_line {start_line} is out of range; {self._rel(p)} has {n} lines")
        r = self.renderer.file(self._rel(p), lines, start_line if n else 1)
        return ToolOutcome(r, meta={"lines_total": n, "start_line": start_line})

    def _walk(self, d: Path) -> list[Path]:
        files = []
        for dirpath, dirnames, filenames in os.walk(d):
            dirnames[:] = sorted(x for x in dirnames if x not in SKIP_DIRS and not x.startswith("."))
            files += [Path(dirpath) / f for f in sorted(filenames) if not f.startswith(".")]
        return files

    def search(self, pattern: str, path: str = ".", page: int = 1) -> ToolOutcome:
        if page < 1:
            raise ValueError(f"page must be 1 or greater, got {page}")
        rx = re.compile(pattern)
        p = self._resolve(path)
        if not p.exists():
            raise FileNotFoundError(errno.ENOENT, "No such file or directory", path)
        matches = []
        for f in ([p] if p.is_file() else self._walk(p)):
            try:
                text = f.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            rel = self._rel(f)
            matches += [(rel, i, ln) for i, ln in enumerate(text.splitlines(), 1) if rx.search(ln)]
        r = self.renderer.search(matches, page)
        return ToolOutcome(r, meta={"n_matches": len(matches), "page": page})

    def edit(self, path: str, old_text: str, new_text: str) -> ToolOutcome:
        p = self._resolve(path)
        self._read_lines(p, path)  # existence and directory checks
        text, rel = p.read_text(encoding="utf-8"), self._rel(p)
        if not old_text:
            raise EditMatchError("old_text is empty")
        count = text.count(old_text)
        if count != 1:
            raise EditMatchError(f"old_text occurs {count} times in {rel}; it must occur exactly once")
        p.write_text(text.replace(old_text, new_text), encoding="utf-8")
        removed, added = old_text.count("\n") + 1, (new_text.count("\n") + 1 if new_text else 0)
        return ToolOutcome(f"Edited {rel}: replaced {removed} line(s) with {added} line(s).",
                           meta={"path": rel, "lines_removed": removed, "lines_added": added})

    def run_tests(self) -> ToolOutcome:
        if not self.test_cmd:
            raise NoTestsError("this task has no visible tests to run")
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        try:
            proc = subprocess.run(self.test_cmd, cwd=self.root, capture_output=True, text=True,
                                  timeout=self.test_timeout_s, env=env)
        except subprocess.TimeoutExpired as e:
            raise TimeoutError(f"tests did not finish within {self.test_timeout_s} seconds") from e
        out = self.sanitize((proc.stdout or "") + (proc.stderr or ""))
        r = self.renderer.test_output(out, proc.returncode)
        return ToolOutcome(r,
                           meta={"returncode": proc.returncode, "tests_failed": proc.returncode != 0})

    # ------------------------------------------------------------- dispatch
    def dispatch(self, name: str, args: Any) -> ToolOutcome:
        try:
            fn = self._tools.get(name)
            if fn is None:
                raise UnknownToolError(f"unknown tool {name!r}")
            if not isinstance(args, dict):
                raise TypeError(f"arguments for {name} must be an object, got {type(args).__name__}")
            return fn(**coerce_args(name, args))
        except Exception as e:  # every tool failure becomes an observation
            cause, hint = self._describe(e, name)
            info = ToolErrorInfo(raw=self.sanitize(traceback.format_exc()), cause=cause, hint=hint)
            return ToolOutcome(self.renderer.error(info), is_error=True, meta={"error_type": type(e).__name__})

    def _describe(self, e: Exception, tool: str) -> tuple[str, Optional[str]]:
        usage = USAGE.get(tool, "")
        if isinstance(e, UnknownToolError):
            return str(e), "Available tools: " + ", ".join(TOOL_NAMES) + "."
        if isinstance(e, PathOutsideWorkspace):
            return str(e), "Use paths relative to the repository root, for example 'pkg/module.py'."
        if isinstance(e, FileNotFoundError):
            return f"no such file or directory: {e.filename}", "Use list_dir to see which files exist."
        if isinstance(e, IsADirectoryError):
            return f"{e.filename} is a directory, not a file", "Use list_dir to list a directory."
        if isinstance(e, NotADirectoryError):
            return f"{e.filename} is a file, not a directory", "Use view to read a file."
        if isinstance(e, re.error):
            return (f"invalid regular expression: {e}",
                    "The pattern is a Python regex; escape special characters such as ( ) [ ] . * + ? with a backslash.")
        if isinstance(e, LineRangeError):
            return str(e), "View the file first to find the right line numbers."
        if isinstance(e, EditMatchError):
            return str(e), ("Copy old_text exactly from the file, without line-number prefixes, and include "
                            "enough surrounding lines to make it unique.")
        if isinstance(e, NoTestsError):
            return str(e), None
        if isinstance(e, TimeoutError):
            return str(e), "The code may loop forever; check your recent edits."
        if isinstance(e, (TypeError, ValueError)):
            return re.sub(r"^\w+\.(\w+\(\))", r"\1", str(e)), f"Usage: {usage}." if usage else None
        return f"{type(e).__name__}: {e}", None
