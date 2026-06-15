#!/usr/bin/env python3
"""Static audit for generated Houdini modeling code."""

from __future__ import annotations

import ast
import json
import re
from dataclasses import dataclass, field
from typing import Any


@dataclass
class AuditIssue:
    rule_id: str
    severity: str
    message: str


@dataclass
class AuditResult:
    passed: bool
    blocking_issues: list[AuditIssue] = field(default_factory=list)
    warnings: list[AuditIssue] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "blocking_issues": [issue.__dict__ for issue in self.blocking_issues],
            "warnings": [issue.__dict__ for issue in self.warnings],
        }


def parse_model_json(content: str) -> dict[str, Any]:
    """Parse a model response expected to be a JSON object."""
    text = content.strip()
    if not text:
        raise ValueError("empty model response")
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{[\s\S]*\}", text)
        if not match:
            raise
        data = json.loads(match.group(0))
    if not isinstance(data, dict):
        raise ValueError("model response JSON must be an object")
    return data


def extract_houdini_python_draft(content: str) -> tuple[dict[str, Any], str]:
    data = parse_model_json(content)
    code = str(data.get("houdini_python_draft") or "").strip()
    if not code:
        raise ValueError("model response is missing houdini_python_draft")
    return data, code


def _issue(rule_id: str, message: str, severity: str = "blocking") -> AuditIssue:
    return AuditIssue(rule_id=rule_id, severity=severity, message=message)


def _string_constant(node: ast.AST) -> str | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def _created_node_type(call: ast.Call) -> str | None:
    if not isinstance(call.func, ast.Attribute) or call.func.attr != "createNode":
        return None
    if not call.args:
        return None
    return _string_constant(call.args[0])


def _has_dict_key_literal(code: str, dict_name: str, key: str) -> bool:
    patterns = (
        rf"{re.escape(dict_name)}\s*\[[\"']{re.escape(key)}[\"']\]",
        rf"\[[\"']{re.escape(dict_name)}[\"']\]\s*\[[\"']{re.escape(key)}[\"']\]",
        rf"[\"']{re.escape(key)}[\"']\s*:",
    )
    return any(re.search(pattern, code) for pattern in patterns)


def _destroy_calls_guarded(code: str, tree: ast.AST) -> list[str]:
    issues: list[str] = []
    lines = code.splitlines()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if not isinstance(node.func, ast.Attribute) or node.func.attr != "destroy":
            continue
        line_no = getattr(node, "lineno", 1)
        window_start = max(0, line_no - 8)
        window = "\n".join(lines[window_start:line_no])
        prior = "\n".join(lines[:line_no])
        if ".children()" in window and ".setUserData(OWNER_KEY, OWNER_VALUE)" in prior:
            continue
        if "userData(OWNER_KEY)" not in window or "OWNER_VALUE" not in window:
            issues.append(f"destroy() at line {line_no} is not visibly guarded by owner userData")
    return issues


def audit_houdini_code(code: str) -> AuditResult:
    blocking: list[AuditIssue] = []
    warnings: list[AuditIssue] = []

    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return AuditResult(
            passed=False,
            blocking_issues=[_issue("HMS-SYNTAX", f"Generated Houdini Python has syntax error: {exc}")],
        )

    lowered = code.lower()

    # HMS-000: ownership and cleanup safety, required by the execution system.
    if "import hou" not in code:
        blocking.append(_issue("HMS-000", "Generated code must import hou explicitly."))
    if "OWNER_KEY" not in code or "OWNER_VALUE" not in code:
        blocking.append(_issue("HMS-000", "Generated code must define OWNER_KEY and OWNER_VALUE."))
    if "fxhoudinimcp.owner" not in code:
        blocking.append(_issue("HMS-000", "OWNER_KEY must use the shared key 'fxhoudinimcp.owner'."))
    owner_literal = re.search(r"OWNER_VALUE\s*=\s*['\"]([^'\"]+)['\"]\s*(?:#.*)?$", code, re.MULTILINE)
    if not owner_literal:
        blocking.append(_issue("HMS-000", "OWNER_VALUE must be a fixed string literal, not a dynamic expression."))
    if "setUserData(OWNER_KEY, OWNER_VALUE)" not in code:
        blocking.append(_issue("HMS-000", "Generated current-run nodes must be marked with setUserData(OWNER_KEY, OWNER_VALUE)."))
    for msg in _destroy_calls_guarded(code, tree):
        blocking.append(_issue("HMS-000", msg))
    if ".size()" in code:
        blocking.append(_issue("HMS-COMPAT", "Do not call ParmTuple.size(); Houdini ParmTuple supports len(parm_tuple), not size()."))
    if re.search(r"_set_parm_tuple\([^,]+,\s*['\"](?:rad1|rad2|height|type|rows|cols)['\"]", code):
        blocking.append(_issue("HMS-COMPAT", "Scalar parameters such as rad1, rad2, height, type, rows, and cols must use parm().set(), not parmTuple().set()."))

    # HMS-001: cameras, lights, no-light review.
    for key in ("front", "side", "top", "perspective"):
        if not _has_dict_key_literal(code, "cameras", key):
            blocking.append(_issue("HMS-001", f"Structured cameras result must include {key}."))
    if not _has_dict_key_literal(code, "lights", "key"):
        blocking.append(_issue("HMS-001", "Structured lights result must include key."))
    if "no_light" not in lowered and "no-light" not in lowered:
        blocking.append(_issue("HMS-001", "Viewport validation mode must record no-light review."))
    if "boundingBox(" not in code and ".boundingBox" not in code:
        blocking.append(_issue("HMS-001", "Generated code must run a final camera framing pass based on the model bounding box."))
    if "orthowidth" not in lowered:
        blocking.append(_issue("HMS-001", "Orthographic review cameras must set orthowidth from the model framing size."))

    # HMS-002: no Python SOP/Python nodes.
    forbidden_node_types = {"python", "pythonsop"}
    unsupported_node_types = {"cone"}
    safe_node_types = {
        "add",
        "attribcreate",
        "attribdelete",
        "attribpromote",
        "attribrename",
        "attribtransfer",
        "attribvop",
        "attribwrangle",
        "bend",
        "blast",
        "boolean",
        "box",
        "carve",
        "circle",
        "clean",
        "clip",
        "color",
        "connectivity",
        "convertline",
        "convertvdb",
        "copyxform",
        "copytopoints",
        "curve",
        "dissolve",
        "divide",
        "edgecusp",
        "edit",
        "ends",
        "enumerate",
        "facet",
        "fillet",
        "font",
        "fuse",
        "geo",
        "grid",
        "groupcombine",
        "groupcopy",
        "groupcreate",
        "groupdelete",
        "groupexpression",
        "hlight",
        "isooffset",
        "join",
        "lattice",
        "line",
        "matchsize",
        "material",
        "measure",
        "merge",
        "mountain",
        "name",
        "normal",
        "null",
        "pack",
        "partition",
        "peak",
        "platonic",
        "polybevel",
        "polycap",
        "polydoctor",
        "polyextrude",
        "polyfill",
        "polywire",
        "pointwrangle",
        "primitivewrangle",
        "ray",
        "remesh",
        "resample",
        "shrinkwrap",
        "skin",
        "smooth",
        "softxform",
        "sort",
        "sphere",
        "subdivide",
        "sweep",
        "switch",
        "texture",
        "torus",
        "transform",
        "triangulate2d",
        "tube",
        "twist",
        "unpack",
        "uvflatten",
        "uvlayout",
        "uvproject",
        "uvunwrap",
        "vdbactivate",
        "vdbanalysis",
        "vdbcombine",
        "vdbfrompolygons",
        "vdbreshape",
        "vdbsmooth",
        "volume",
        "xform",
        "cam",
    }
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        node_type = _created_node_type(node)
        if node_type is None:
            continue
        normalized = node_type.lower()
        if normalized in forbidden_node_types or normalized.startswith("python::"):
            blocking.append(_issue("HMS-002", f"Forbidden Houdini Python node type created: {node_type}"))
        if normalized in unsupported_node_types:
            blocking.append(_issue("HMS-002", f"Unsupported or version-fragile Houdini node type created: {node_type}"))
        if normalized not in safe_node_types and normalized not in forbidden_node_types and not normalized.startswith("python::"):
            warnings.append(_issue("HMS-002", f"Node type should be verified for this Houdini version: {node_type}", "warning"))

    # HMS-003: isolate unrelated geo nodes by display flag only.
    if "hidden_existing_geo" not in code:
        blocking.append(_issue("HMS-003", "Generated code must record hidden_existing_geo."))
    if "setDisplayFlag(False)" not in code:
        blocking.append(_issue("HMS-003", "Generated code must hide unrelated geo nodes with setDisplayFlag(False)."))
    suspicious_non_owner_ops = ("setName(", "setUserData(", "bypass(")
    if "userData(OWNER_KEY) != OWNER_VALUE" in code:
        for op in suspicious_non_owner_ops:
            if op in code and op != "setUserData(":
                warnings.append(_issue("HMS-003", f"Check that {op} is not applied to non-owner nodes.", "warning"))

    # HMS-004: readable SOP network layout.
    if "createNetworkBox" not in code:
        blocking.append(_issue("HMS-004", "Generated SOP network must create named network boxes."))
    if "setComment" not in code:
        blocking.append(_issue("HMS-004", "Network boxes must have comments/names."))
    if "setPosition(" not in code:
        blocking.append(_issue("HMS-004", "Generated SOP nodes must be explicitly positioned with setPosition() for readable Network View layout."))
    placeholder_name_pattern = r"createNode\([^,\n]+,\s*['\"](?:test|temp|tmp|geo1|geo2|dwdwdw|asdf|qwer|aaaaa|bbbbb|xxxxx)['\"]"
    if re.search(placeholder_name_pattern, code, re.IGNORECASE):
        blocking.append(_issue("HMS-004", "Generated /obj and SOP node names must be semantic, not placeholder/random names."))
    if "OUT_" not in code:
        blocking.append(_issue("HMS-004", "Generated SOP network must create a final OUT_* node."))
    if "network_boxes" not in code:
        blocking.append(_issue("HMS-004", "Generated code must return network box names or paths."))

    return AuditResult(passed=not blocking, blocking_issues=blocking, warnings=warnings)
