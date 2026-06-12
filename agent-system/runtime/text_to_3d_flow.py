#!/usr/bin/env python3
"""Text-to-3D system flow.

This flow validates bridge/MCP connectivity, loads model configuration and
Houdini modeling rules, then calls the configured model API. It does not execute
generated Houdini code yet; code execution must wait for the modeling audit gate.
"""

from __future__ import annotations

import importlib.util
import base64
import json
import os
import re
import sys
import traceback
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[2]
SYSTEM_DIR = ROOT / "agent-system"
TOOLS_DIR = SYSTEM_DIR / "tools"
if str(SYSTEM_DIR) not in sys.path:
    sys.path.insert(0, str(SYSTEM_DIR))
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from model import model_api
from rules import rules_manager
from runtime import modeling_audit
from runtime import trace_repair
from runtime import visual_feedback


def _default_progress(message: str) -> None:
    print(message, flush=True)


def _env_int(name: str, default: int, minimum: int = 1) -> int:
    try:
        return max(minimum, int(os.environ.get(name, str(default))))
    except ValueError:
        return default


def _load_execution_flow():
    flow_path = SYSTEM_DIR / "runtime" / "execution_flow.py"
    spec = importlib.util.spec_from_file_location("agent_execution_flow", flow_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load execution flow: {flow_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _expand_env(value: Any) -> Any:
    if not isinstance(value, str):
        return value

    def repl(match: re.Match[str]) -> str:
        return os.environ.get(match.group(1), "")

    return re.sub(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}", repl, value)


def load_model_config(config_name: str) -> dict[str, Any]:
    config_path = SYSTEM_DIR / "config" / config_name
    if not config_path.suffix:
        config_path = config_path.with_suffix(".yaml")
    if not config_path.exists():
        raise FileNotFoundError(f"Missing model config: {config_path}")

    data = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Model config must be a YAML mapping: {config_path}")
    data = {key: _expand_env(value) for key, value in data.items()}
    model = str(data.get("model") or "")
    data.setdefault("provider", "gemini" if model.startswith("gemini") else "openai")
    data["config_path"] = str(config_path)
    return data


def _build_messages(prompt: str, rules_text: str) -> list[dict[str, str]]:
    system = (
        "You are the planning stage of a Houdini text-to-3D system. "
        "Do not execute tools. Do not assume final code is approved. "
        "Produce a concise JSON object only, with keys: task_understanding, "
        "retrieval_keywords, modeling_plan, audit_notes, houdini_python_draft. "
        "The houdini_python_draft may be a draft only and must obey the rules. "
        "The draft must include `import hou`, define `OWNER_KEY = 'fxhoudinimcp.owner'`, "
        "define a unique fixed string literal OWNER_VALUE such as 'text_to_3d_rocket_001' "
        "(do not compute it with uuid, time, string concatenation, or any dynamic expression), "
        "and mark every current-run /obj node with "
        "`setUserData(OWNER_KEY, OWNER_VALUE)` so cleanup can be owner-scoped. "
        "The draft must record `result['viewport_lighting_mode'] = 'no_light'`. "
        "Before creating model geometry, create four owned review cameras and return them "
        "as `result['cameras']` entries named exactly front, side, top, and perspective. "
        "The perspective camera should be a readable beauty/review camera, not a replacement "
        "for the orthographic front/side/top checks. After the final OUT node is connected, "
        "compute the final display geometry boundingBox(), derive center and size, and run "
        "a final camera framing pass: set front/side/top as orthographic cameras with "
        "orthowidth at least 1.35 times the relevant bounding-box extent, place each camera "
        "outside the bounding box along its viewing axis, and place the perspective camera "
        "far enough to see the full model with margin. "
        "Use conservative Houdini SOP node types known to exist across versions: "
        "box, sphere, tube, xform, merge, null, color, curve, polyextrude. "
        "Do not use createNode('cone'); make nose cones from sphere/tube/xform instead. "
        "For Houdini parameters: use parm('scalar').set(value) for scalar parms such as "
        "rad1, rad2, height, rows, cols, type; use parmTuple('t'/'s'/'r'/'size').set(tuple) "
        "only for tuple parms. Never call ParmTuple.size(); use len(parm_tuple). "
        "Check parm or parmTuple is not None before setting it. "
        "At /obj Network View level, explicitly setPosition() for the generated geo container, "
        "front/side/top/perspective cameras, and key light. Place the geo at the center/top, "
        "review cameras in a separate row or column, and lights separately so node labels never overlap. "
        "Use semantic task-related /obj names such as rocket_model, rocket_review_front_cam, "
        "rocket_review_perspective_cam, and rocket_key_light; never use placeholder names like test, geo1, dwdwdw, temp, or random letters. "
        "For Network View readability, every generated SOP node inside the geo container "
        "must call setPosition(hou.Vector2(x, y)) or setPosition((x, y)) with a clear "
        "module grid: separate Body, Nose, Window, Fins, Engine, Assembly, and Output "
        "into different columns/rows with at least about 2.0 horizontal units and 1.2 "
        "vertical units between nodes. Create network boxes after setting node positions. "
        "Do not rely on geo.layoutChildren() as the only layout operation."
    )
    if rules_text:
        system += "\n\n" + rules_text
    user = (
        "Text-to-3D prompt:\n"
        f"{prompt}\n\n"
        "Return a first-pass plan and Houdini Python draft for later audit. "
        "Do not include markdown fences."
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def call_model(prompt: str, config: dict[str, Any], rules_text: str) -> dict[str, Any]:
    messages = _build_messages(prompt, rules_text)
    return _call_model_messages(messages, config)


def call_model_audit_revision(
    prompt: str,
    config: dict[str, Any],
    rules_text: str,
    previous_content: str,
    audit_result: dict[str, Any],
) -> dict[str, Any]:
    system = (
        "You are revising a Houdini text-to-3D JSON response so it passes the static "
        "Houdini modeling audit. Return the same JSON object schema only. Do not use "
        "markdown fences. Fix every blocking issue exactly."
    )
    if rules_text:
        system += "\n\n" + rules_text
    user = (
        "Original text-to-3D prompt:\n"
        f"{prompt}\n\n"
        "Previous model response:\n"
        f"{previous_content}\n\n"
        "Audit result to fix:\n"
        f"{json.dumps(audit_result, ensure_ascii=False, indent=2)}\n\n"
        "Return corrected JSON only."
    )
    return _call_model_messages(
        [{"role": "system", "content": system}, {"role": "user", "content": user}],
        config,
    )


def call_model_execution_revision(
    prompt: str,
    config: dict[str, Any],
    rules_text: str,
    previous_content: str,
    execution_result: dict[str, Any],
    *,
    attempt_num: int,
    max_attempts: int,
) -> dict[str, Any]:
    messages = trace_repair.build_trace_repair_messages(
        prompt=prompt,
        previous_response=previous_content,
        execution_step=execution_result,
        rules_text=rules_text,
        attempt_num=attempt_num,
        max_attempts=max_attempts,
    )
    return _call_model_messages(messages, config)


def _call_model_messages(messages: list[dict[str, str]], config: dict[str, Any]) -> dict[str, Any]:
    provider = str(config.get("provider") or "openai").lower()
    model = str(config.get("model") or "")
    base_url = str(config.get("base_url") or config.get("api_url") or "")
    api_key = str(config.get("api_key") or "")
    timeout = float(config.get("timeout") or 300)
    if not api_key and provider not in ("ollama", "local"):
        raise RuntimeError(
            f"Missing API key for provider={provider}. Set it in {config.get('config_path')} "
            "or export the environment variable referenced by that config."
        )
    try:
        if provider == "anthropic":
            return model_api.chat_anthropic(messages, model, base_url, api_key, timeout)
        if provider == "gemini":
            return model_api.chat_gemini(messages, model, base_url, api_key, timeout)
        return model_api.chat_openai_compatible(messages, model, base_url, api_key, timeout)
    except Exception as exc:
        return {
            "ok": False,
            "content": "",
            "error": str(exc),
            "traceback": traceback.format_exc(),
        }


def _log_audit_blockers(log: Any, audit_result: dict[str, Any]) -> None:
    for index, issue in enumerate(audit_result.get("blocking_issues") or [], start=1):
        rule_id = issue.get("rule_id") or "UNKNOWN"
        message = issue.get("message") or issue
        log(f"[audit] blocker {index}: {rule_id} {message}")


def _log_model_content_head(log: Any, label: str, content: str, limit: int = 500) -> None:
    head = (content or "").replace("\n", "\\n")[:limit]
    if head:
        log(f"[model] {label} content_head={head}")


def call_visual_feedback(
    prompt: str,
    config: dict[str, Any],
    rules_text: str,
    previous_content: str,
    render_paths: list[Path],
    iter_num: int,
    max_iter: int,
) -> dict[str, Any]:
    messages = visual_feedback.build_visual_feedback_messages(
        prompt=prompt,
        previous_response=previous_content,
        render_paths=render_paths,
        iter_num=iter_num,
        max_iter=max_iter,
        rules_text=rules_text,
    )
    return _call_model_messages(messages, config)


def _post_api(api_url: str, function_name: str, kwargs: dict[str, Any], timeout: int = 180) -> dict[str, Any]:
    payload = json.dumps([function_name, [], kwargs]).encode("utf-8")
    body = urllib.parse.urlencode({"json": payload.decode("utf-8")}).encode("utf-8")
    req = urllib.request.Request(
        api_url,
        data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def execute_mcp(
    api_url: str,
    command: str,
    params: dict[str, Any] | None = None,
    request_id: str = "text-to-3d-flow",
    timeout: int = 180,
) -> dict[str, Any]:
    return _post_api(
        api_url,
        "mcp.execute",
        {"command": command, "params": params or {}, "request_id": f"{request_id}-{command}"},
        timeout=timeout,
    )


def _run_step(
    api_url: str,
    name: str,
    command: str,
    params: dict[str, Any] | None = None,
    timeout: int = 180,
) -> dict[str, Any]:
    try:
        result = execute_mcp(api_url, command, params, request_id=name, timeout=timeout)
        ok = result.get("status") == "success"
        data = result.get("data") or {}
        if command == "code.execute_python" and isinstance(data, dict):
            ok = ok and data.get("executed") is not False and not data.get("eval_error")
        return {
            "name": name,
            "command": command,
            "params": params or {},
            "ok": ok,
            "result": result,
        }
    except Exception as exc:
        return {
            "name": name,
            "command": command,
            "params": params or {},
            "ok": False,
            "error": str(exc),
            "traceback": traceback.format_exc(),
        }


def execute_houdini_draft(api_url: str, code: str) -> dict[str, Any]:
    return _run_step(
        api_url,
        "execute_houdini_python_draft",
        "code.execute_python",
        {"code": code, "return_expression": "result"},
        timeout=240,
    )


def post_execution_audit(api_url: str, owner_value: str) -> dict[str, Any]:
    code = f"""
import hou

OWNER_KEY = "fxhoudinimcp.owner"
OWNER_VALUE = {owner_value!r}
obj = hou.node("/obj")
owned = []
python_nodes = []
display_nodes = []
layout_issues = []
bad_names = []
camera_issues = []
if obj is not None:
    seen = set()
    candidates = []
    for candidate in list(obj.children()) + list(obj.allSubChildren()):
        path = candidate.path()
        if path in seen:
            continue
        seen.add(path)
        candidates.append(candidate)
    for node in candidates:
        if node.userData(OWNER_KEY) == OWNER_VALUE:
            item = {{"path": node.path(), "type": node.type().name()}}
            owned.append(item)
            node_type = item["type"].lower()
            if node_type == "python" or node_type == "pythonsop" or node_type.startswith("python::"):
                python_nodes.append(item)
            try:
                if node.isDisplayFlagSet():
                    display_nodes.append(item)
            except Exception:
                pass
            node_name = node.name().lower()
            if node.path().count("/") == 2:
                semantic_tokens = ("rocket", "model", "front", "side", "top", "perspective", "review", "cam", "camera", "light", "key")
                placeholder_names = {{"test", "temp", "tmp", "geo1", "geo2", "dwdwdw", "asdf", "qwer"}}
                repeated_placeholder = len(set(node_name.replace("_", ""))) <= 2 and len(node_name.replace("_", "")) >= 5
                if node_name in placeholder_names or repeated_placeholder or not any(token in node_name for token in semantic_tokens):
                    bad_names.append({{"path": node.path(), "name": node.name(), "type": node.type().name()}})
    owned_obj_nodes = [node for node in obj.children() if node.userData(OWNER_KEY) == OWNER_VALUE]
    obj_positioned = []
    for node in owned_obj_nodes:
        try:
            pos = node.position()
            obj_positioned.append((node.path(), float(pos.x()), float(pos.y())))
        except Exception:
            layout_issues.append({{"type": "obj_missing_position", "path": node.path()}})
    for index, left in enumerate(obj_positioned):
        for right in obj_positioned[index + 1:]:
            if abs(left[1] - right[1]) < 4.50 and abs(left[2] - right[2]) < 1.20:
                layout_issues.append({{
                    "type": "crowded_obj_nodes",
                    "left": left[0],
                    "right": right[0],
                    "left_position": [left[1], left[2]],
                    "right_position": [right[1], right[2]],
                }})
                break
        if len(layout_issues) >= 10:
            break
    owned_geo_nodes = [node for node in candidates if node.userData(OWNER_KEY) == OWNER_VALUE and node.type().name() == "geo"]
    model_center = None
    model_size = None
    for geo_node in owned_geo_nodes:
        try:
            display = geo_node.displayNode()
            geometry = display.geometry() if display is not None else None
            if geometry is None:
                continue
            bbox = geometry.boundingBox()
            minv = bbox.minvec()
            maxv = bbox.maxvec()
            model_center = (
                (float(minv.x()) + float(maxv.x())) * 0.5,
                (float(minv.y()) + float(maxv.y())) * 0.5,
                (float(minv.z()) + float(maxv.z())) * 0.5,
            )
            model_size = (
                max(float(maxv.x()) - float(minv.x()), 0.01),
                max(float(maxv.y()) - float(minv.y()), 0.01),
                max(float(maxv.z()) - float(minv.z()), 0.01),
            )
            break
        except Exception as exc:
            camera_issues.append({{"type": "bbox_error", "geo": geo_node.path(), "error": str(exc)}})
    if model_center is None or model_size is None:
        camera_issues.append({{"type": "missing_model_bbox"}})
    else:
        max_dim = max(model_size)
        cameras = [
            node for node in obj.children()
            if node.userData(OWNER_KEY) == OWNER_VALUE and node.type().name() == "cam"
        ]
        def check_camera(label, axis_index, relevant_extent):
            matches = [node for node in cameras if label in node.name().lower()]
            if not matches:
                camera_issues.append({{"type": "missing_camera", "camera": label}})
                return
            cam = matches[0]
            try:
                t = cam.parmTuple("t").eval()
                projection = cam.parm("projection").eval() if cam.parm("projection") is not None else None
                orthowidth = cam.parm("orthowidth").eval() if cam.parm("orthowidth") is not None else 0.0
                axis_distance = abs(float(t[axis_index]) - model_center[axis_index])
                if projection != 1:
                    camera_issues.append({{"type": "orthographic_required", "camera": cam.path(), "projection": projection}})
                if float(orthowidth) < relevant_extent * 1.30:
                    camera_issues.append({{
                        "type": "orthowidth_too_small",
                        "camera": cam.path(),
                        "orthowidth": float(orthowidth),
                        "required": relevant_extent * 1.30,
                    }})
                if axis_distance < max_dim * 1.15:
                    camera_issues.append({{
                        "type": "camera_too_close",
                        "camera": cam.path(),
                        "axis_distance": axis_distance,
                        "required": max_dim * 1.15,
                    }})
            except Exception as exc:
                camera_issues.append({{"type": "camera_check_error", "camera": cam.path(), "error": str(exc)}})
        check_camera("front", 2, max(model_size[0], model_size[1]))
        check_camera("side", 0, max(model_size[2], model_size[1]))
        check_camera("top", 1, max(model_size[0], model_size[2]))
        perspective_matches = [node for node in cameras if "perspective" in node.name().lower()]
        if not perspective_matches:
            camera_issues.append({{"type": "missing_camera", "camera": "perspective"}})
        else:
            cam = perspective_matches[0]
            try:
                t = cam.parmTuple("t").eval()
                distance = (
                    (float(t[0]) - model_center[0]) ** 2
                    + (float(t[1]) - model_center[1]) ** 2
                    + (float(t[2]) - model_center[2]) ** 2
                ) ** 0.5
                if distance < max_dim * 1.80:
                    camera_issues.append({{
                        "type": "perspective_camera_too_close",
                        "camera": cam.path(),
                        "distance": distance,
                        "required": max_dim * 1.80,
                    }})
            except Exception as exc:
                camera_issues.append({{"type": "camera_check_error", "camera": cam.path(), "error": str(exc)}})
    for geo_node in owned_geo_nodes:
        sop_nodes = [
            child for child in geo_node.children()
            if child.userData(OWNER_KEY) == OWNER_VALUE
        ]
        positioned = []
        for child in sop_nodes:
            try:
                pos = child.position()
                positioned.append((child.path(), float(pos.x()), float(pos.y())))
            except Exception:
                layout_issues.append({{"type": "missing_position", "path": child.path()}})
        for index, left in enumerate(positioned):
            for right in positioned[index + 1:]:
                if abs(left[1] - right[1]) < 1.25 and abs(left[2] - right[2]) < 0.70:
                    layout_issues.append({{
                        "type": "crowded_nodes",
                        "left": left[0],
                        "right": right[0],
                        "left_position": [left[1], left[2]],
                        "right_position": [right[1], right[2]],
                    }})
                    break
            if len(layout_issues) >= 10:
                break
        if len(sop_nodes) >= 6:
            xs = [item[1] for item in positioned]
            ys = [item[2] for item in positioned]
            if xs and ys and (max(xs) - min(xs) < 4.0 or max(ys) - min(ys) < 2.5):
                layout_issues.append({{
                    "type": "layout_extent_too_small",
                    "geo": geo_node.path(),
                    "node_count": len(sop_nodes),
                    "extent": [max(xs) - min(xs), max(ys) - min(ys)],
                }})
post_audit = {{
    "owner_key": OWNER_KEY,
    "owner_value": OWNER_VALUE,
    "owned_node_count": len(owned),
    "owned_nodes": owned,
    "display_nodes": display_nodes,
    "python_nodes": python_nodes,
    "layout_issues": layout_issues,
    "bad_names": bad_names,
    "camera_issues": camera_issues,
    "owned_geo_count": len([item for item in owned if item["type"] == "geo"]),
    "owned_sop_count": len([item for item in owned if item["path"].count("/") >= 3]),
    "owned_out_count": len([item for item in owned if item["path"].split("/")[-1].startswith("OUT_")]),
    "passed": (
        len(owned) > 0
        and len([item for item in owned if item["type"] == "geo"]) > 0
        and len([item for item in owned if item["path"].count("/") >= 3]) > 0
        and len([item for item in owned if item["path"].split("/")[-1].startswith("OUT_")]) > 0
        and len(display_nodes) > 0
        and len(python_nodes) == 0
        and len(layout_issues) == 0
        and len(bad_names) == 0
        and len(camera_issues) == 0
    ),
}}
"""
    return _run_step(
        api_url,
        "post_execution_audit",
        "code.execute_python",
        {"code": code, "return_expression": "post_audit"},
        timeout=120,
    )


def _save_capture_image(step: dict[str, Any], fallback_path: Path) -> Path | None:
    data = ((step.get("result") or {}).get("data") or {})
    output_path = Path(data.get("output_path") or fallback_path)
    image_base64 = data.get("image_base64")
    if image_base64:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(base64.b64decode(image_base64))
    return output_path if output_path.is_file() else None


def _first_owned_geo_path(post_audit_step: dict[str, Any] | None) -> str | None:
    post_return = ((((post_audit_step or {}).get("result") or {}).get("data") or {}).get("return_value") or {})
    for item in post_return.get("owned_nodes") or []:
        if item.get("type") == "geo":
            return item.get("path")
    return None


def capture_review_views(
    api_url: str,
    out_dir: Path,
    execution_return: dict[str, Any],
    post_audit_step: dict[str, Any] | None,
) -> tuple[list[Path], list[dict[str, Any]]]:
    renders_dir = out_dir / "renders"
    renders_dir.mkdir(parents=True, exist_ok=True)
    steps: list[dict[str, Any]] = []
    paths: list[Path] = []

    display_step = _run_step(
        api_url,
        "set_viewport_display_review",
        "viewport.set_viewport_display",
        {"display_mode": "smooth_wire"},
    )
    steps.append(display_step)

    cameras = execution_return.get("cameras") if isinstance(execution_return, dict) else {}
    if isinstance(cameras, dict):
        for name in ("front", "side", "top", "perspective"):
            camera_path = cameras.get(name)
            if not camera_path:
                continue
            steps.append(_run_step(
                api_url,
                f"set_viewport_camera_{name}",
                "viewport.set_viewport_camera",
                {"camera_path": camera_path},
            ))
            capture_path = renders_dir / f"{name}.jpg"
            capture_step = _run_step(
                api_url,
                f"capture_view_{name}",
                "viewport.capture_screenshot",
                {"output_path": str(capture_path)},
                timeout=180,
            )
            steps.append(capture_step)
            saved = _save_capture_image(capture_step, capture_path)
            if saved:
                paths.append(saved)

    geo_path = _first_owned_geo_path(post_audit_step)
    if geo_path:
        network_path = renders_dir / "network_view.jpg"
        network_step = _run_step(
            api_url,
            "capture_network_view",
            "viewport.capture_network_editor",
            {"output_path": str(network_path), "node_path": geo_path},
            timeout=180,
        )
        steps.append(network_step)
        saved = _save_capture_image(network_step, network_path)
        if saved:
            paths.append(saved)
    return paths, steps


def cleanup_owned_nodes(api_url: str, owner_value: str) -> dict[str, Any]:
    code = f"""
import hou

OWNER_KEY = "fxhoudinimcp.owner"
OWNER_VALUE = {owner_value!r}
deleted = []
obj = hou.node("/obj")
if obj is not None:
    for node in list(obj.children()):
        if node.userData(OWNER_KEY) == OWNER_VALUE:
            deleted.append(node.path())
            node.destroy()
cleanup_result = {{"owner_value": OWNER_VALUE, "deleted": deleted}}
"""
    return _run_step(
        api_url,
        "cleanup_owned_nodes",
        "code.execute_python",
        {"code": code, "return_expression": "cleanup_result"},
        timeout=120,
    )


def _owner_value_from_code(code: str) -> str | None:
    match = re.search(r"OWNER_VALUE\s*=\s*['\"]([^'\"]+)['\"]", code)
    return match.group(1) if match else None


def _audit_content(content: str) -> tuple[dict[str, Any] | None, str, dict[str, Any]]:
    try:
        parsed, code = modeling_audit.extract_houdini_python_draft(content)
        audit = modeling_audit.audit_houdini_code(code).to_dict()
        return parsed, code, audit
    except Exception as exc:
        return None, "", {
            "passed": False,
            "blocking_issues": [
                {"rule_id": "HMS-PARSE", "severity": "blocking", "message": str(exc)}
            ],
            "warnings": [],
        }


def run_text_to_3d_flow(
    prompt: str,
    config_name: str = "gpt_5_4_mini.yaml",
    progress: Any = None,
) -> dict[str, Any]:
    log = progress or _default_progress
    log("[flow] text_to_3d started")
    log(f"[input] prompt={prompt}")
    log(f"[config] model_config={config_name}")

    log("[bridge] preparing execution project and validating bridge/MCP")
    execution_flow = _load_execution_flow()
    execution_context = execution_flow.prepare_execution("text_to_3d_smoke_test", mode="project")
    out_dir = Path(execution_context["outputs_dir"]) / "text_to_3d_smoke"
    out_dir.mkdir(parents=True, exist_ok=True)
    bridge_validation = execution_context.get("bridge_validation") or {}
    log(f"[bridge] validation ok={bridge_validation.get('ok')} log={bridge_validation.get('log')}")

    log("[rules] loading system/user rules")
    config = load_model_config(config_name)
    rules_text = rules_manager.get_rules_for_prompt()
    log(f"[rules] injected={bool(rules_text)}")

    model_attempts: list[dict[str, Any]] = []
    log(f"[model] attempt 1 initial_generation model={config.get('model')}")
    model_result = call_model(prompt, config, rules_text)
    model_attempts.append({"attempt": 1, "purpose": "initial_generation", "result": model_result})
    log(f"[model] attempt 1 ok={model_result.get('ok')} chars={len(model_result.get('content') or '')}")
    if not model_result.get("ok"):
        log(f"[model] attempt 1 initial_generation error={model_result.get('error')}")

    parsed_model: dict[str, Any] | None = None
    draft_code = ""
    audit_result: dict[str, Any]
    log("[audit] static audit attempt 1")
    parsed_model, draft_code, audit_result = _audit_content(str(model_result.get("content") or ""))
    log(f"[audit] passed={audit_result.get('passed')} blocking={len(audit_result.get('blocking_issues') or [])}")
    if not audit_result.get("passed"):
        _log_audit_blockers(log, audit_result)
        _log_model_content_head(log, "attempt 1 initial_generation", str(model_result.get("content") or ""))
    if not model_result.get("ok"):
        log("[audit] skipped model audit_revision: initial model API call failed, so there is no valid response to revise")
    elif not audit_result.get("passed"):
        log("[audit] failed; requesting model audit_revision")
        revision = call_model_audit_revision(
            prompt,
            config,
            rules_text,
            str(model_result.get("content") or ""),
            audit_result,
        )
        model_attempts.append({"attempt": 2, "purpose": "audit_revision", "result": revision})
        log(f"[model] attempt 2 audit_revision ok={revision.get('ok')} chars={len(revision.get('content') or '')}")
        if not revision.get("ok"):
            log(f"[model] attempt 2 audit_revision error={revision.get('error')}")
        revised_parsed, revised_code, revised_audit = _audit_content(str(revision.get("content") or ""))
        model_result = revision
        parsed_model = revised_parsed
        draft_code = revised_code
        audit_result = revised_audit
        log(f"[audit] revision passed={audit_result.get('passed')} blocking={len(audit_result.get('blocking_issues') or [])}")
        if not audit_result.get("passed"):
            _log_audit_blockers(log, audit_result)
            _log_model_content_head(log, "attempt 2 audit_revision", str(revision.get("content") or ""))

    api_url = str(execution_context.get("mcp_api_url") or "http://localhost:8100/api")
    execute_step: dict[str, Any] | None = None
    execution_attempts: list[dict[str, Any]] = []
    post_audit_step: dict[str, Any] | None = None
    capture_steps: list[dict[str, Any]] = []
    render_paths: list[Path] = []
    visual_feedback_history: list[dict[str, Any]] = []
    cleanup_steps: list[dict[str, Any]] = []
    execution_blocked = not audit_result.get("passed")
    visual_feedback_enabled = os.environ.get("TEXT_TO_3D_ENABLE_VISUAL_FEEDBACK", "1") == "1"
    max_trace_attempts = _env_int("TEXT_TO_3D_TRACE_ATTEMPTS", 5)
    max_visual_iters = _env_int("TEXT_TO_3D_VISUAL_FEEDBACK_ITERS", 5)

    def execute_current_with_trace_repair(reason: str) -> None:
        nonlocal execute_step, post_audit_step, parsed_model, draft_code, audit_result, model_result
        nonlocal render_paths, capture_steps
        owner_value = _owner_value_from_code(draft_code)
        for execution_attempt in range(1, max_trace_attempts + 1):
            log(f"[mcp] {reason} execution attempt {execution_attempt}/{max_trace_attempts}")
            execute_step = execute_houdini_draft(api_url, draft_code)
            execution_attempts.append({"attempt": execution_attempt, "reason": reason, "step": execute_step})
            log(f"[mcp] {reason} execution attempt {execution_attempt} ok={execute_step.get('ok')}")
            if execute_step.get("ok"):
                break
            if owner_value:
                log(f"[cleanup] execution failed; cleaning owned nodes owner={owner_value}")
                cleanup_steps.append(cleanup_owned_nodes(api_url, owner_value))
            if execution_attempt >= max_trace_attempts:
                break
            log(f"[trace] repair attempt {execution_attempt + 1}/{max_trace_attempts}")
            revision = call_model_execution_revision(
                prompt,
                config,
                rules_text,
                str(model_result.get("content") or ""),
                execute_step,
                attempt_num=execution_attempt + 1,
                max_attempts=max_trace_attempts,
            )
            model_attempts.append({"attempt": len(model_attempts) + 1, "purpose": "execution_revision", "result": revision})
            log(f"[trace] model repair ok={revision.get('ok')} chars={len(revision.get('content') or '')}")
            revised_parsed, revised_code, revised_audit = _audit_content(str(revision.get("content") or ""))
            model_result = revision
            parsed_model = revised_parsed
            draft_code = revised_code
            audit_result = revised_audit
            log(f"[audit] trace repair static audit passed={audit_result.get('passed')} blocking={len(audit_result.get('blocking_issues') or [])}")
            if not audit_result.get("passed"):
                execute_step = {
                    "name": "execute_houdini_python_draft",
                    "ok": False,
                    "blocked": True,
                    "error": "execution revision did not pass static audit",
                    "audit": audit_result,
                }
                break
            owner_value = _owner_value_from_code(draft_code)

        if execute_step and execute_step.get("ok") and owner_value:
            log("[post-audit] checking generated Houdini nodes and structural constraints")
            post_audit_step = post_execution_audit(api_url, owner_value)
            post_return = (((post_audit_step.get("result") or {}).get("data") or {}).get("return_value") or {})
            log(
                "[post-audit] structural "
                f"ok={post_audit_step.get('ok')} passed={post_return.get('passed')} "
                f"owned_nodes={post_return.get('owned_node_count')} "
                f"layout_issues={len(post_return.get('layout_issues') or [])} "
                f"bad_names={len(post_return.get('bad_names') or [])} "
                f"camera_issues={len(post_return.get('camera_issues') or [])}"
            )
            if post_audit_step.get("ok") and post_return.get("passed"):
                execution_return = (((execute_step.get("result") or {}).get("data") or {}).get("return_value") or {})
                log("[capture] capturing front/side/top/perspective/network review views")
                render_paths, new_capture_steps = capture_review_views(api_url, out_dir, execution_return, post_audit_step)
                capture_steps.extend(new_capture_steps)
                log(f"[capture] captured={len(render_paths)}")
            else:
                log("[post-audit] failed: generated scene has no owned displayable nodes or contains forbidden nodes")
                if owner_value:
                    log(f"[cleanup] post-audit failed; cleaning owned nodes owner={owner_value}")
                    cleanup_steps.append(cleanup_owned_nodes(api_url, owner_value))
                repair_signal = {
                    "ok": False,
                    "command": "post_execution_audit",
                    "result": post_audit_step.get("result") if post_audit_step else None,
                    "diagnostic": "Generated scene executed but post-audit failed. Ensure OWNER_VALUE is a fixed string literal, every generated /obj node is marked with setUserData, the final OUT node is display/render flagged, visible geometry is connected to OUT, /obj nodes have semantic task-related names and explicit separated setPosition() layout, the SOP Network View is readable, and cameras are reframed after geometry creation from the final display geometry bounding box: front/side/top must be orthographic with enough orthowidth and distance, and perspective must be far enough to see the full model.",
                }
                log("[trace] repair after post-audit failure")
                revision = call_model_execution_revision(
                    prompt,
                    config,
                    rules_text,
                    str(model_result.get("content") or ""),
                    repair_signal,
                    attempt_num=1,
                    max_attempts=1,
                )
                model_attempts.append({"attempt": len(model_attempts) + 1, "purpose": "post_audit_revision", "result": revision})
                revised_parsed, revised_code, revised_audit = _audit_content(str(revision.get("content") or ""))
                model_result = revision
                parsed_model = revised_parsed
                draft_code = revised_code
                audit_result = revised_audit
                log(f"[audit] post-audit revision static audit passed={audit_result.get('passed')} blocking={len(audit_result.get('blocking_issues') or [])}")
                if audit_result.get("passed"):
                    execute_current_with_trace_repair("post_audit_revision")

    if not execution_blocked:
        execute_current_with_trace_repair("initial")
        if not visual_feedback_enabled:
            log(
                "[visual] skipped: TEXT_TO_3D_ENABLE_VISUAL_FEEDBACK=0 disabled visual feedback. "
                "By default this flow sends front/side/top/perspective/network screenshots "
                f"to the model API and runs up to {max_visual_iters} visual feedback iterations; "
                "each NEEDS_FIX response cleans the current owned scene, rebuilds, recaptures "
                "views, and starts the next visual iteration."
            )
        for visual_iter in range(1, max_visual_iters + 1) if visual_feedback_enabled else []:
            if not execute_step or not execute_step.get("ok") or not render_paths:
                log("[visual] skipped: no successful execution captures available")
                break
            log(f"[visual] iteration {visual_iter}/{max_visual_iters} start")
            visual_result = call_visual_feedback(
                prompt,
                config,
                rules_text,
                str(model_result.get("content") or ""),
                render_paths,
                visual_iter,
                max_visual_iters,
            )
            decision, assessment, corrected_json = visual_feedback.parse_visual_feedback_response(
                str(visual_result.get("content") or "")
            )
            visual_entry = {
                "iter": visual_iter,
                "decision": decision,
                "assessment": assessment,
                "result": visual_result,
                "render_paths": [str(path) for path in render_paths],
            }
            visual_feedback_history.append(visual_entry)
            log(f"[visual] iteration {visual_iter} decision={decision}")
            if decision == "DONE":
                break
            if decision != "FIX" or not corrected_json:
                log("[visual] stopping: malformed visual feedback response")
                break

            owner_value = _owner_value_from_code(draft_code)
            if owner_value:
                log(f"[cleanup] visual fix requested; cleaning previous owner={owner_value}")
                cleanup_steps.append(cleanup_owned_nodes(api_url, owner_value))

            model_result = {"ok": True, "content": corrected_json}
            model_attempts.append({"attempt": len(model_attempts) + 1, "purpose": "visual_feedback_revision", "result": model_result})
            parsed_model, draft_code, audit_result = _audit_content(corrected_json)
            log(f"[audit] visual revision static audit passed={audit_result.get('passed')} blocking={len(audit_result.get('blocking_issues') or [])}")
            if not audit_result.get("passed"):
                break
            execute_current_with_trace_repair(f"visual_iter_{visual_iter}")
    else:
        log("[mcp] skipped: static audit did not pass")

    steps = [
        {"name": "prepare_execution", "ok": True},
        {"name": "load_rules", "ok": bool(rules_text)},
        {"name": "call_model_api", "ok": bool(model_result.get("ok"))},
        {"name": "audit_houdini_python_draft", "ok": bool(audit_result.get("passed"))},
    ]
    if execution_blocked:
        steps.append({
            "name": "mcp_code_execution",
            "ok": False,
            "blocked": True,
            "detail": "MCP execution blocked because static audit did not pass",
        })
    else:
        steps.append(execute_step or {"name": "mcp_code_execution", "ok": False, "error": "execution did not run"})
        steps.extend(cleanup_steps)
        if post_audit_step:
            post_return = (((post_audit_step.get("result") or {}).get("data") or {}).get("return_value") or {})
            post_ok = bool(post_audit_step.get("ok")) and bool(post_return.get("passed"))
            step = dict(post_audit_step)
            step["ok"] = post_ok
            steps.append(step)
        steps.extend(capture_steps)
        if not visual_feedback_enabled:
            steps.append({
                "name": "visual_feedback",
                "ok": False,
                "skipped": True,
                "detail": (
                    "Visual feedback did not run because TEXT_TO_3D_ENABLE_VISUAL_FEEDBACK=0. "
                    "Unset it or set it to 1 to send captured front/side/top/perspective/network screenshots to the model API."
                ),
            })
        elif not visual_feedback_history:
            steps.append({
                "name": "visual_feedback",
                "ok": False,
                "skipped": True,
                "detail": "Visual feedback was enabled but no visual feedback iteration ran.",
            })
        for entry in visual_feedback_history:
            is_final_visual_entry = entry is visual_feedback_history[-1]
            steps.append({
                "name": f"visual_feedback_iter_{entry.get('iter')}",
                "ok": entry.get("decision") in ("DONE", "FIX"),
                "decision": entry.get("decision"),
                "intermediate": not is_final_visual_entry,
            })
        if visual_feedback_enabled and visual_feedback_history:
            final_visual = visual_feedback_history[-1]
            steps.append({
                "name": "visual_feedback_final",
                "ok": final_visual.get("decision") == "DONE",
                "decision": final_visual.get("decision"),
            })

    report = {
        "started_at": datetime.now().isoformat(timespec="seconds"),
        "task": "text_to_3d",
        "prompt": prompt,
        "model_config": {
            "provider": config.get("provider"),
            "model": config.get("model"),
            "config_path": config.get("config_path"),
        },
        "execution_context": execution_context,
        "rules_injected": bool(rules_text),
        "model_result": model_result,
        "model_attempts": model_attempts,
        "parsed_model": parsed_model,
        "audit": audit_result,
        "mcp_execution": execute_step,
        "mcp_execution_attempts": execution_attempts,
        "cleanup_steps": cleanup_steps,
        "post_execution_audit": post_audit_step,
        "capture_steps": capture_steps,
        "visual_feedback": visual_feedback_history,
        "steps": steps,
    }
    report_path = out_dir / "report.json"
    response_path = out_dir / "model_response.txt"
    draft_path = out_dir / "houdini_python_draft.py"
    audit_path = out_dir / "audit.json"
    failed = [step for step in report["steps"] if not step.get("ok")]
    report["summary"] = {
        "passed": len(report["steps"]) - len(failed),
        "failed": len(failed),
        "total": len(report["steps"]),
    }
    report["artifacts"] = {
        "report": str(report_path),
        "model_response": str(response_path),
        "houdini_python_draft": str(draft_path),
        "audit": str(audit_path),
        "renders_dir": str(out_dir / "renders"),
    }
    response_path.write_text(str(model_result.get("content") or ""), encoding="utf-8")
    draft_path.write_text(draft_code, encoding="utf-8")
    audit_path.write_text(json.dumps(audit_result, ensure_ascii=False, indent=2), encoding="utf-8")
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    log(f"[report] {report_path}")
    log(f"[summary] passed={report['summary']['passed']} failed={report['summary']['failed']} total={report['summary']['total']}")
    return report
