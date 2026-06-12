# Houdini Benchmark Rebuild Plan

## 1. Goal

We are rebuilding the project into a Houdini-centered benchmark for scoring how well VLMs generate procedural 3D models.

The target workflow is:

```text
reference object
  -> reference GLB + reference multi-view renders
  -> VLM prompt
  -> generated Houdini Python / node graph
  -> headless Houdini execution
  -> generated GLB + generated multi-view renders
  -> automatic metrics + optional human inspection in Houdini
```

The benchmark should answer three questions:

1. Can a VLM produce executable Houdini code or node specs?
2. Does the generated shape match the reference geometry?
3. Does the generated model look like the reference from canonical views?

The score is not based on text descriptions anymore. Text output is only an intermediate artifact.

## 2. What We Keep From 3DCodeBench

The useful design from `/Users/fengruiding/Downloads/3dcodebench` is the evaluation contract:

```text
agent-benchmark/data/houdini_eval/<instance>/
  glb/<instance>.glb
  images/Image_005.png
  images/Image_015.png
  images/Image_025.png
  images/Image_035.png
  prompt_description.txt

agent-benchmark/results/<task>/<model>/<instance>/
  <instance>.py
  glb/<instance>.glb
  renders/Image_005.png
  renders/Image_015.png
  renders/Image_025.png
  renders/Image_035.png
  _logs/*.json
  _metrics/*.json
```

We should adapt, not blindly copy, the following metrics:

| Metric | Source | Role in our benchmark |
|---|---|---|
| Chamfer distance | `metrics/shape_chamfer.py` | Main geometry distance. Lower is better. Uses sampled point clouds from reference and generated GLBs. |
| Uni3D similarity | `metrics/shape_uni3d.py` | Learned 3D semantic/shape similarity. Higher is better. Needs GPU and Uni3D/OpenCLIP setup. |
| Image similarity | `metrics/image_similarity.py` | Rendered-view similarity using SigLIP/DINO. Higher is better. Handles yaw/view mismatch using Hungarian assignment. |

Important scoring behavior to keep:

- `conditional_mean`: average only over successfully generated/loadable outputs.
- `penalized_mean`: failures count as zero similarity, or as a finite bad Chamfer penalty.
- Per-instance JSON records with status codes, not just final averages.
- Yaw/view mismatch tolerance:
  - Chamfer: test 0/90/180/270 degree yaw rotations.
  - Image similarity: compute a 4x4 view cosine matrix and use best assignment.

## 3. What Changes For Houdini

3DCodeBench evaluates Blender Python. Our benchmark evaluates Houdini generation.

The equivalent execution stages are:

| 3DCodeBench stage | Houdini version |
|---|---|
| Generated Blender script | Generated Houdini Python script or JSON node spec |
| `blender --background --python` | `hython` or `houdini -foreground` batch execution |
| Blender scene mesh objects | Houdini SOP geometry under a standard output node |
| Blender GLB export | Houdini export to GLB/OBJ/USD, preferably GLB for metric compatibility |
| Blender turntable renderer | Houdini/Karma or OpenGL viewport render with fixed cameras |

For metric compatibility, every successful Houdini output must become:

```text
agent-benchmark/results/houdini_<task>/<model>/<instance>/glb/<instance>.glb
agent-benchmark/results/houdini_<task>/<model>/<instance>/renders/Image_005.png
agent-benchmark/results/houdini_<task>/<model>/<instance>/renders/Image_015.png
agent-benchmark/results/houdini_<task>/<model>/<instance>/renders/Image_025.png
agent-benchmark/results/houdini_<task>/<model>/<instance>/renders/Image_035.png
```

The metrics should not need to know whether the model came from Blender, Houdini, or another DCC once GLB/renders exist.

## 4. Benchmark Tasks

Start with two tasks.

### Task A: Image-to-Houdini

Input:

- Four reference views: `Image_005/015/025/035.png`
- Optional short text description

Output:

- Houdini Python script or JSON node graph that reconstructs the object.

This is the main VLM task and should be the first implementation target.

### Task B: Text-to-Houdini

Input:

- `prompt_description.txt`

Output:

- Houdini Python script or JSON node graph.

This is useful as a baseline, but should not block Task A.

## 5. Dataset Requirements

Each benchmark instance should contain:

```text
agent-benchmark/data/houdini_eval/<instance>/
  glb/<instance>.glb
  images/Image_005.png
  images/Image_015.png
  images/Image_025.png
  images/Image_035.png
  prompt_description.txt
  metadata.json
```

`metadata.json` should include:

```json
{
  "instance": "example_chair_001",
  "category": "chair",
  "source": "ShapeNet | Objaverse | handmade_houdini | other",
  "difficulty": "simple | medium | hard",
  "reference_asset": "relative/path/to/source",
  "notes": ""
}
```

Initial dataset recommendation:

- 10 instances for the first working pass.
- Mix simple, medium, and hard shapes.
- Prefer instances that already have reference GLBs in `assets/ShapeNetCore.v2` or local Objaverse assets.
- Add handmade Houdini references later after the pipeline is stable.

## 6. New Project Structure

Create a new benchmark workspace instead of continuing the old three-view-description route:

```text
agent-benchmark/
  benchmark/
    README.md
    categories/
  docs/
    REBUILD_PLAN.md
  configs/
    models.example.json
  core/
    runner.py
    render.py
    export_glb.py
  data/
    houdini_eval/
  data_pipeline/
    README.md
    operators/
  prompts/
    image_to_houdini_system.md
    text_to_houdini_system.md
  tasks/
    text_to_3d/
    image_to_3d/
    multi_turn/
    coding_agent/
  scripts/
    prepare_dataset.py
    run_inference.py
    houdini_execute.py
    houdini_export.py
    houdini_render.py
    run_metrics.py
    aggregate_scores.py
  metrics/
    shape_chamfer.py
    shape_uni3d.py
    image_similarity.py
  schemas/
    node_spec.schema.json
    result_record.schema.json
  results/
    houdini_image_to_3d/
    houdini_text_to_3d/
```

The first implementation should focus on scripts and schemas. A plugin UI inside Houdini can come later.

## 7. Standard Output Contract

Each VLM trial should produce:

```text
agent-benchmark/results/<task>/<model>/<instance>/
  <instance>.py
  raw_response.json
  generation_log.json
  execution_log.json
  glb/
    <instance>.glb
    export_log.json
  renders/
    Image_005.png
    Image_015.png
    Image_025.png
    Image_035.png
    render_log.json
  _metrics/
    shape_chamfer.json
    shape_uni3d.json
    image_similarity_siglip2.json
```

Required status values:

- `OK`
- `NO_RESPONSE`
- `PARSE_ERROR`
- `ERR_EXEC`
- `ERR_NO_GEOMETRY`
- `ERR_EXPORT`
- `ERR_RENDER`
- `ERR_TIMEOUT`
- `NO_GEN_GLB`
- `BAD_GEN_MESH`

## 8. Scoring Protocol

Primary metrics:

1. Executability
   - `success_rate = OK executions / all instances`
   - Must be reported before quality metrics.

2. Chamfer
   - Reference GLB vs generated GLB.
   - Normalize both point clouds to unit sphere.
   - Report `cd` and `cd_yawmin`.
   - Lower is better.

3. Uni3D
   - Reference GLB vs generated GLB cosine.
   - Optional image/text-to-3D cosine depending on task.
   - Higher is better.

4. Image similarity
   - Reference renders vs generated renders.
   - Report view-paired and best-assignment.
   - Higher is better.

Recommended leaderboard columns:

```text
model
task
n_instances
exec_success_rate
chamfer_yawmin_penalized
uni3d_3d_3d_penalized
image_best_assignment_penalized
cost_usd
latency_s
```

## 9. First Milestone

Milestone 1 should prove the evaluation loop without relying on VLM quality.

Deliverables:

1. Build `agent-benchmark/data/houdini_eval/` with 3 reference instances.
2. Create one manually written generated Houdini script per instance.
3. Execute scripts headlessly through Houdini.
4. Export generated GLBs.
5. Render four canonical views.
6. Run Chamfer and image similarity.
7. Aggregate a CSV summary.

Only after this works should we connect GPT/Claude/Gemini inference.

## 10. Implementation Order

1. Freeze the directory contract and JSON schemas.
2. Implement dataset preparation from existing GLBs.
3. Implement Houdini batch execution/export/render.
4. Port/adapt Chamfer and image similarity metrics.
5. Add Uni3D after the lightweight metrics work.
6. Add VLM inference.
7. Add Houdini viewport comparison tools for manual inspection.
8. Add iterative feedback/refinement.

## 11. Key Decisions

Current decisions:

- Use GLB as the metric interchange format.
- Keep four canonical views named `Image_005/015/025/035.png`.
- Keep 3DCodeBench-style conditional and penalized aggregation.
- Start with scripts, not a full Houdini UI plugin.
- Treat visual/manual inspection in Houdini as a debugging aid, while final benchmark scores come from automatic metrics.

Open decisions:

- Exact Houdini command path and version.
- Whether generated output is Python-only or JSON node spec first.
- Whether reference assets come first from ShapeNet, Objaverse, or handmade Houdini scenes.
- Whether Houdini renderer should be Karma, Mantra, or viewport OpenGL for speed.
