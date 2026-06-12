# Evaluation Features Copied From 3DCodeBench

Source:

```text
/Users/fengruiding/Downloads/3dcodebench/
```

Copied metric modules:

| Feature | Local file | Notes |
|---|---|---|
| Executability Pass Rate | `metrics/executability.py` | Reads per-instance `renders/render_log.json` and reports pass rate plus failure buckets. Currently assumes the render log format from 3DCodeBench. |
| Render Latency | `metrics/executability.py`, `core/render.py` | `render_log.json` contains `latency_s`; executability aggregates `mean_latency_s`. |
| Shape Chamfer Distance | `metrics/shape_chamfer.py` | Samples reference/generated GLBs and computes Chamfer plus yaw-min Chamfer. |
| SigLIP2 Image Similarity | `metrics/image_similarity.py` | Use `--encoder siglip2`. Computes rendered-reference image cosine and best assignment. |
| Text-Image Similarity | `metrics/text_image_similarity.py` | SigLIP2 text-to-render similarity for text-to-3D. |
| Uni3D Shape Similarity | `metrics/shape_uni3d.py` | Uni3D 3D-to-3D plus optional text/image-to-3D cosine. Needs Uni3D/OpenCLIP setup. |
| DINOv2 / DINOv3 Image Similarity | `metrics/image_similarity.py` | Use `--encoder dinov2` or `--encoder dinov3`. |
| LLM-as-Judge | `metrics/llm_judge/` | Pairwise/absolute judge utilities and prompts copied from 3DCodeBench. |

Copied support modules:

```text
core/render.py
core/export_glb.py
core/runner.py
core/providers.py
core/inputs.py
core/feedback.py
core/visual_critique.py
core/model_api_price.py
```

Important: these files are copied as 3DCodeBench references. The metric scripts
can be reused once outputs follow the expected `agent-benchmark/data` and
`agent-benchmark/results` layout. The execution, render, and export support code
still targets Blender and must be adapted or replaced for Houdini.
