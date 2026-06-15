#!/usr/bin/env python3
"""Analyze benchmark categories and Houdini generated workflow structure.

This is a system-level benchmark helper. It does not require Houdini. It reads:

- benchmark/categories/*_seed0 reference scripts and prompt files
- one or more text-to-3D report.json or model_response.txt files

The goal is to measure whether generated Houdini code is moving away from
primitive assembly and toward procedural SOP workflows.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


PRIMITIVE_SOPS = {
    "box",
    "sphere",
    "tube",
    "grid",
    "torus",
    "platonic",
    "circle",
    "line",
    "font",
}

SOP_FAMILIES: dict[str, set[str]] = {
    "curve_surface": {
        "curve",
        "line",
        "circle",
        "add",
        "resample",
        "carve",
        "convertline",
        "polywire",
        "sweep",
        "skin",
        "join",
        "ends",
        "fillet",
    },
    "extrude_bevel": {"polyextrude", "polybevel", "polyfill", "polycap"},
    "topology_cleanup": {
        "facet",
        "normal",
        "subdivide",
        "remesh",
        "divide",
        "triangulate2d",
        "clean",
        "dissolve",
        "edgecusp",
        "polydoctor",
        "measure",
        "connectivity",
        "fuse",
    },
    "deform_shape": {
        "bend",
        "twist",
        "lattice",
        "softxform",
        "edit",
        "mountain",
        "smooth",
        "peak",
        "ray",
        "shrinkwrap",
        "boolean",
        "clip",
    },
    "attribute_group": {
        "attribcreate",
        "attribtransfer",
        "attribpromote",
        "attribrename",
        "attribdelete",
        "attribwrangle",
        "pointwrangle",
        "primitivewrangle",
        "attribvop",
        "groupcreate",
        "groupcombine",
        "groupexpression",
        "groupdelete",
        "groupcopy",
        "blast",
        "name",
        "partition",
        "sort",
        "enumerate",
    },
    "copy_instance": {"copytopoints", "copyxform", "pack", "unpack", "matchsize"},
    "uv_projection": {"uvproject", "uvunwrap", "uvflatten", "uvlayout", "texture"},
    "vdb_volume": {
        "vdbfrompolygons",
        "vdbcombine",
        "vdbsmooth",
        "vdbsmoothsdf",
        "vdbreshape",
        "vdbactivate",
        "vdbanalysis",
        "convertvdb",
        "volume",
        "isooffset",
    },
    "look_output": {"color", "material", "merge", "switch", "null"},
}


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def _literal_str(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def extract_create_node_types(code: str) -> list[str]:
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return re.findall(r"createNode\(\s*['\"]([^'\"]+)['\"]", code)
    node_types: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if node.args:
            value = _literal_str(node.args[0])
            if isinstance(node.func, ast.Attribute) and node.func.attr == "createNode" and value:
                node_types.append(value.lower())
            if isinstance(node.func, ast.Name) and node.func.id in {
                "sop",
                "make_sop",
                "make_obj",
                "create_sop",
                "create_obj",
                "new_sop",
            } and value:
                node_types.append(value.lower())
    return node_types


def extract_houdini_code(path: Path) -> str:
    if path.name == "report.json":
        sibling_code = path.with_name("houdini_python_draft.py")
        if sibling_code.is_file():
            return _read(sibling_code)
    text = _read(path)
    if path.name == "report.json":
        data = json.loads(text)
        parsed = data.get("parsed_model") or {}
        if parsed.get("houdini_python_draft"):
            return str(parsed["houdini_python_draft"])
        content = str((data.get("model_result") or {}).get("content") or "")
    else:
        content = text
    try:
        payload = json.loads(content)
        return str(payload.get("houdini_python_draft") or content)
    except Exception:
        match = re.search(r"\{[\s\S]*\}", content)
        if match:
            try:
                payload = json.loads(match.group(0))
                return str(payload.get("houdini_python_draft") or content)
            except Exception:
                pass
    return content


def category_bucket(name: str) -> str:
    lower = name.removesuffix("_seed0").lower()
    if any(k in lower for k in ("leaf", "tree", "plant", "grass", "kelp", "wheat", "cactus", "moss", "bush", "flower", "succulent", "branch", "agave", "banana")):
        return "plant_nature"
    if any(k in lower for k in ("coral", "scallop", "nautilus", "crab", "bird", "snake", "herbivore", "beetle", "fish")):
        return "animal_organic"
    if any(k in lower for k in ("cabinet", "door", "shelf", "table", "chair", "sofa", "bed", "lamp", "desk")):
        return "furniture"
    if any(k in lower for k in ("kitchen", "oven", "dishwasher", "sink", "tap", "bathtub", "fridge", "bathroom")):
        return "appliance_room"
    if any(k in lower for k in ("stair", "pillar", "column", "panel", "countertop")):
        return "architecture"
    if any(k in lower for k in ("fruit", "bottle", "can", "cup", "jar", "plate", "basket", "lid", "book")):
        return "object_container"
    return "other"


def analyze_reference_categories(categories_dir: Path) -> dict[str, Any]:
    cases = sorted(path for path in categories_dir.iterdir() if path.is_dir())
    buckets = Counter(category_bucket(path.name) for path in cases)
    feature_sums: Counter[str] = Counter()
    examples_by_bucket: dict[str, list[str]] = defaultdict(list)
    per_case: list[dict[str, Any]] = []

    for case_dir in cases:
        script_path = case_dir / f"{case_dir.name}.py"
        script = _read(script_path) if script_path.is_file() else ""
        features = {
            "mesh_primitive_ops": script.count("bpy.ops.mesh.primitive"),
            "modifiers": script.count("modifiers.new"),
            "bmesh_ops": script.count("bmesh.ops"),
            "curve_mentions": len(re.findall(r"\bcurve\b", script, flags=re.IGNORECASE)),
            "numpy_mentions": script.count("np."),
            "loop_count": len(re.findall(r"\bfor\s+", script)),
            "function_defs": len(re.findall(r"^def\s+", script, flags=re.MULTILINE)),
        }
        for key, value in features.items():
            feature_sums[key] += value
        bucket = category_bucket(case_dir.name)
        if len(examples_by_bucket[bucket]) < 8:
            examples_by_bucket[bucket].append(case_dir.name)
        per_case.append({"case": case_dir.name, "bucket": bucket, **features})

    means = {
        key: round(value / len(cases), 3) if cases else 0
        for key, value in feature_sums.items()
    }
    return {
        "case_count": len(cases),
        "bucket_counts": dict(sorted(buckets.items())),
        "bucket_examples": dict(sorted(examples_by_bucket.items())),
        "reference_code_feature_means": means,
        "per_case": per_case,
    }


def analyze_houdini_output(path: Path) -> dict[str, Any]:
    code = extract_houdini_code(path)
    node_types = extract_create_node_types(code)
    sop_nodes = [
        node_type
        for node_type in node_types
        if node_type not in {"geo", "cam", "hlight", "subnet", "matnet"}
    ]
    primitive_count = sum(1 for node_type in sop_nodes if node_type in PRIMITIVE_SOPS)
    family_hits: dict[str, list[str]] = {}
    for family, members in SOP_FAMILIES.items():
        hits = sorted(set(node_type for node_type in sop_nodes if node_type in members))
        if hits:
            family_hits[family] = hits
    advanced_count = sum(
        1
        for node_type in sop_nodes
        if node_type not in PRIMITIVE_SOPS and node_type not in SOP_FAMILIES["look_output"]
    )
    create_network_box_count = code.count("createNetworkBox")
    set_position_count = code.count("setPosition(")
    unique_sops = sorted(set(sop_nodes))
    procedural_score = (
        min(len(family_hits), 6) * 2
        + min(advanced_count, 20) * 0.5
        + min(create_network_box_count, 4)
        - min(primitive_count, 20) * 0.25
    )
    return {
        "path": str(path),
        "node_count_total": len(node_types),
        "sop_node_count": len(sop_nodes),
        "unique_sop_count": len(unique_sops),
        "unique_sops": unique_sops,
        "primitive_sop_count": primitive_count,
        "advanced_sop_count": advanced_count,
        "primitive_ratio": round(primitive_count / len(sop_nodes), 3) if sop_nodes else None,
        "family_count": len(family_hits),
        "family_hits": family_hits,
        "create_network_box_count": create_network_box_count,
        "set_position_count": set_position_count,
        "procedural_workflow_score": round(procedural_score, 3),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--categories-dir",
        type=Path,
        default=Path("agent-benchmark/benchmark/categories"),
    )
    parser.add_argument(
        "--houdini-output",
        type=Path,
        action="append",
        default=[],
        help="Path to report.json or model_response.txt. Can be repeated.",
    )
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument(
        "--summary-only",
        action="store_true",
        help="Omit per-case benchmark details from stdout/output.",
    )
    args = parser.parse_args()

    benchmark_categories = analyze_reference_categories(args.categories_dir)
    if args.summary_only:
        benchmark_categories.pop("per_case", None)
    result: dict[str, Any] = {
        "benchmark_categories": benchmark_categories,
        "houdini_outputs": [analyze_houdini_output(path) for path in args.houdini_output],
    }
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
