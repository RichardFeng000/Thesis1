# Houdini Benchmark

This is the new benchmark track for evaluating VLM-generated Houdini procedural models.

The full rebuild plan is in:

```text
agent-benchmark/docs/REBUILD_PLAN.md
```

## Target

Evaluate generated Houdini models against reference models using:

- Executability in Houdini.
- Shape Chamfer distance.
- Uni3D 3D similarity.
- Multi-view image similarity.
- Optional manual side-by-side inspection in Houdini.

## First Working Loop

Do not start with API calls. First prove the local evaluation loop:

```text
reference GLB
  -> reference renders
  -> manual/generated Houdini script
  -> headless Houdini execution
  -> generated GLB
  -> generated renders
  -> metrics
```

## Planned Layout

```text
agent-benchmark/
  benchmark/
    README.md
    categories/
  configs/
  core/
  data/
    houdini_eval/
  data_pipeline/
  docs/
  prompts/
  tasks/
    text_to_3d/
    image_to_3d/
    multi_turn/
    coding_agent/
  scripts/
  metrics/
    llm_judge/
  schemas/
  results/
```

Shared model/provider configs live at:

```text
agent-benchmark/configs/
```

Outputs should follow:

```text
agent-benchmark/data/houdini_eval/<instance>/
agent-benchmark/results/houdini_image_to_3d/<model>/<instance>/
agent-benchmark/results/houdini_text_to_3d/<model>/<instance>/
```

## Metric Sources

The first metric adapters should be based on:

```text
/Users/fengruiding/Downloads/3dcodebench/metrics/shape_chamfer.py
/Users/fengruiding/Downloads/3dcodebench/metrics/shape_uni3d.py
/Users/fengruiding/Downloads/3dcodebench/metrics/image_similarity.py
```

The copied local feature map is:

```text
agent-benchmark/EVALUATION_FEATURES.md
```

Keep their scoring semantics:

- `conditional_mean`: successful/loadable outputs only.
- `penalized_mean`: failures included.
- Yaw/view assignment tolerance.
- Per-instance status records.

## Config Sources

`configs/` currently mirrors `/Users/fengruiding/Downloads/3dcodebench/configs`.
These YAML files are model/provider references and still need to be adapted to
the Houdini runner before real inference.

## Copied 3DCodeBench Structure

The following directories now mirror the original 3DCodeBench layout:

```text
configs/
core/
metrics/
prompts/
tasks/
benchmark/
data_pipeline/
```

They are copied as references. Blender-specific execution, render, export, and
prompt text still need Houdini adaptation.

## Next Build Step

Implement the scaffold in this order:

1. `schemas/`: result and node-spec schemas.
2. `scripts/prepare_dataset.py`: build `agent-benchmark/data/houdini_eval`.
3. `scripts/houdini_execute.py`: run generated scripts in headless Houdini.
4. `scripts/houdini_export.py`: export GLB.
5. `scripts/houdini_render.py`: render canonical views.
6. `metrics/shape_chamfer.py` and `metrics/image_similarity.py`.
7. `scripts/run_metrics.py` and `scripts/aggregate_scores.py`.
8. VLM inference.
