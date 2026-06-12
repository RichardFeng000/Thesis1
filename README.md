# Thesis1 Project Map

This workspace is organized by role:

| Directory | Purpose |
|---|---|
| `assets/` | Large local datasets and third-party assets. Keep raw data here. |
| `docs/` | General notes and command references. |
| `logs/` | Optional runtime logs if needed. |
| `research/` | Literature PDFs, literature notes, and idea-stage research material. |
| `agent-benchmark/configs/` | Shared model/provider YAML configs copied from 3DCodeBench. |
| `agent-benchmark/core/` | 3DCodeBench support code copied as reference for runner/render/export. |
| `agent-benchmark/metrics/` | Copied metric implementations for executability, image, text-image, Chamfer, Uni3D, and LLM judge. |
| `agent-benchmark/tasks/` | Copied 3DCodeBench task runners for text/image/multi-turn/agent settings. |
| `agent-benchmark/prompts/` | Copied 3DCodeBench prompt templates, currently Blender-oriented. |
| `agent-benchmark/data_pipeline/` | Copied 3DCodeBench data pipeline notes and operators. |
| `agent-benchmark/` | Active Houdini mini-benchmark workspace. |
| `agent-benchmark/benchmark/` | Copied 3DCodeBench benchmark data directory structure. |

## Current Experiment

The active rebuild target is:

```bash
agent-benchmark/
```

Design note:

```bash
agent-benchmark/docs/REBUILD_PLAN.md
```

New benchmark outputs should go under:

```bash
agent-benchmark/results/
```

## Notes

- `assets/` is large. Do not duplicate it when reorganizing.
- Historical logs may still mention old paths such as `experiments/week1` or `schedule/week1`; treat those as provenance.
- Python cache files and OS metadata should not be committed or used as project structure.
