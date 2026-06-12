# agent-bridge

Houdini and host application bridge layer.

This is the first runtime entrypoint. A user should confirm Houdini bridge connectivity before running full Agent tasks.

Run bridge commands from this folder:

```bash
cd agent-bridge
./start
```

`./start` runs the bridge status check, the configured MCP validation workflow, and then stays open with a short keepalive status when everything passes.

For bridge watch only:

```bash
./houdini-agent bridge watch
```

Compatibility entrypoint:

```bash
./check-fxhoudini-mcp.sh
```

If Houdini has not started the bridge yet, print the startup code and paste it into Houdini's Python Shell or a Shelf Tool:

```bash
./houdini-agent bridge shelf-code
```

Responsibilities:

- Start or attach the Houdini bridge.
- Provide bridge health checks and reconnect diagnostics.
- Support a long-running `bridge watch` terminal.
- Expose host-side entrypoints without embedding Agent planning logic.

See `doc/bridge-first.md`.

## Configuration

Runtime URLs and the default MCP provider are configured here:

```text
agent-bridge/config/bridge.env
```

Current defaults:

```bash
BRIDGE_MCP_PROVIDER=fxhoudinimcp
BRIDGE_HEALTH_URL=http://127.0.0.1:8765/health
FXHOUDINI_MCP_API_URL=http://localhost:8100/api
FXHOUDINI_MCP_HOST=localhost
FXHOUDINI_MCP_PORT=8100
BRIDGE_PING_URL=
```

Override with environment variables or edit `config/bridge.env`.

## fxhoudinimcp validation

After the base bridge is connected, validate the default Houdini MCP provider:

```bash
cd /Users/fengruiding/Downloads/Houdini-Agent-system
cat agent-bridge/fxhoudinimcp-validation.md
```

Current verified status is recorded in `agent-bridge/fxhoudinimcp-validation.md`.

Run the full bridge + fxhoudinimcp connectivity check:

```bash
cd /Users/fengruiding/Downloads/Houdini-Agent-system/agent-bridge
./start
```

When all checks pass, the script stays open with a small keepalive animation:

```text
MCP ALL PASSED | Bridge ONLINE ...
```

You can append a custom ping URL:

```bash
./start --ping-url http://127.0.0.1:8765/health
```

Or set it in config:

```bash
BRIDGE_PING_URL=http://127.0.0.1:8765/health
```

Then keepalive also shows the custom ping state:

```text
MCP ALL PASSED | Bridge ONLINE | Ping OK ...
```

Use `--once` if you want the script to return to the shell after the summary:

```bash
./start --once
```
