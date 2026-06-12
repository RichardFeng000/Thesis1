# -*- coding: utf-8 -*-
"""Houdini shelf entry point for headless bridge mode."""

from __future__ import annotations

try:
    import hou  # type: ignore
except Exception:
    hou = None  # type: ignore

from bridge_server import ensure_bridge_running, get_bridge_status


def show_bridge():
    ok, message, info = ensure_bridge_running()
    text = message
    if info:
        text = f"{message}\n\nStandalone app URL: http://{info.get('host')}:{info.get('port')}"

    print(f"[Houdini Agent Bridge] {text}")
    if hou is not None and hasattr(hou, "ui"):
        try:
            severity = hou.severityType.Message if ok else hou.severityType.Error
            hou.ui.setStatusMessage(text, severity=severity)
        except Exception:
            pass
    return get_bridge_status()


def show_tool():
    """Compatibility alias for existing launch scripts."""
    return show_bridge()


def launch():
    return show_bridge()
