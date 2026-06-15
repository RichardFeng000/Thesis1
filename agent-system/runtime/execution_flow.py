#!/usr/bin/env python3
"""Execution workflow helpers managed by agent-system.

The execution layer owns project workspace creation. Smoke tests and future
tasks should call this module first, then work inside the returned project
folder.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any


def repo_root() -> Path:
    here = Path(__file__).resolve()
    for parent in [here.parent, *here.parents]:
        if (parent / "agent-system").is_dir() and (parent / "agent-execution").is_dir():
            return parent
    raise RuntimeError("Could not locate repository root from agent-system/runtime")


def _copy_ignore(_: str, names: list[str]) -> set[str]:
    ignored = {
        ".git",
        ".venv",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
    }
    return {name for name in names if name in ignored or name.endswith(".pyc")}


def _safe_name(name: str) -> str:
    return "".join(ch if ch.isalnum() or ch in ("_", "-") else "_" for ch in name)


def _project_dir(execution_root: Path, task_name: str) -> Path:
    safe_task = _safe_name(task_name)
    return execution_root / f"project_{safe_task}"


def _unique_run_dir(execution_root: Path, task_name: str) -> Path:
    safe_task = "".join(ch if ch.isalnum() or ch in ("_", "-") else "_" for ch in task_name)
    stamp = datetime.now().strftime("%Y%m%dT%H%M%S")
    base = execution_root / "runs" / f"{safe_task}_{stamp}"
    candidate = base
    suffix = 1
    while candidate.exists():
        suffix += 1
        candidate = execution_root / "runs" / f"{safe_task}_{stamp}_{suffix}"
    return candidate


def _unique_session_dir(project_dir: Path) -> Path:
    stamp = datetime.now().strftime("%Y%m%dT%H%M%S")
    base = project_dir / "sessions" / f"session_{stamp}"
    candidate = base
    suffix = 1
    while candidate.exists():
        suffix += 1
        candidate = project_dir / "sessions" / f"session_{stamp}_{suffix}"
    return candidate


def _run_bridge_validation(root: Path, bridge_env_file: Path, logs_dir: Path) -> dict[str, Any]:
    """Run the same bridge entrypoint a user runs manually, scoped to this project."""
    command = [str(root / "agent-bridge" / "start"), "--once"]
    log_path = logs_dir / "bridge_validation.log"
    env = os.environ.copy()
    env["BRIDGE_CONFIG"] = str(bridge_env_file)

    started_at = datetime.now().isoformat(timespec="seconds")
    completed = subprocess.run(
        command,
        cwd=str(root),
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    finished_at = datetime.now().isoformat(timespec="seconds")
    log_path.write_text(completed.stdout, encoding="utf-8")

    result = {
        "command": f"BRIDGE_CONFIG={bridge_env_file} {' '.join(command)}",
        "entrypoint": str(root / "agent-bridge" / "start"),
        "args": ["--once"],
        "log": str(log_path),
        "returncode": completed.returncode,
        "started_at": started_at,
        "finished_at": finished_at,
        "ok": completed.returncode == 0,
    }
    if completed.returncode != 0:
        tail = "\n".join(completed.stdout.splitlines()[-40:])
        raise RuntimeError(
            "agent-bridge/start --once validation failed "
            f"(exit {completed.returncode}); see {log_path}\n{tail}"
        )
    return result


def prepare_execution(
    task_name: str,
    *,
    source_mcp_dir: str | Path | None = None,
    execution_root: str | Path | None = None,
    mode: str = "project",
) -> dict[str, Any]:
    """Create an execution project folder and copy MCP into it.

    Args:
        task_name: Stable task name, normally the sample script stem.
        source_mcp_dir: MCP source tree to copy. Defaults to agent-mcp/default/fxhoudinimcp.
        execution_root: Root execution directory. Defaults to agent-execution.
        mode: "project" creates/reuses agent-execution/project_<task>;
            "run" creates timestamped agent-execution/runs/<task>_<timestamp>.
    """
    root = repo_root()
    execution_dir = Path(execution_root) if execution_root else root / "agent-execution"
    source_mcp = Path(source_mcp_dir) if source_mcp_dir else root / "agent-mcp" / "default" / "fxhoudinimcp"

    if not source_mcp.is_dir():
        raise FileNotFoundError(f"Missing source MCP directory: {source_mcp}")

    if mode == "project":
        project_dir = _project_dir(execution_dir, task_name)
        run_dir = _unique_session_dir(project_dir)
    elif mode == "run":
        run_dir = _unique_run_dir(execution_dir, task_name)
        project_dir = run_dir
    else:
        raise ValueError(f"Unknown execution mode: {mode!r}")

    mcp_dir = run_dir / "mcp"
    outputs_dir = run_dir / "outputs"
    logs_dir = run_dir / "logs"
    bridge_env_file = run_dir / "bridge.env"
    houdini_package_file = run_dir / "fxhoudinimcp.local.json"

    project_dir.mkdir(parents=True, exist_ok=True)
    run_dir.mkdir(parents=True, exist_ok=True)
    outputs_dir.mkdir(parents=True, exist_ok=True)
    logs_dir.mkdir(parents=True, exist_ok=True)
    if mcp_dir.exists():
        shutil.rmtree(mcp_dir)
    shutil.copytree(source_mcp, mcp_dir, ignore=_copy_ignore)

    bridge_env_file.write_text(
        "\n".join(
            [
                "# Generated by agent-system/runtime/execution_flow.py",
                f"FXHOUDINI_MCP_DIR={mcp_dir}",
                "FXHOUDINI_MCP_API_URL=http://localhost:8100/api",
                "FXHOUDINI_MCP_HOST=localhost",
                "FXHOUDINI_MCP_PORT=8100",
                "BRIDGE_HEALTH_URL=http://127.0.0.1:8765/health",
                "export SETUPTOOLS_SCM_PRETEND_VERSION=0.1.0",
                "export SETUPTOOLS_SCM_PRETEND_VERSION_FOR_FXHOUDINIMCP=0.1.0",
                "",
            ]
        ),
        encoding="utf-8",
    )
    houdini_package_file.write_text(
        json.dumps(
            {
                "env": [
                    {
                        "FXHOUDINIMCP": {
                            "value": str(mcp_dir / "houdini"),
                            "method": "replace",
                        }
                    }
                ],
                "path": "$FXHOUDINIMCP",
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    context = {
        "task_name": task_name,
        "mode": mode,
        "repo_root": str(root),
        "execution_root": str(execution_dir),
        "project_dir": str(project_dir),
        "run_dir": str(run_dir),
        "session_dir": str(run_dir),
        "session_name": run_dir.name,
        "source_mcp_dir": str(source_mcp),
        "mcp_dir": str(mcp_dir),
        "outputs_dir": str(outputs_dir),
        "logs_dir": str(logs_dir),
        "bridge_env_file": str(bridge_env_file),
        "houdini_package_file": str(houdini_package_file),
        "bridge_validation_command": f"BRIDGE_CONFIG={bridge_env_file} {root / 'agent-bridge' / 'start'} --once",
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }
    (run_dir / "execution_context.json").write_text(
        json.dumps(context, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    if mode == "project":
        (project_dir / "latest_session.txt").write_text(str(run_dir) + "\n", encoding="utf-8")
    try:
        context["bridge_validation"] = _run_bridge_validation(root, bridge_env_file, logs_dir)
    except Exception as exc:
        context["bridge_validation"] = {
            "command": context["bridge_validation_command"],
            "entrypoint": str(root / "agent-bridge" / "start"),
            "args": ["--once"],
            "log": str(logs_dir / "bridge_validation.log"),
            "ok": False,
            "error": str(exc),
        }
        (run_dir / "execution_context.json").write_text(
            json.dumps(context, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        raise
    (run_dir / "execution_context.json").write_text(
        json.dumps(context, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return context


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare an agent execution project folder.")
    parser.add_argument("task_name")
    parser.add_argument("--source-mcp-dir", default=None)
    parser.add_argument("--execution-root", default=None)
    parser.add_argument("--mode", choices=["project", "run"], default="project")
    args = parser.parse_args()

    context = prepare_execution(
        args.task_name,
        source_mcp_dir=args.source_mcp_dir,
        execution_root=args.execution_root,
        mode=args.mode,
    )
    print(json.dumps(context, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
