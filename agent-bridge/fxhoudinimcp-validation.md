# fxhoudinimcp Validation

This file records the bridge-side validation flow for the default Houdini MCP provider:

```text
agent-mcp/default/fxhoudinimcp
```

The purpose is to prove that Houdini is reachable first, then prove that fxhoudinimcp works through both its Houdini hwebserver API and its MCP stdio server.

## Preconditions

1. Houdini is open.
2. The base bridge is connected:

```bash
cd /Users/fengruiding/Downloads/Houdini-Agent-system
./agent-bridge/houdini-agent bridge status
```

3. Houdini 21.0 package points to this project:

```text
/Users/fengruiding/Library/Preferences/houdini/21.0/packages/fxhoudinimcp.json
```

Expected package value:

```json
{
  "env": [
    {
      "FXHOUDINIMCP": {
        "value": "/Users/fengruiding/Downloads/Houdini-Agent-system/agent-mcp/default/fxhoudinimcp/houdini",
        "method": "replace"
      }
    }
  ],
  "path": "$FXHOUDINIMCP"
}
```

4. fxhoudinimcp health responds:

```bash
python3 - <<'PY'
import json, urllib.parse, urllib.request
payload = json.dumps(["mcp.health", [], {}]).encode()
body = urllib.parse.urlencode({"json": payload.decode()}).encode()
req = urllib.request.Request(
    "http://localhost:8100/api",
    data=body,
    headers={"Content-Type": "application/x-www-form-urlencoded"},
    method="POST",
)
print(urllib.request.urlopen(req, timeout=10).read().decode())
PY
```

Expected:

```text
"status": "ok"
```

## Bridge Configuration

The `./start` entrypoint reads:

```text
agent-bridge/config/bridge.env
```

Important fields:

```bash
BRIDGE_MCP_PROVIDER=fxhoudinimcp
BRIDGE_HEALTH_URL=http://127.0.0.1:8765/health
FXHOUDINI_MCP_API_URL=http://localhost:8100/api
FXHOUDINI_MCP_HOST=localhost
FXHOUDINI_MCP_PORT=8100
BRIDGE_PING_URL=
```

`BRIDGE_MCP_PROVIDER` selects which MCP validation script `./start` runs. The only fully validated provider right now is:

```text
fxhoudinimcp
```

## Test Commands

Use Python 3.10 for the local fxhoudinimcp tests:

```bash
PY310=/Library/Frameworks/Python.framework/Versions/3.10/bin/python3.10
```

For the normal operator flow, run the bridge folder start script:

```bash
cd /Users/fengruiding/Downloads/Houdini-Agent-system/agent-bridge
./start
```

Optional custom ping URL suffix:

```bash
./start --ping-url http://127.0.0.1:8765/health
```

One-shot mode:

```bash
./start --once
```

### 1. Unit Tests

```bash
cd /Users/fengruiding/Downloads/Houdini-Agent-system/agent-mcp/default/fxhoudinimcp
UV_CACHE_DIR=/Users/fengruiding/Downloads/Houdini-Agent-system/.uv-cache \
/Users/fengruiding/.local/bin/uv run \
  --with pytest \
  --with pytest-asyncio \
  --with mcp \
  --with httpx \
  --with pydantic \
  --python "$PY310" \
  pytest -q
```

Pass condition:

```text
69 passed
```

### 2. Live Capability Smoke Test

This test calls the live Houdini fxhoudinimcp server at `localhost:8100`, creates a test scene, runs representative tools, captures viewport/network images, and renders an OpenGL viewport image.

```bash
cd /Users/fengruiding/Downloads/Houdini-Agent-system
"$PY310" agent-execution/fxhoudinimcp/run_capability_smoke_test.py
```

Pass condition:

```text
passed=34 failed=0 total=34
```

Generated artifacts:

```text
agent-execution/fxhoudinimcp/outputs/capability_smoke/report.json
agent-execution/fxhoudinimcp/outputs/capability_smoke/summary.md
agent-execution/fxhoudinimcp/outputs/capability_smoke/viewport_scene.jpg
agent-execution/fxhoudinimcp/outputs/capability_smoke/network_editor.jpg
agent-execution/fxhoudinimcp/outputs/capability_smoke/render_viewport_opengl.jpg
```

### 3. Camera / Viewport Test

```bash
cd /Users/fengruiding/Downloads/Houdini-Agent-system
"$PY310" agent-execution/fxhoudinimcp/run_camera_view_test.py
```

Pass condition:

```text
capture_screenshot ... "file_exists": true
saved: .../agent-execution/fxhoudinimcp/outputs/fxhoudinimcp_camera_view.jpg
```

### 4. MCP Stdio Server Test

Run from the fxhoudinimcp source folder:

```bash
cd /Users/fengruiding/Downloads/Houdini-Agent-system/agent-mcp/default/fxhoudinimcp
UV_CACHE_DIR=/Users/fengruiding/Downloads/Houdini-Agent-system/.uv-cache \
/Users/fengruiding/.local/bin/uv run \
  --with pytest \
  --with pytest-asyncio \
  --with mcp \
  --with httpx \
  --with pydantic \
  --python "$PY310" \
  python - <<'PY'
import asyncio, os, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    env = os.environ.copy()
    env["PYTHONPATH"] = "python"
    env["HOUDINI_HOST"] = "localhost"
    env["HOUDINI_PORT"] = "8100"
    env["LOG_LEVEL"] = "ERROR"
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "fxhoudinimcp"],
        env=env,
        cwd=os.getcwd(),
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            prompts = await session.list_prompts()
            resources = await session.list_resources()
            scene = await session.call_tool("get_scene_info", {})
            panes = await session.call_tool("list_panes", {})
            print("tools", len(tools.tools), "resources", len(resources.resources), "prompts", len(prompts.prompts))
            print("get_scene_info_error", scene.isError, "items", len(scene.content))
            print("list_panes_error", panes.isError, "items", len(panes.content))

asyncio.run(main())
PY
```

Pass condition:

```text
tools 172 resources 0 prompts 6
get_scene_info_error False items 1
list_panes_error False items 1
```

## Last Verified

Date: 2026-05-29

Environment:

```text
Houdini 21.0.512
fxhoudinimcp Houdini API: http://localhost:8100/api
Project path: /Users/fengruiding/Downloads/Houdini-Agent-system
```

Results:

```text
Unit tests: 69 passed
Live capability smoke: passed=34 failed=0 total=34
Camera / viewport test: passed
MCP stdio server: passed, 172 tools, 6 prompts
```

## Fix Applied During Validation

`viewport.capture_network_editor` failed on Houdini 21.0.512 because the Network Editor pane did not expose `qtParentWidget()`.

The handler now falls back to a Qt screen grab when pane widget capture is unavailable:

```text
agent-mcp/default/fxhoudinimcp/houdini/scripts/python/fxhoudinimcp_server/handlers/viewport_handlers.py
```

This makes the live smoke test pass without skipping `viewport.capture_network_editor`.
