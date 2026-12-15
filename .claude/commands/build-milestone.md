---
description: Implement one milestone from docs/05-milestones.md end to end
argument-hint: M<number>
---
Build milestone $ARGUMENTS.

1. Read CLAUDE.md, docs/05-milestones.md (row $ARGUMENTS), docs/01-features.md (features it touches), docs/DECISIONS.md, docs/PROGRESS.md.
2. List the concrete tasks and the acceptance criteria you will prove. Ask me only about decisions still "proposed" that block this milestone.
3. Implement in small steps. Add/extend tests (fixtures in fixtures/requests/ for gate rules).
4. Run `pytest`. For GPU/ComfyUI milestones also run `scripts/run_tryon.py` or `scripts/benchmark.py` and record real numbers.
5. Never mark a workflow template VERIFIED without a successful real ComfyUI run.
6. Update docs/PROGRESS.md (date, what changed, numbers, next step) and docs/DECISIONS.md for any new choice.
7. Finish with a short report: done / not done / what I must check by eye.
