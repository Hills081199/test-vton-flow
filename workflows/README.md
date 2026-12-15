# Workflows

- `api/*.api.json` — **API format** templates used by `von_core` (sent to `POST /prompt`).
  - `{{NAME}}` string leaves are replaced by `von_core.comfy_client.fill_template` (type preserved).
  - The top-level `_von` key is documentation only and is stripped before sending.
  - All templates are **DRAFT** until verified in milestone M2/M4 (see `_von.verify`).
- `ui/` — UI-format graphs you save from ComfyUI for visual debugging (save them here; not used by code).

How to verify a template: build the graph in the ComfyUI UI → run once manually →
Workflow menu → Export (API) → copy node class names / input names / enum values into the template,
keep the placeholders. Then run `python scripts/run_tryon.py ... --profile mac` (or `gpu`).

The demo graph with the gate inside ComfyUI (custom nodes from `comfyui_nodes/ComfyUI-VON`):
`LoadImage(person) → VON Eligibility Check → VON Gate → [try-on nodes] → SaveImage`.
In production the gate runs in Python **before** queuing (cheaper: rejected requests never touch the GPU queue).
