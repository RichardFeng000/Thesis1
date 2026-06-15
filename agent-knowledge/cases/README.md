# Knowledge Cases

This folder is for Houdini modeling and workflow cases.

```text
builtin/   Small curated cases that are safe to commit.
<case>/    Local or curated case folders. Large raw assets are ignored by git.
```

Case notes should explain:

- the reference goal or source scene;
- the Houdini node construction strategy;
- important node groups and stage outputs;
- what the Agent should learn from the case;
- which generated images or assets are local-only.

Large screenshots, captures, `.hip` files, downloaded references, and generated assets should stay in ignored case asset folders. Commit lightweight README, manifest, and index files when useful.
