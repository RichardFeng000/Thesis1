#!/usr/bin/env python3
"""Traceback-driven repair prompts for Houdini code execution failures."""

from __future__ import annotations

import json
from typing import Any


_MAX_ERROR_CHARS = 3000
_HEAD_FRAC = 0.7


def truncate_error(text: str, max_chars: int = _MAX_ERROR_CHARS) -> str:
    if not text:
        return "(no error text recorded)"
    text = text.rstrip()
    if len(text) <= max_chars:
        return text
    head = int(max_chars * _HEAD_FRAC)
    tail = max_chars - head - 80
    return f"{text[:head]}\n\n... [truncated {len(text) - head - tail} chars] ...\n\n{text[-tail:]}"


def execution_error_text(execution_step: dict[str, Any]) -> str:
    data = ((execution_step.get("result") or {}).get("data") or {})
    for key in ("error", "stderr", "traceback", "eval_error"):
        value = data.get(key) or execution_step.get(key)
        if value:
            return truncate_error(str(value))
    return "(execution step did not include error text)"


def build_trace_repair_messages(
    *,
    prompt: str,
    previous_response: str,
    execution_step: dict[str, Any],
    rules_text: str,
    knowledge_text: str = "",
    attempt_num: int,
    max_attempts: int,
) -> list[dict[str, str]]:
    system = (
        "You are repairing Houdini Python after MCP execution failed. "
        "This is a traceback/runtime repair loop, not a visual quality critique. "
        "Return the same JSON object schema only, with a complete corrected "
        "houdini_python_draft. Do not use markdown fences. Fix the concrete "
        "runtime error and keep all Houdini modeling rules satisfied. Do not "
        "repeat the same approach if the traceback identifies an invalid node "
        "type or parameter."
    )
    if rules_text:
        system += "\n\n" + rules_text
    if knowledge_text:
        system += "\n\n" + knowledge_text

    user = (
        "Original text-to-3D prompt:\n"
        f"{prompt}\n\n"
        "Previous JSON response:\n"
        f"{previous_response}\n\n"
        "Execution failure:\n"
        f"- attempt: {attempt_num} of {max_attempts}\n"
        f"- step ok: {execution_step.get('ok')}\n"
        f"- command: {execution_step.get('command')}\n\n"
        "Traceback / diagnostic output:\n"
        f"{execution_error_text(execution_step)}\n\n"
        "Full execution step JSON:\n"
        f"{json.dumps(execution_step, ensure_ascii=False, indent=2, default=str)}\n\n"
        "Return corrected JSON only."
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def brief_execution_error(execution_step: dict[str, Any], max_chars: int = 300) -> str:
    first = execution_error_text(execution_step).strip().splitlines()[0]
    return first[:max_chars] + ("..." if len(first) > max_chars else "")
