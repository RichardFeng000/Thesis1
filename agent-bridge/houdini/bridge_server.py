# -*- coding: utf-8 -*-
"""Lightweight HTTP bridge for controlling Houdini from a standalone app.

This bridge is intentionally simpler than the FastMCP server. It exposes a
small local JSON API for app health checks, scene status, and tool execution.
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlparse

try:
    import hou  # type: ignore
except Exception:
    hou = None  # type: ignore

try:
    import hdefereval  # type: ignore
except Exception:
    hdefereval = None  # type: ignore

def _project_root() -> Path:
    here = Path(__file__).resolve()
    for parent in [here.parent, *here.parents]:
        if (parent / "agent-mcp").exists() and (parent / "agent-system").exists():
            return parent
    return here.parents[2]


_ROOT = _project_root()
_MCP_ROOT = _ROOT / "agent-mcp"
if str(_MCP_ROOT) not in sys.path:
    sys.path.insert(0, str(_MCP_ROOT))

try:
    from agent_system.tools.common_utils import load_config  # type: ignore
except Exception:
    try:
        _TOOLS_ROOT = _ROOT / "agent-system" / "tools"
        if str(_TOOLS_ROOT) not in sys.path:
            sys.path.insert(0, str(_TOOLS_ROOT))
        from common_utils import load_config  # type: ignore
    except Exception:
        def load_config(config_name: str, dcc_type: str | None = None):  # type: ignore
            cfg: dict[str, str] = {}
            config_dir = _ROOT / "config"
            filename = f"{dcc_type + '_' if dcc_type else ''}{config_name}.ini"
            path = config_dir / filename
            if path.exists():
                for line in path.read_text(encoding="utf-8").splitlines():
                    if ":" in line:
                        key, value = line.split(":", 1)
                        cfg[key.strip()] = value.strip()
            return cfg, str(path)

from core.client import HoudiniMCP  # type: ignore


_server: ThreadingHTTPServer | None = None
_thread: threading.Thread | None = None
_started_at: float | None = None
_mcp_client: HoudiniMCP | None = None


def _read_bridge_config() -> tuple[str, int]:
    cfg, _ = load_config("ai", dcc_type="houdini")
    host = (cfg or {}).get("bridge_host") or os.environ.get("HOUDINI_AGENT_BRIDGE_HOST") or "127.0.0.1"
    raw_port = (cfg or {}).get("bridge_port") or os.environ.get("HOUDINI_AGENT_BRIDGE_PORT") or "8765"
    try:
        port = int(raw_port)
    except (TypeError, ValueError):
        port = 8765
    return host, port


def _cors_origin(handler: BaseHTTPRequestHandler) -> str:
    origin = handler.headers.get("Origin", "")
    if origin.startswith("http://127.0.0.1") or origin.startswith("http://localhost"):
        return origin
    return "http://127.0.0.1"


def _json_response(handler: BaseHTTPRequestHandler, status: int, payload: dict[str, Any]) -> None:
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(raw)))
    handler.send_header("Access-Control-Allow-Origin", _cors_origin(handler))
    handler.end_headers()
    handler.wfile.write(raw)


def _run_in_houdini_thread(fn: Callable[[], Any]) -> Any:
    """Run Houdini API work on the main UI thread when Houdini exposes hdefereval."""
    if hdefereval is not None and hasattr(hdefereval, "executeInMainThreadWithResult"):
        return hdefereval.executeInMainThreadWithResult(fn)
    return fn()


def _scene_status() -> dict[str, Any]:
    def _collect() -> dict[str, Any]:
        if hou is None:
            return {"hou_available": False}

        selected = []
        try:
            selected = [node.path() for node in hou.selectedNodes()]
        except Exception:
            selected = []

        hip_file = ""
        try:
            hip_file = hou.hipFile.path()
        except Exception:
            pass

        frame = None
        try:
            frame = hou.frame()
        except Exception:
            pass

        return {
            "hou_available": True,
            "hip_file": hip_file,
            "frame": frame,
            "selected_nodes": selected,
        }

    return _run_in_houdini_thread(_collect)


def _tool_names() -> list[str]:
    return sorted(HoudiniMCP._TOOL_DISPATCH.keys())


def _execute_tool(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    def _call() -> dict[str, Any]:
        global _mcp_client
        if _mcp_client is None:
            _mcp_client = HoudiniMCP()
        return _mcp_client.execute_tool(name, arguments or {})

    return _run_in_houdini_thread(_call)


class _BridgeHandler(BaseHTTPRequestHandler):
    server_version = "HoudiniAgentBridge/0.1"

    def log_message(self, fmt: str, *args: Any) -> None:
        print("[Houdini Bridge] " + (fmt % args))

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", _cors_origin(self))
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        uptime = (time.time() - _started_at) if _started_at else None

        if parsed.path in ("/", "/health"):
            _json_response(self, 200, {
                "ok": True,
                "service": "houdini-agent-bridge",
                "uptime_sec": uptime,
                "status": _scene_status(),
            })
            return

        if parsed.path == "/status":
            _json_response(self, 200, {"ok": True, "data": _scene_status(), "uptime_sec": uptime})
            return

        if parsed.path == "/tools":
            _json_response(self, 200, {"ok": True, "tools": _tool_names()})
            return

        _json_response(self, 404, {"ok": False, "error": f"Unknown endpoint: {parsed.path}"})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0") or "0")
        try:
            body = self.rfile.read(length).decode("utf-8") if length else "{}"
            payload = json.loads(body or "{}")
        except Exception as exc:
            _json_response(self, 400, {"ok": False, "error": f"Invalid JSON: {exc}"})
            return

        if parsed.path == "/tool":
            name = str(payload.get("name") or "").strip()
            arguments = payload.get("arguments") or {}
            if not name:
                _json_response(self, 400, {"ok": False, "error": "Missing tool name"})
                return
            if not isinstance(arguments, dict):
                _json_response(self, 400, {"ok": False, "error": "arguments must be an object"})
                return
            try:
                result = _execute_tool(name, arguments)
            except Exception as exc:
                _json_response(self, 500, {"ok": False, "error": str(exc)})
                return
            _json_response(self, 200, {"ok": True, "result": result})
            return

        _json_response(self, 404, {"ok": False, "error": f"Unknown endpoint: {parsed.path}"})


def ensure_bridge_running() -> tuple[bool, str, dict[str, Any]]:
    global _server, _thread, _started_at
    if hou is None:
        return False, "Houdini API is not available.", {}
    if _thread and _thread.is_alive() and _server is not None:
        host, port = _server.server_address[:2]
        return True, "Bridge is already running.", {"host": host, "port": port}

    host, port = _read_bridge_config()
    try:
        _server = ThreadingHTTPServer((host, port), _BridgeHandler)
    except OSError as exc:
        return False, f"Failed to bind bridge on {host}:{port}: {exc}", {"host": host, "port": port}

    _started_at = time.time()
    _thread = threading.Thread(target=_server.serve_forever, name="HoudiniAgentBridge", daemon=True)
    _thread.start()
    return True, f"Bridge started at http://{host}:{port}", {"host": host, "port": port}


def stop_bridge(timeout: float = 2.0) -> tuple[bool, str]:
    global _server, _thread, _started_at
    if _server is None:
        return True, "Bridge is not running."
    _server.shutdown()
    _server.server_close()
    if _thread:
        _thread.join(timeout=timeout)
    _server = None
    _thread = None
    _started_at = None
    return True, "Bridge stopped."


def get_bridge_status() -> dict[str, Any]:
    if _server is None:
        host, port = _read_bridge_config()
        return {"running": False, "host": host, "port": port, "uptime_sec": None}
    host, port = _server.server_address[:2]
    return {
        "running": bool(_thread and _thread.is_alive()),
        "host": host,
        "port": port,
        "uptime_sec": (time.time() - _started_at) if _started_at else None,
    }
