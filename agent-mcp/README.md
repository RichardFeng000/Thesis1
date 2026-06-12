# agent-mcp

MCP provider layer.

The default Houdini MCP provider is `fxhoudinimcp`.

- GitHub: https://github.com/healkeiser/fxhoudinimcp
- Default local path: `agent-mcp/default/fxhoudinimcp`

To pull the default MCP provider into the expected folder from the repository root:

```bash
git clone https://github.com/healkeiser/fxhoudinimcp.git agent-mcp/default/fxhoudinimcp
```

If you are already inside `agent-mcp/`, use:

```bash
git clone https://github.com/healkeiser/fxhoudinimcp.git default/fxhoudinimcp
```

For a custom target folder, replace the second argument:

```bash
git clone https://github.com/healkeiser/fxhoudinimcp.git /path/to/target/folder
```

Users can later add and select their own MCP providers.

Responsibilities:

- MCP provider registry and profiles.
- Provider health checks and smoke tests.
- Capability normalization for Agent use.
- Default and user MCP provider storage.

`default/` and `user/` are provider storage locations. Large provider checkouts and local workbench outputs should stay local unless a provider is deliberately vendored or pinned.

See `doc/mcp-strategy.md`.
