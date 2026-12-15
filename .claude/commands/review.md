---
description: Review current changes against specs, licenses and safety rules
---
Review the working-tree changes (`git diff` and new files).

Check:
- Acceptance criteria in docs/01-features.md for the touched F-IDs still hold; tests cover new behaviour.
- Issue codes unchanged; new codes have vi + en messages and a test.
- No thresholds or model names hard-coded outside config/ and workflows/.
- No non-commercial weights in `gpu`/`gpu_fast` profiles (docs/06-models-and-licenses.md).
- No secrets, no real-person photos, no weights, no runs/ added.
- Templates: `_von.status` honest (DRAFT vs VERIFIED).
- Gate still runs before any ComfyUI call.
Use the qa-reviewer and license-auditor agents when relevant. Report findings by severity with file:line.
