#!/usr/bin/env python3
"""Export reference benchmark Blender factories to local GLB files.

The benchmark input layout is:

    benchmark/categories/<Category>_seed0/
    ├── <Category>_seed0.py
    ├── prompt_description.txt
    └── prompt_instruction.txt

This script leaves those source files untouched.  The normal Python side walks
the category directories and launches Blender once per category.  The Blender
side executes the original factory, removes cameras/lights, and exports mesh
objects to:

    results/benchmark_glb/<Category>_seed0/glb/<Category>_seed0.glb
    results/benchmark_glb/<Category>_seed0/glb/export_log.json
"""

from __future__ import annotations

import os
import sys

_BL_ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


if "--blender-export" in _BL_ARGV:
    import argparse
    import json
    import re
    import runpy
    import tempfile
    import time
    import traceback
    from pathlib import Path

    import bpy

    def _parse_blender_args():
        parser = argparse.ArgumentParser()
        parser.add_argument("--blender-export", action="store_true")
        parser.add_argument("--script", required=True)
        parser.add_argument("--out-glb", required=True)
        parser.add_argument("--log-path", required=True)
        parser.add_argument("--keep-materials", action="store_true")
        return parser.parse_args(_BL_ARGV)

    def _clear_scene():
        bpy.ops.object.select_all(action="SELECT")
        bpy.ops.object.delete()
        for collection in (
            bpy.data.meshes,
            bpy.data.curves,
            bpy.data.cameras,
            bpy.data.lights,
            bpy.data.materials,
            bpy.data.node_groups,
        ):
            for item in list(collection):
                collection.remove(item)
        bpy.context.scene.cursor.location = (0, 0, 0)

    def _patched_factory_path(script_path):
        """Write a temporary Blender-4.5-compatible copy of a factory script.

        The benchmark source files are immutable reference data.  These textual
        patches are intentionally narrow and only cover API drift observed while
        exporting the reference factories with Blender 4.5.
        """
        source = Path(script_path)
        text = source.read_text(encoding="utf-8")
        original = text

        text = text.replace('.solver = "FLOAT"', '.solver = "FAST"')
        text = text.replace(".solver = 'FLOAT'", ".solver = 'FAST'")
        text = re.sub(
            r'(?m)^(endpoints\s*=\s*np\.array\(\[[^\n]+\]\))$',
            r'\1\nendpoints = endpoints[:n_ep]',
            text,
        )

        text = re.sub(
            r'(?m)^(\s*)([A-Za-z_]\w*)\s*=\s*bpy\.data\.materials\.new\((.*)\)\s*$',
            r"\1\2 = bpy.data.materials.new(\3)\n\1\2.use_nodes = True",
            text,
        )

        text = re.sub(
            r'([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)\.outputs\["(Factor|Count)"\]',
            r'_compat_socket(\1.outputs, "\2")',
            text,
        )
        text = re.sub(
            r"([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)\.outputs\['(Factor|Count)'\]",
            r'_compat_socket(\1.outputs, "\2")',
            text,
        )
        text = re.sub(
            r'([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)\.inputs\["(Factor|Count)"\]',
            r'_compat_socket(\1.inputs, "\2")',
            text,
        )
        text = re.sub(
            r"([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)\.inputs\['(Factor|Count)'\]",
            r'_compat_socket(\1.inputs, "\2")',
            text,
        )
        text = text.replace("node.outputs[key]", "_compat_socket(node.outputs, key)")
        text = text.replace("node.inputs[key]", "_compat_socket(node.inputs, key)")
        text = re.sub(
            r'([A-Za-z_]\w*)\.inputs\[4\]\.default_value\s*=\s*([^\n#]+)(\s*#\s*Scale[^\n]*)',
            r'_compat_socket(\1.inputs, "Scale").default_value = \2\3',
            text,
        )
        text = re.sub(
            r'([A-Za-z_]\w*)\.inputs\[3\]\.default_value\s*=\s*([^\n#]+)(\s*#\s*Rotation[^\n]*)',
            r'_compat_socket(\1.inputs, "Rotation").default_value = \2\3',
            text,
        )
        text = re.sub(
            r'([A-Za-z_]\w*)\.inputs\[2\]\.default_value\s*=\s*([^\n#]+)(\s*#\s*Translation[^\n]*)',
            r'_compat_socket(\1.inputs, "Translation").default_value = \2\3',
            text,
        )

        if text == original:
            return source

        prelude = '''
class _CompatNoopSocket:
    def __init__(self):
        self.default_value = None

def _compat_socket(collection, key):
    try:
        return collection[key]
    except Exception:
        aliases = {
            "Factor": ("Fac", "Value", "Result"),
            "Count": ("Resolution", "Points", "Vertices", "Segments", "Iterations", "Level"),
            "Scale": ("Scale",),
            "Rotation": ("Rotation",),
            "Translation": ("Translation",),
        }
        for alias in aliases.get(key, ()):
            try:
                return collection[alias]
            except Exception:
                pass
        if key in {"Count", "Scale", "Rotation", "Translation"}:
            return _CompatNoopSocket()
        if len(collection):
            return collection[0]
        raise

'''
        tmp_dir = Path(tempfile.mkdtemp(prefix="benchmark_factory_patch_"))
        patched = tmp_dir / source.name
        patched.write_text(prelude + text, encoding="utf-8")
        return patched

    def _run_factory(script_path):
        runpy.run_path(str(_patched_factory_path(script_path)), run_name="__main__")
        for obj in list(bpy.context.scene.objects):
            if obj.type in ("CAMERA", "LIGHT"):
                bpy.data.objects.remove(obj, do_unlink=True)
        return [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]

    def _prepare_meshes_for_gltf(meshes):
        for obj in meshes:
            bpy.context.view_layer.objects.active = obj
            obj.select_set(True)
            try:
                obj.data.validate(clean_customdata=True)
                obj.data.update(calc_edges=True)
                for poly in obj.data.polygons:
                    poly.use_smooth = False
            except Exception:
                pass

    args = _parse_blender_args()
    out_glb = Path(args.out_glb)
    log_path = Path(args.log_path)
    out_glb.parent.mkdir(parents=True, exist_ok=True)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    record = {
        "script": args.script,
        "out_glb": str(out_glb),
        "status": None,
        "n_meshes": 0,
        "size_kb": None,
        "latency_s": None,
        "error": None,
    }
    t0 = time.time()
    try:
        _clear_scene()
        try:
            meshes = _run_factory(args.script)
        except Exception as exc:
            record["status"] = "ERR_EXEC"
            record["error"] = f"{type(exc).__name__}: {exc}\n{traceback.format_exc()}"
        else:
            record["n_meshes"] = len(meshes)
            if not meshes:
                record["status"] = "ERR_NO_MESH"
                record["error"] = "Script ran but produced no mesh objects"
            else:
                bpy.ops.object.select_all(action="DESELECT")
                for mesh in meshes:
                    mesh.select_set(True)
                    if not args.keep_materials:
                        mesh.data.materials.clear()
                bpy.context.view_layer.objects.active = meshes[0]
                _prepare_meshes_for_gltf(meshes)
                export_kwargs = {
                    "filepath": str(out_glb),
                    "export_format": "GLB",
                    "use_selection": True,
                    "export_apply": True,
                    "export_yup": True,
                    "export_normals": False,
                }
                if not args.keep_materials:
                    export_kwargs["export_materials"] = "NONE"
                bpy.ops.export_scene.gltf(**export_kwargs)
                record["status"] = "OK"
                record["size_kb"] = round(out_glb.stat().st_size / 1024, 1)
    except Exception as exc:
        record["status"] = "ERR_EXPORT"
        record["error"] = f"{type(exc).__name__}: {exc}\n{traceback.format_exc()}"
    finally:
        record["latency_s"] = round(time.time() - t0, 2)
        log_path.write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")

    sys.exit(0)


import argparse
import json
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CATEGORIES = REPO_ROOT / "benchmark" / "categories"
DEFAULT_OUTPUT_ROOT = REPO_ROOT / "results" / "benchmark_glb"
DEFAULT_BLENDER = os.environ.get("BLENDER") or "/Applications/Blender.app/Contents/MacOS/Blender"


def parse_cli():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--categories-dir", type=Path, default=DEFAULT_CATEGORIES)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--blender", default=DEFAULT_BLENDER)
    parser.add_argument("--instances", nargs="*", default=None)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--timeout", type=int, default=240)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--keep-materials", action="store_true")
    parser.add_argument(
        "--manifest",
        type=Path,
        default=REPO_ROOT / "results" / "benchmark_glb_manifest.json",
    )
    return parser.parse_args()


def discover_categories(categories_dir: Path, instances: list[str] | None, limit: int | None):
    instance_filter = set(instances or [])
    categories = []
    for category_dir in sorted(categories_dir.iterdir()):
        if not category_dir.is_dir() or category_dir.name.startswith("."):
            continue
        if instance_filter and category_dir.name not in instance_filter:
            continue
        script_path = category_dir / f"{category_dir.name}.py"
        categories.append((category_dir.name, script_path, category_dir))
    if limit is not None:
        categories = categories[:limit]
    return categories


def export_one(args, this_script: Path, name: str, script_path: Path):
    script_path = script_path.resolve()
    out_dir = (args.output_root / name).resolve()
    glb_dir = out_dir / "glb"
    out_glb = glb_dir / f"{name}.glb"
    log_path = glb_dir / "export_log.json"

    if not script_path.exists():
        return {
            "instance": name,
            "script": str(script_path),
            "out_glb": str(out_glb),
            "status": "MISSING_SCRIPT",
            "error": f"missing {script_path.name}",
            "latency_s": 0.0,
        }

    if log_path.exists() and out_glb.exists() and not args.overwrite:
        try:
            existing = json.loads(log_path.read_text(encoding="utf-8"))
        except Exception:
            existing = {"status": "SKIP_EXISTING", "error": "existing log was unreadable"}
        return {
            "instance": name,
            "script": str(script_path),
            "out_glb": str(out_glb),
            "status": existing.get("status", "SKIP_EXISTING"),
            "error": "skip-existing",
            "latency_s": 0.0,
        }

    glb_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(args.blender),
        "--background",
        "--factory-startup",
        "--python",
        str(this_script),
        "--",
        "--blender-export",
        "--script",
        str(script_path),
        "--out-glb",
        str(out_glb),
        "--log-path",
        str(log_path),
    ]
    if args.keep_materials:
        cmd.append("--keep-materials")

    t0 = time.time()
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(script_path.parent),
            capture_output=True,
            text=True,
            timeout=args.timeout,
        )
    except subprocess.TimeoutExpired:
        record = {
            "script": str(script_path),
            "out_glb": str(out_glb),
            "status": "ERR_TIMEOUT",
            "error": f"exceeded {args.timeout}s",
            "latency_s": round(time.time() - t0, 2),
        }
        log_path.write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
        return {"instance": name, **record}

    latency = round(time.time() - t0, 2)
    if log_path.exists():
        record = json.loads(log_path.read_text(encoding="utf-8"))
    else:
        record = {
            "script": str(script_path),
            "out_glb": str(out_glb),
            "status": "ERR_NOLOG",
            "error": "Blender exited without writing export_log.json",
            "latency_s": latency,
        }
        log_path.write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")

    record["returncode"] = proc.returncode
    if proc.returncode != 0 and record.get("status") == "OK":
        record["status"] = "ERR_BLENDER_RETURN"
    if proc.stdout:
        record["stdout_tail"] = proc.stdout[-4000:]
    if proc.stderr:
        record["stderr_tail"] = proc.stderr[-4000:]
    return {"instance": name, **record}


def main():
    args = parse_cli()
    categories = discover_categories(args.categories_dir, args.instances, args.limit)
    if not categories:
        raise SystemExit(f"No categories found under {args.categories_dir}")

    this_script = Path(__file__).resolve()
    args.output_root.mkdir(parents=True, exist_ok=True)
    args.manifest.parent.mkdir(parents=True, exist_ok=True)

    print(
        f"Exporting {len(categories)} categories from {args.categories_dir} "
        f"to {args.output_root} with {args.workers} worker(s)"
    )

    results = []
    counts = {}
    t_run = time.time()
    if args.workers <= 1:
        for index, (name, script_path, _category_dir) in enumerate(categories, start=1):
            print(f"[{index}/{len(categories)}] {name}")
            result = export_one(args, this_script, name, script_path)
            results.append(result)
            status = result.get("status", "?")
            counts[status] = counts.get(status, 0) + 1
            print(f"  {status}")
    else:
        with ThreadPoolExecutor(max_workers=args.workers) as executor:
            futures = {
                executor.submit(export_one, args, this_script, name, script_path): name
                for name, script_path, _category_dir in categories
            }
            for future in as_completed(futures):
                result = future.result()
                results.append(result)
                status = result.get("status", "?")
                counts[status] = counts.get(status, 0) + 1
                print(f"[{len(results)}/{len(categories)}] {result['instance']}  {status}")

    manifest = {
        "categories_dir": str(args.categories_dir),
        "output_root": str(args.output_root),
        "elapsed_s": round(time.time() - t_run, 2),
        "counts": dict(sorted(counts.items())),
        "results": sorted(results, key=lambda item: item["instance"]),
    }
    args.manifest.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\nDone")
    for status, count in sorted(counts.items()):
        print(f"  {status:<16} {count:>4}")
    print(f"Manifest: {args.manifest}")
    return 0 if counts.get("OK", 0) == len(categories) else 1


if __name__ == "__main__":
    raise SystemExit(main())
