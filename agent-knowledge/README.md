# agent-knowledge

Knowledge and retrieval layer.

Responsibilities:

- Houdini case library in `cases/`.
- Houdini docs and node/VEX/HOM references.
- User-imported external files.
- Keyword, structured, vector, or hybrid retrieval backends.
- Source metadata and traceable knowledge ingestion.

Vector search is optional. The first implementation can use keyword and structured metadata retrieval.

Local downloaded Houdini docs, user imports, generated indexes, vector stores, and user case captures are ignored by git. Curated lightweight cases can be promoted into `cases/builtin/`.

See `doc/knowledge-strategy.md`.
