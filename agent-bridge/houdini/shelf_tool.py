"""
Houdini Agent - Shelf Tool Entry Point
Copy this code into a Houdini Shelf Tool to launch the agent.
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

    # 1) Highest priority: user-defined env var
    env_path = os.environ.get("HOUDINI_AGENT_PATH", "").strip()
    if env_path:
        candidates.append(env_path)

    # 2) When this script is loaded from repository
    this_file = globals().get("__file__", "")
    if this_file:
        candidates.append(str(Path(this_file).resolve().parent.parent))

    # 3) Common install locations
    home = Path.home()
    candidates.extend([
        str(home / "Downloads" / "Houdini-Agent"),
        str(home / "Documents" / "Houdini-Agent"),
        str(home / "Houdini-Agent"),
    ])

    # 4) Existing sys.path entries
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
        "Set env var HOUDINI_AGENT_PATH to the repository folder,\n"
        "for example: /Users/yourname/Downloads/Houdini-Agent"
    )
else:
    bridge_path = str(Path(tool_path) / "agent-bridge" / "houdini")
    if bridge_path not in sys.path:
        sys.path.insert(0, bridge_path)

    try:
        import bridge_launcher
        importlib.reload(bridge_launcher)

        # Defer bridge startup to avoid UI lock in some Houdini builds.
        hdefereval.executeDeferred(bridge_launcher.show_bridge)
    except Exception as e:
        hou.ui.displayMessage(
            f"Failed to launch Houdini Agent:\n\n{str(e)}",
            severity=hou.severityType.Error,
            title="Houdini Agent Error"
        )
        import traceback
        print("=" * 60)
        print("Houdini Agent Error Traceback:")
        print("=" * 60)
        traceback.print_exc()
        print("=" * 60)
