#!/usr/bin/env python3
"""Text-to-3D workflow smoke test.

This sample calls the agent-system text-to-3D flow with a prompt and model
config. It does not execute generated Houdini code until the audit gate exists.
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent
DEFAULT_BENCHMARK_INSTANCE = os.environ.get("TEXT_TO_3D_BENCHMARK_INSTANCE", "Vase_seed0")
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


def benchmark_prompt_files(instance_name: str) -> dict[str, Path]:
    instance_dir = (
        _repo_root()
        / "agent-benchmark"
        / "benchmark"
        / "categories"
        / instance_name
    )
    return {
        "instance_dir": instance_dir,
        "description": instance_dir / "prompt_description.txt",
        "instruction": instance_dir / "prompt_instruction.txt",
    }


def load_benchmark_prompt(instance_name: str) -> str:
    files = benchmark_prompt_files(instance_name)
    description_path = files["description"]
    instruction_path = files["instruction"]
    missing = [str(path) for path in (description_path, instruction_path) if not path.exists()]
    if missing:
        raise FileNotFoundError(f"Missing benchmark prompt file(s): {missing}")
    description = description_path.read_text(encoding="utf-8").strip()
    instruction = instruction_path.read_text(encoding="utf-8").strip()
    return (
        f"Benchmark instance: {instance_name}\n\n"
        f"Description:\n{description}\n\n"
        f"Instruction:\n{instruction}"
    )


def main() -> int:
    flow = load_text_to_3d_flow()
    env_prompt = os.environ.get("TEXT_TO_3D_PROMPT")
    prompt_source = "TEXT_TO_3D_PROMPT" if env_prompt else "benchmark"
    prompt = env_prompt or load_benchmark_prompt(DEFAULT_BENCHMARK_INSTANCE)
    report: dict[str, Any] = flow.run_text_to_3d_flow(prompt, CONFIG_NAME, progress=print)
    artifacts = report.get("artifacts", {})
    session_dir = artifacts.get("session_dir")
    flow_log = artifacts.get("flow_log")
    invocation = {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "script": str(Path(__file__).resolve()),
        "argv": sys.argv,
        "cwd": os.getcwd(),
        "prompt_source": prompt_source,
        "benchmark_instance": DEFAULT_BENCHMARK_INSTANCE,
        "benchmark_prompt_files": {
            key: str(value) for key, value in benchmark_prompt_files(DEFAULT_BENCHMARK_INSTANCE).items()
        },
        "model_config": CONFIG_NAME,
        "environment": {
            key: os.environ.get(key)
            for key in (
                "TEXT_TO_3D_PROMPT",
                "TEXT_TO_3D_BENCHMARK_INSTANCE",
                "TEXT_TO_3D_MODEL_CONFIG",
                "TEXT_TO_3D_OFFLINE",
                "TEXT_TO_3D_ENABLE_VISUAL_FEEDBACK",
                "TEXT_TO_3D_TRACE_ATTEMPTS",
                "TEXT_TO_3D_VISUAL_FEEDBACK_ITERS",
            )
        },
        "artifacts": artifacts,
    }
    if session_dir:
        invocation_path = Path(session_dir) / "sample_invocation.json"
        invocation_path.write_text(json.dumps(invocation, ensure_ascii=False, indent=2), encoding="utf-8")
        artifacts["sample_invocation"] = str(invocation_path)
    if flow_log:
        with Path(flow_log).open("a", encoding="utf-8") as handle:
            handle.write(f"[sample] prompt_source={prompt_source} benchmark_instance={DEFAULT_BENCHMARK_INSTANCE}\n")
            if artifacts.get("sample_invocation"):
                handle.write(f"[sample] invocation={artifacts.get('sample_invocation')}\n")
    print(f"benchmark_instance: {DEFAULT_BENCHMARK_INSTANCE}")
    print(f"prompt_source: {prompt_source}")
    print(f"prompt: {prompt}")
    print(f"model: {report.get('model_config', {}).get('model')}")
    print(f"session_dir: {artifacts.get('session_dir')}")
    print(f"flow_log: {artifacts.get('flow_log')}")
    print(f"run_manifest: {artifacts.get('run_manifest')}")
    print(f"sample_invocation: {artifacts.get('sample_invocation')}")
    print(f"report: {artifacts.get('report')}")
    print(f"model_response: {artifacts.get('model_response')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
