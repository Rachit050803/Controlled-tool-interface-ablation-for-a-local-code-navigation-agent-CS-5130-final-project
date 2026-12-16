"""Parse a tool call out of the model's text.

Accepts the two formats Qwen chat templates use:
  1. <tool_call>{"name": ..., "arguments": {...}}</tool_call>          (Hermes/JSON)
  2. <tool_call><function=NAME><parameter=K>V</parameter></function></tool_call>  (XML)
Only the first call is executed; the count is returned so it can be logged.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass

_THINK = re.compile(r"<think>.*?</think>", re.S)
_TOOL_CALL = re.compile(r"<tool_call>(.*?)(?:</tool_call>|$)", re.S)
_FUNC = re.compile(r"<function=([\w.\-]+)>(.*?)(?:</function>|$)", re.S)
_PARAM = re.compile(r"<parameter=([\w.\-]+)>\n?(.*?)\n?</parameter>", re.S)
_FENCE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.S)


class ParseError(ValueError):
    pass


@dataclass
class ToolCall:
    name: str
    arguments: dict
    n_calls: int = 1


def strip_thinking(text: str) -> str:
    text = _THINK.sub("", text)
    if "</think>" in text:  # template opened <think> in the prompt
        text = text.split("</think>", 1)[1]
    return text


def _from_json(body: str) -> tuple[str, dict]:
    start = body.find("{")
    if start < 0:
        raise ParseError("tool call has no JSON object")
    try:
        obj, _ = json.JSONDecoder().raw_decode(body[start:])
    except json.JSONDecodeError as e:
        raise ParseError(f"tool call JSON is invalid: {e}") from e
    if not isinstance(obj, dict) or "name" not in obj:
        raise ParseError("tool call JSON has no 'name'")
    args = obj.get("arguments", obj.get("parameters", {}))
    if isinstance(args, str):
        try:
            args = json.loads(args) if args.strip() else {}
        except json.JSONDecodeError as e:
            raise ParseError(f"tool call arguments are not valid JSON: {e}") from e
    if not isinstance(args, dict):
        raise ParseError("tool call arguments must be an object")
    return str(obj["name"]), args


def _from_xml(body: str) -> tuple[str, dict]:
    m = _FUNC.search(body)
    if not m:
        raise ParseError("tool call has no <function=...> block")
    return m.group(1), {k: v for k, v in _PARAM.findall(m.group(2))}


def parse_tool_call(text: str) -> ToolCall:
    body = strip_thinking(text)
    blocks = [b for b in _TOOL_CALL.findall(body) if b.strip()]
    if blocks:
        first = blocks[0].strip()
        name, args = _from_xml(first) if first.startswith("<function=") else _from_json(first)
        return ToolCall(name, args, len(blocks))
    m = _FENCE.search(body)  # lenient fallback, same in every condition
    if m:
        name, args = _from_json(m.group(1))
        return ToolCall(name, args, 1)
    raise ParseError("no tool call found")
