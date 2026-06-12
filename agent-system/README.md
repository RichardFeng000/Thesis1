# agent-system

Core Agent runtime.

Responsibilities:

- Agent loop and session orchestration.
- Model API abstraction and prompt assembly.
- Planning, tool routing, permissions, and context optimization.
- Text and image+text prompt parsing.
- Generation tracing and visual feedback loops.

This module coordinates other modules but should not own Houdini-specific implementation details.

See `doc/agent-workflow.md` and `doc/generation-workflow.md`.
