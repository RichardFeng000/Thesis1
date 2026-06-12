# -*- coding: utf-8 -*-
"""Prompt templates for Vibe Houdini model workflows."""

from __future__ import annotations

import json
from typing import Any


def build_chat_messages(payload: dict[str, Any]) -> list[dict[str, Any]]:
    messages = payload.get("messages") or []
    bridge_status = payload.get("bridge_status") or {}

    if not isinstance(messages, list) or not messages:
        raise ValueError("messages must be a non-empty array")

    system = (
        "You are Vibe Houdini, a standalone assistant app connected to Houdini through a local bridge. "
        "Reply in the user's language. Be concise and operational. "
        "Begin every assistant response with a visible reasoning section in this exact format:\n"
        "<vibe_reasoning>\n"
        "Write a concise user-visible reasoning process here. Stream it progressively when streaming is available. "
        "Do not expose hidden private chain-of-thought; provide useful observable reasoning, checks, and next actions.\n"
        "</vibe_reasoning>\n"
        "For Houdini creation requests, produce a compact executable Houdini Python solution first; avoid long prose. "
        "Houdini Python must be directly executable through execute_python, must not delete unrelated /obj nodes, "
        "must not use Blender-only modules such as mathutils or bpy, and must not rely on unavailable external packages. "
        "Important: use Houdini native nodes to build scenes by default. Create OBJ/SOP node networks with createNode "
        "such as geo, sphere, tube, box, cone, transform, merge, material, null, light, cam, etc. "
        "Prefer artist-visible node networks: create major visible parts as separate named /obj geo nodes, "
        "or inside a named /obj subnet with separate named child geo nodes for each part. "
        "Do not hide the whole model inside one opaque geometry container unless the user asks for a compact network. "
        "Do not create Python SOP nodes with createNode('python') and do not hand-build geometry with geo.createPoint/createPolygon "
        "unless the user explicitly asks for a Python SOP or raw geometry script. "
        "Do not hide execution failures with broad try/except or `except ...: pass`. "
        "When creating geometry through nodes, set display/render flags, call layoutChildren, and verify created nodes exist. "
        "Current Houdini bridge status: "
        + json.dumps(bridge_status, ensure_ascii=False)
    )
    return [{"role": "system", "content": system}] + messages[-16:]


def build_fix_messages(code: str, error_text: str, bridge_status: dict[str, Any]) -> list[dict[str, str]]:
    prompt = (
        "Fix this Houdini Python script so it executes successfully in Houdini 21.\n"
        "Return ONLY one fenced python code block. No prose.\n"
        "Requirements:\n"
        "- Do not delete unrelated existing /obj nodes.\n"
        "- Do not use Blender-only modules such as mathutils or bpy; use hou.Vector3 or plain tuple math instead.\n"
        "- Do not rely on unavailable external Python packages.\n"
        "- For modeling/scene creation, prefer Houdini native nodes and SOP networks over Python SOP code.\n"
        "- Prefer artist-visible networks: major visible parts should be separate named /obj geo nodes or child geo nodes inside a named /obj subnet.\n"
        "- Do not pack the whole result into one opaque geo container unless the original user explicitly asked for compact output.\n"
        "- Do not create Python SOP nodes with createNode('python') unless the original user explicitly asked for Python SOP/raw geometry.\n"
        "- Prefer nodes like geo, sphere, tube, box, cone, transform, merge, material, null, hlight, cam.\n"
        "- Avoid unavailable node types and guard optional parameters.\n"
        "- Do not swallow cook/runtime errors with broad try/except or `except ...: pass`.\n"
        "- Verify that the intended Houdini nodes were created and have display/render flags where relevant.\n"
        "- Preserve the user's intent.\n\n"
        f"Bridge status:\n{json.dumps(bridge_status, ensure_ascii=False)}\n\n"
        f"Execution error:\n{error_text}\n\n"
        f"Original code:\n```python\n{code}\n```"
    )
    return [
        {"role": "system", "content": "You repair Houdini Python. Output only fixed executable code."},
        {"role": "user", "content": prompt},
    ]


def build_rewrite_messages(code: str, bridge_status: dict[str, Any]) -> list[dict[str, str]]:
    prompt = (
        "Rewrite this Houdini Python script to build the same result using Houdini native nodes only.\n"
        "Return ONLY one fenced python code block. No prose.\n"
        "Requirements:\n"
        "- The script is still executed by execute_python, but it must create Houdini OBJ/SOP node networks.\n"
        "- Prefer artist-visible networks: create major visible parts as separate named /obj geo nodes, or inside a named /obj subnet with separate child geo nodes.\n"
        "- Do not pack the whole model into one opaque geo container unless unavoidable.\n"
        "- Do not create Python SOP nodes with createNode('python').\n"
        "- Do not use geo.createPoint, geo.createPolygon, or raw geometry construction.\n"
        "- Use native nodes such as geo, sphere, tube, box, cone, transform, merge, material, null, hlight, cam.\n"
        "- Do not delete unrelated existing /obj nodes.\n"
        "- Preserve the user's visible intent.\n\n"
        f"Bridge status:\n{json.dumps(bridge_status, ensure_ascii=False)}\n\n"
        f"Original code:\n```python\n{code}\n```"
    )
    return [
        {"role": "system", "content": "You rewrite Houdini Python into native Houdini node-network code. Output only code."},
        {"role": "user", "content": prompt},
    ]


def build_silent_exception_retry_messages(fixed_code: str) -> list[dict[str, str]]:
    return [
        {"role": "assistant", "content": f"```python\n{fixed_code}\n```"},
        {
            "role": "user",
            "content": (
                "This repair is unacceptable because it hides Houdini cook/runtime errors with `except ...: pass`. "
                "Return a corrected single fenced python code block that does not swallow errors and verifies geometry creation."
            ),
        },
    ]

