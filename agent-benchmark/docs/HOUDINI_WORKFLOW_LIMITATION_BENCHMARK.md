# Houdini Workflow Limitation Benchmark

## Goal

Measure two separate questions:

1. Whether generated Houdini node graphs look more like a human procedural workflow.
2. Whether the final generated model quality improves.

These must be separated. A model can use better SOP nodes but still make a bad
object; the Pikachu run is already an example of that failure mode.

## Existing Assets

- `agent-benchmark/benchmark/categories`: 212 reference cases with prompt text and
  Blender reference scripts.
- `agent-knowledge/cases/Houdini_落于ivi_大合集`: one local Houdini collection
  wrapper, with `manifest.json`, one raw Eagle pack, and one raw `.hip`.
- `agent-knowledge/indexes/cases/houdini_luoyuivi_collection.json`: collection
  summary metadata, not a per-node human workflow index.

Current limitation: retrieval mostly sees titles/metadata. It does not learn
internal node graph motifs from human `.hip` files unless we extract those graphs
into searchable records.

## Metrics

### Workflow Metrics

Run:

```bash
python3 agent-benchmark/scripts/analyze_houdini_workflow_benchmark.py \
  --summary-only \
  --houdini-output agent-execution/project_text_to_3d_smoke_test/outputs/text_to_3d_smoke/report.json \
  --out agent-benchmark/results/houdini_workflow_probe/pikachu_current.json
```

Key fields:

- `primitive_ratio`: lower is better, but not sufficient.
- `unique_sop_count`: breadth of node usage.
- `family_count`: number of procedural SOP families used.
- `family_hits`: which families were actually used.
- `procedural_workflow_score`: coarse structural score for comparison across runs.

### Quality Metrics

For the final benchmark table, use:

- executability: script runs, no blocking audit, post-audit passes.
- visual task score: LLM/manual rubric from rendered views.
- part correctness: object-specific required parts exist and are placed correctly.
- shape/image similarity: only after Houdini export/render is connected to the
  existing 3DCodeBench metric adapters.

## Human Houdini Project Breakdown

Needed extraction from `.hip`/case files:

- case title/category
- node type histogram
- SOP graph topology
- named subnet/network boxes
- motif labels, for example curve sweep, copy-to-points radial array, VDB union,
  projection patch, attribute transfer, path/edge transport, boolean shaping
- short natural-language workflow summary

Without this extraction, retrieval cannot reliably teach construction style; it
only retrieves titles like "matrix transform" or "surface line".

## Limitation Ladder

### Stage 1: Skill Transfer, Minimal Case

Question: if the retrieved skill is only "rotation/radial copy", can the model
make eight legs?

Recommended prompts:

- "Create a simple crab body with eight walking legs arranged symmetrically by
  rotating or copying one leg module."
- "Create an eight-spoke creature: one curved leg module copied around a body by
  rotation."

Pass criteria:

- uses one leg module plus transform/copy/rotation logic, not eight unrelated
  hand-coded legs
- exactly 8 walking legs or 4 mirrored pairs
- legs attach to body and are visually readable
- workflow uses a copy/array/rotation family

### Stage 2: Character Proportion

Question: can it preserve ratios and semantic part relationships?

Recommended prompts:

- "Create a simple stylized humanoid with correct head/body/arm/leg proportions."
- "Create a Pikachu-like mascot with large head, short body, long ears, cheeks,
  and zigzag tail; preserve character proportions."

Pass criteria:

- correct major proportions
- distinctive parts are present
- appendages are connected
- uses construction patterns for silhouettes/patches, not only primitive stacking

### Stage 3: Scaling Up, Same Difficulty More Parts

Question: when the modeling difficulty is unchanged but part count increases, does
it fail by omission, layout collapse, or primitive fallback?

Recommended prompts:

- "Create a crab with carapace, two claws, eight walking legs, eye stalks, and
  colored shell patches."
- "Create a simple insect with body, head, six legs, two antennae, wings, eyes,
  and repeated shell markings."

Pass criteria:

- part count remains correct
- repeated modules are generated from procedural reuse
- node graph remains organized into modules/network boxes
- visual feedback does not accept incomplete recognizable placeholders

## Experimental Comparison

Run each stage under at least these conditions:

- `baseline`: no case retrieval or title-only retrieval
- `node_prompt_only`: expanded SOP prompt, no human `.hip` graph extraction
- `retrieval_title`: current retrieval over titles/metadata
- `retrieval_graph`: future retrieval over extracted human node motifs

This isolates where the limitation is:

- baseline fails: model lacks Houdini procedural priors
- node_prompt_only improves workflow but not quality: prompt helps node choice only
- retrieval_title no better than prompt: metadata retrieval is too shallow
- retrieval_graph improves: human project graph extraction is the missing piece

