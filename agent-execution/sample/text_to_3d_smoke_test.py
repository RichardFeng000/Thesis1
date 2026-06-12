#!/usr/bin/env python3
"""Text-to-3D workflow smoke test.

This sample calls the agent-system text-to-3D flow with a prompt and model
config. It does not execute generated Houdini code until the audit gate exists.
"""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent
PROMPT = os.environ.get("TEXT_TO_3D_PROMPT", "我要造一个皮卡丘")  # "I want to create a Pikachu" in Chinese
CONFIG_NAME = os.environ.get("TEXT_TO_3D_MODEL_CONFIG", "gpt_5_5.yaml")


def _repo_root() -> Path:
    for parent in [ROOT, *ROOT.parents]:
        if (parent / "agent-system").is_dir() and (parent / "agent-execution").is_dir():
            return parent
    raise RuntimeError("Could not locate repository root")


def load_text_to_3d_flow():
    flow_path = _repo_root() / "agent-system" / "runtime" / "text_to_3d_flow.py"
    spec = importlib.util.spec_from_file_location("agent_text_to_3d_flow", flow_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load text-to-3D flow: {flow_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> int:
    flow = load_text_to_3d_flow()
    report: dict[str, Any] = flow.run_text_to_3d_flow(PROMPT, CONFIG_NAME, progress=print)
    artifacts = report.get("artifacts", {})
    print(f"prompt: {PROMPT}")
    print(f"model: {report.get('model_config', {}).get('model')}")
    print(f"report: {artifacts.get('report')}")
    print(f"model_response: {artifacts.get('model_response')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
