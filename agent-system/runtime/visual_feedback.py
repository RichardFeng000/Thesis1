#!/usr/bin/env python3
"""Visual-quality repair helpers for rendered Houdini results.

This loop is intentionally separate from traceback repair. It should only run
after code executes and viewport renders/screenshots exist.
"""

from __future__ import annotations

import re
import base64
from pathlib import Path
from typing import Any, Optional


_NEEDS_FIX_RE = re.compile(r"^\s*NEEDS_FIX\s*:\s*(YES|NO)\b", re.IGNORECASE | re.MULTILINE)
_ASSESSMENT_RE = re.compile(r"<assessment>(.*?)</assessment>", re.IGNORECASE | re.DOTALL)
_JSON_RE = re.compile(r"<json>(.*?)</json>", re.IGNORECASE | re.DOTALL)
_FENCE_RE = re.compile(r"```(?:json)?\s*\n(.*?)```", re.IGNORECASE | re.DOTALL)


def build_visual_feedback_messages(
    *,
    prompt: str,
    previous_response: str,
    render_paths: list[Path],
    iter_num: int,
    max_iter: int,
    rules_text: str,
    knowledge_text: str = "",
) -> list[dict[str, Any]]:
    render_list = "\n".join(f"- {path}" for path in render_paths) or "- (no renders found)"
    system = (
        "You are the visual feedback stage for a Houdini text-to-3D system. "
        "This is not traceback repair: only judge whether the rendered result "
        "matches the user's requested object and whether the review setup is usable. "
        "Inspect object geometry, missing parts, proportions, full-body camera framing, light/readability, "
        "and the Houdini Network View organization. If good enough, return exactly "
        "NEEDS_FIX: NO. If important visual parts are missing or wrong, return "
        "NEEDS_FIX: YES, an <assessment>, and a corrected JSON response inside "
        "<json>...</json> with a complete houdini_python_draft. "
        "Do not accept a result just because the silhouette is recognizable: if a nontrivial "
        "model is mostly independent box/sphere/tube primitives with weak construction logic, "
        "blocky appendages, detached-looking parts, or no visible use of procedural construction "
        "families such as curve/sweep/polywire, extrusion/bevel, projection/UV/ray patches, "
        "attribute/group-driven placement, deformation, topology cleanup, VDB/boolean shaping, "
        "or other retrieved construction patterns, return NEEDS_FIX: YES."
    )
    if rules_text:
        system += "\n\n" + rules_text
    if knowledge_text:
        system += "\n\n" + knowledge_text
    user_text = (
        "Original text-to-3D prompt:\n"
        f"{prompt}\n\n"
        "Previous JSON response:\n"
        f"{previous_response}\n\n"
        f"You are reviewing visual iteration {iter_num} of {max_iter}.\n"
        "Rendered view files available for inspection:\n"
        f"{render_list}\n\n"
        "Evaluate all of these:\n"
        "- Does the model visually match the prompt?\n"
        "- Is the model sufficiently detailed for the prompt, rather than a bare placeholder made from only a few primitive shapes?\n"
        "- Does the SOP network visibly use procedural construction patterns from retrieved knowledge, not only primitive sphere/tube/box/xform assembly?\n"
        "- Does it combine multiple useful SOP families, e.g. curves, extrusion/bevels, projection, attributes/groups, deformation, topology cleanup, or VDB/boolean shaping?\n"
        "- Are major parts physically connected and plausible, e.g. a rocket nose touches the body, fins attach to the body, and engine/flame align with the bottom?\n"
        "- Are front/side/top/perspective camera views well framed, uncropped, and able to show the full object from useful angles?\n"
        "- Is the object readable under the review display/lighting setup?\n"
        "- Is the Network View organized with meaningful named boxes?\n\n"
        "Return NEEDS_FIX: NO if the object is good enough. Otherwise return "
        "NEEDS_FIX: YES with concrete visual issues and corrected JSON."
    )
    content: list[dict[str, Any]] = [{"type": "text", "text": user_text}]
    for path in render_paths:
        if not path.is_file():
            continue
        mime = "image/jpeg" if path.suffix.lower() in (".jpg", ".jpeg") else "image/png"
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        content.append({
            "type": "image_url",
            "image_url": {"url": f"data:{mime};base64,{encoded}"},
        })
    return [{"role": "system", "content": system}, {"role": "user", "content": content}]


def parse_visual_feedback_response(text: str) -> tuple[str, Optional[str], Optional[str]]:
    text = text or ""
    decision_match = _NEEDS_FIX_RE.search(text)
    assessment_match = _ASSESSMENT_RE.search(text)
    json_match = _JSON_RE.search(text) or _FENCE_RE.search(text)
    assessment = assessment_match.group(1).strip() if assessment_match else None
    corrected_json = json_match.group(1).strip() if json_match else None

    if decision_match:
        decision = decision_match.group(1).upper()
        if decision == "NO":
            return "DONE", assessment, None
        if corrected_json:
            return "FIX", assessment, corrected_json
        return "MALFORMED", assessment or text[:500], None

    if corrected_json:
        return "FIX", assessment, corrected_json
    return "MALFORMED", text[:500], None
