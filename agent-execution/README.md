# agent-execution

Active project workspaces and local validation workbenches.

This folder is intentionally outside `agent-mcp`, `agent-bridge`, and `agent-system` so ongoing engineering work does not pollute stable runtime modules.

Use it for:

- task-specific plans and stage breakdowns;
- modeling math, proportions, transforms, SOP reasoning, and constraints;
- experimental scripts and generated code snippets;
- screenshots, camera captures, and visual QA notes;
- live validation scripts before they are promoted into a stable module.

## Layout

```text
agent-execution/
├── sample/
│   ├── text_to_3d_smoke_test.py
│   └── image_to_3d_smoke_test.py
├── project_text_to_3d_smoke_test/
│   ├── execution_context.json
│   ├── bridge.env
│   ├── fxhoudinimcp.local.json
│   ├── mcp/
│   ├── outputs/
│   └── logs/
├── project_image_to_3d_smoke_test/
│   ├── execution_context.json
│   ├── bridge.env
│   ├── fxhoudinimcp.local.json
│   ├── mcp/
│   ├── outputs/
│   └── logs/
├── projects/
│   └── alien-model/
│       ├── README.md
│       ├── plan.md
│       ├── math.md
│       ├── code/
│       ├── notes/
│       └── captures/
└── fxhoudinimcp/
```

`sample/` contains minimal executable smoke-test entrypoints. These scripts do
not own workflow setup directly. On startup they call:

```text
agent-system/runtime/execution_flow.py
```

That system-managed flow creates or reuses `agent-execution/project_<script_stem>/`
and copies `agent-mcp/default/fxhoudinimcp/` into the project as the active MCP
copy at `project_<script_stem>/mcp/`. It also writes project-local
`bridge.env` and `fxhoudinimcp.local.json` files so bridge validation and
Houdini package loading can point at that copied MCP tree.

`projects/` is for active engineering tasks. For example, an alien model rebuild should have its own folder with all planning, math, code, and visual review notes.

`fxhoudinimcp/` is a local validation workbench for bridge/MCP testing.

## Promotion Rule

Workbench files are temporary until they become one of these:

```text
stable runtime code      -> agent-system/, agent-bridge/, agent-mcp/, etc.
reusable skill           -> agent-skill/
curated knowledge case   -> agent-knowledge/cases/builtin/
local generated outputs  -> ignored, stays local
```

Generated outputs should live under `outputs/` or `captures/` folders and are ignored by git when they are large or local-only.
