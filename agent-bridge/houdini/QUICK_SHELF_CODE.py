"""
Houdini Agent - Quick Shelf Tool Script
Copy this code into a Houdini Shelf Tool for one-click launch.
"""

import sys
import os
from pathlib import Path
import importlib
import hou
import hdefereval


def _is_repo_root(path):
    if not path:
        return False
    return (
        os.path.isfile(os.path.join(path, "houdini-agent"))
        and os.path.isdir(os.path.join(path, "agent-bridge"))
        and os.path.isdir(os.path.join(path, "agent-mcp"))
    )


def _find_tool_path():
    candidates = []

    env_path = os.environ.get("HOUDINI_AGENT_PATH", "").strip()
    if env_path:
        candidates.append(env_path)

    this_file = globals().get("__file__", "")
    if this_file:
        candidates.append(str(Path(this_file).resolve().parent.parent))

    home = Path.home()
    candidates.extend([
        str(home / "Downloads" / "Houdini-Agent"),
        str(home / "Documents" / "Houdini-Agent"),
        str(home / "Houdini-Agent"),
    ])
    candidates.extend(sys.path)

    for raw in candidates:
        p = os.path.expandvars(os.path.expanduser(str(raw)))
        if _is_repo_root(p):
            return p
    return None


tool_path = _find_tool_path()
if not tool_path:
    hou.ui.displayMessage(
        "Failed to locate Houdini-Agent.\n\n"
        "Set env var HOUDINI_AGENT_PATH to the repository folder."
    )
else:
    bridge_path = str(Path(tool_path) / "agent-bridge" / "houdini")
    if bridge_path not in sys.path:
        sys.path.insert(0, bridge_path)

    import bridge_launcher
    importlib.reload(bridge_launcher)
    hdefereval.executeDeferred(bridge_launcher.show_bridge)
