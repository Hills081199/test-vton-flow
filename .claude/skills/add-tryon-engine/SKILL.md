---
name: add-tryon-engine
description: Add or swap a try-on engine (new model / ComfyUI workflow) for clothes or shoes in VON. Use when asked to try another VTON model, add a profile, or change workflow templates.
---
# Add a try-on engine

1. Check license in the model card; record it in docs/06-models-and-licenses.md. Non-commercial → only a `research_*` profile.
2. Install the node pack in ComfyUI, build the graph in the UI, run it once on a test image.
3. Export API format. Save as `workflows/api/<engine>.api.json`. Replace inputs with placeholders:
   `{{PERSON_IMAGE}} {{GARMENT_IMAGE}} {{CATEGORY}} {{GARMENT_PHOTO_TYPE}} {{STEPS}} {{CFG}} {{SEED}} {{PROMPT}}` (only those used).
   Add a `_von` block: status (VERIFIED + date), engine, notes.
4. Add the engine to `config/engines.json` (`type`: comfy for clothes, comfy_shoes for shoes; params; category_map).
5. Add or edit a profile. `pytest` (template-fill test runs on every template).
6. Run `scripts/benchmark.py` on the same manifest as the current engine; compare rubric + p50/p95.
7. Add a row to docs/DECISIONS.md (keep / reject, with numbers) and update docs/PROGRESS.md.
