# CLAUDE.md — VON virtual try-on core

## What this repo is
Core AI for a virtual try-on product: an eligibility gate (person photo has the body regions the requested
items need) + try-on stages run on ComfyUI. SaaS is out of scope (see saas/). Accuracy first, speed second.

## Read before working
- docs/01-features.md (F1-F9, acceptance criteria) · docs/02-pipeline.md · docs/03-architecture.md
- docs/05-milestones.md (M0-M7) · docs/DECISIONS.md · docs/PROGRESS.md (where we are)
- docs/06-models-and-licenses.md before touching any model choice

## Rules
- Keep feature IDs (F*) and milestone IDs (M*) stable. Reference them in commit messages.
- Work one milestone at a time; finish with `pytest` green and an entry in docs/PROGRESS.md.
- Any new choice (model, threshold, stage order, library) → add a row to docs/DECISIONS.md, never delete rows.
- Issue codes in von_core/messages.py are an API: never rename; add new codes with vi + en messages.
- Thresholds live in config/eligibility_rules.json, engines in config/engines.json. Do not hard-code them.
- Workflow templates in workflows/api/ are API format with `{{PLACEHOLDER}}` leaves; keep `_von.status`
  accurate (DRAFT until a real ComfyUI run succeeded, then VERIFIED + date).
- Never invent ComfyUI node class names, input names, model filenames or API facts. Check the node source,
  the exported API JSON, or the model card. If unknown, mark it `verify` and tell the user.
- Production profiles (`gpu`, `gpu_fast`) may only use weights licensed for commercial use (D-007).
  Non-commercial models (CatVTON, IDM-VTON, FLUX.1-dev family, FLUX.2 klein 9B) only in eval-only profiles named `research_*`.
- The gate must run before any GPU work. Rejected requests must never reach ComfyUI.
- Never commit photos of real people, `.env`, weights, or `runs/`. Fixtures are fictional and must say so.
- Do not expose ComfyUI on a public interface; use 127.0.0.1 + SSH tunnel.
- Measure, don't guess: performance claims need a `scripts/benchmark.py` run (warm, p50/p95, GPU name).

## Commands
- Tests: `pytest`
- Gate only: `python scripts/check_image.py --person P --top T [--bottom B --bottom-length long] [--shoes S]`
- End to end: `python scripts/run_tryon.py --person P ... --profile mock|mac|gpu|gpu_fast`
- Benchmark: `python scripts/benchmark.py --manifest data/eval/manifest.csv --profile gpu --repeat 3`
- Thử ảnh của bạn (keypoints + gate cho mọi kiểu yêu cầu): `python scripts/debug_pose.py --person data/<ảnh>.jpg`
- Trang test cục bộ (upload ảnh, xem gate + kết quả): `python scripts/serve_demo.py` → http://127.0.0.1:8765
- Fixture pose (no model): add `--pose fixture:fixtures/pose/full_body_front.json`
- ComfyUI server: `cd ../ComfyUI && source .venv/bin/activate && python main.py --listen 127.0.0.1 --port 8188`

## Code layout
- von_core/eligibility.py — rules engine (F1, F2) · regions.py — keypoints → region facts
- von_core/pose.py — RtmlibPoseBackend, FixturePoseBackend · keypoints.py — COCO-WholeBody indices (verify D-004)
- von_core/engines.py — mock / comfy / comfy_shoes · compose.py — feet crop + paste back (F4)
- von_core/pipeline.py — stage plan + artifacts (F5) · comfy_client.py — HTTP client + template fill (F7)
- comfyui_nodes/ComfyUI-VON — gate/crop/paste nodes for the ComfyUI UI

## Style
- Python ≥3.10, type hints, small pure functions, no new heavy deps without a DECISIONS row.
- Every new rule or engine gets a test (fixture case in fixtures/requests/ or a unit test).
- User-facing text: Vietnamese first, English second.

## Project skills & agents
- Skills: .claude/skills/add-tryon-engine, tune-gate-rules, run-eval
- Agents: .claude/agents/qa-reviewer (read-only), license-auditor (read-only)
- Commands: /build-milestone M<n>, /review
