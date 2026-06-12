#!/usr/bin/env python3
"""Image-to-3D workflow smoke test.

This sample only exercises the agent-system execution flow. It intentionally
does not define reference images, prompts, Houdini scene code, or generated
nodes.
"""

from __future__ import annotations

import importlib.util
import json
from datetime import datetime
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent


def _repo_root() -> Path:
    for parent in [ROOT, *ROOT.parents]:
        if (parent / "agent-system").is_dir() and (parent / "agent-execution").is_dir():
            return parent
    raise RuntimeError("Could not locate repository root")


def prepare_execution_context(task_name: str) -> dict[str, Any]:
    flow_path = _repo_root() / "agent-system" / "runtime" / "execution_flow.py"
    spec = importlib.util.spec_from_file_location("agent_execution_flow", flow_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load execution flow: {flow_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.prepare_execution(task_name, mode="project")


def write_report(report: dict[str, Any], out_dir: Path) -> Path:
    report_path = out_dir / "report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return report_path


def main() -> int:
    execution_context = prepare_execution_context(Path(__file__).stem)
    out_dir = Path(execution_context["outputs_dir"]) / "image_to_3d_smoke"
    out_dir.mkdir(parents=True, exist_ok=True)

    report: dict[str, Any] = {
        "started_at": datetime.now().isoformat(timespec="seconds"),
        "task": "image_to_3d",
        "execution_context": execution_context,
        "steps": [
            {
                "name": "prepare_execution",
                "ok": True,
                "detail": "agent-system execution flow completed; no Houdini nodes were generated",
            }
        ],
        "summary": {"passed": 1, "failed": 0, "total": 1},
    }
    report_path = write_report(report, out_dir)
    print(f"report: {report_path}")
    print(f"artifacts: {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
