---
name: tune-gate-rules
description: Tune or extend VON eligibility gate rules (thresholds, required body regions, new issue codes) using labelled photos. Use when the gate rejects good photos or lets bad ones through.
---
# Tune gate rules

1. Collect failing photos into data/eval/ with `expected_status` in manifest.csv.
2. Run `python scripts/check_image.py --person <img> ...` on each and read `regions` (visible points, foot_length_px, person_height_ratio, quality).
3. Change thresholds only in config/eligibility_rules.json. New region → `regions` + `region_issue_codes` + `category_requirements`.
4. New issue code → von_core/messages.py (vi + en), docs/04-data-model.md list.
5. Add a fictional fixture in fixtures/pose/ and a case in fixtures/requests/ reproducing the situation.
6. `pytest`, then `scripts/benchmark.py --profile mock` to get gate accuracy on the real set (target ≥95%, false reject ≤3%).
7. Log the old → new values and the accuracy change in docs/DECISIONS.md (D-005 follow-up row).
