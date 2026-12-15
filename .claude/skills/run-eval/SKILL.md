---
name: run-eval
description: Run the VON accuracy/latency evaluation and write results to docs/PROGRESS.md. Use when comparing engines, profiles, step counts, or GPUs.
---
# Run evaluation

1. Confirm ComfyUI is running (`curl -s http://127.0.0.1:8188/system_stats`) unless profile is mock.
2. `python scripts/benchmark.py --manifest data/eval/manifest.csv --profile <p> --repeat 3 --warmup 1`
3. Open `runs/bench-*/review.html`; ask the user to fill `ratings_template.csv` (rubric in docs/07-evaluation.md). Do not invent ratings.
4. Summarise: gate accuracy, rubric means, e2e p50/p95, GPU (`nvidia-smi --query-gpu=name,memory.used --format=csv`).
5. Append a row to the table in docs/PROGRESS.md. Compare with the previous row for the same manifest.
