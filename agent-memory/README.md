# agent-memory

Long-term memory, preferences, habits, and traces.

Responsibilities:

- User preferences and usage habits.
- Preferred MCP provider and skill history.
- Episodic, semantic, procedural, preference, and habit memory.
- Generation traces and visual stage outputs.
- Reflection, growth tracking, reward signals, and training data.

Sensitive secrets such as API keys and tokens should not be stored here in plaintext.

Generated visual traces live under `traces/` and user-specific JSONL training data lives under `training-data/`; both are local runtime data and are ignored by git except for directory placeholders.

See `doc/memory-strategy.md`.
