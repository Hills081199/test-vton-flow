#!/usr/bin/env python3
"""Accuracy + latency benchmark over a manifest (F6).

manifest CSV columns (paths relative to the manifest):
  case_id,person,top,bottom,bottom_length,one_piece,one_piece_length,shoes,photo_type,expected_status
expected_status: pass | retake_person | replace_garment | retake_both  (empty = don't score the gate)

Writes runs/bench-<ts>/: summary.csv, gate_metrics.json, latency.json, review.html, ratings_template.csv
  python scripts/benchmark.py --manifest data/eval/manifest.csv --profile gpu --repeat 3
"""
import argparse
import csv
import html
import json
import os
import statistics
import time

from _common import ROOT, load_env

load_env()
from von_core.pipeline import PipelineConfig, run_tryon  # noqa: E402
from von_core.pose import make_backend  # noqa: E402
from von_core.types import Item  # noqa: E402


def items_of(row, base):
    out = []
    pt = row.get("photo_type") or "auto"
    for cat, key, lkey in (("top", "top", None), ("bottom", "bottom", "bottom_length"),
                           ("one_piece", "one_piece", "one_piece_length"), ("shoes", "shoes", None)):
        if row.get(key):
            out.append(Item(cat, os.path.join(base, row[key]), length=(row.get(lkey) or None) if lkey else None, photo_type=pt))
    return out


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(q * (len(xs) - 1))))] if xs else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--profile", default="mock")
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--warmup", type=int, default=1, help="untimed runs of the first case (model load)")
    ap.add_argument("--pose", default=os.environ.get("VON_POSE_BACKEND", "rtmlib"))
    ap.add_argument("--comfy-url", default=os.environ.get("COMFYUI_URL", "http://127.0.0.1:8188"))
    a = ap.parse_args()

    base = os.path.dirname(os.path.abspath(a.manifest))
    rows = list(csv.DictReader(open(a.manifest, encoding="utf-8")))
    out = os.path.join(ROOT, "runs", "bench-" + time.strftime("%Y%m%d-%H%M%S"))
    os.makedirs(out, exist_ok=True)
    cfg = PipelineConfig(profile=a.profile, comfy_url=a.comfy_url, out_dir=os.path.join(out, "runs"))
    pose = make_backend(a.pose)

    if rows and a.warmup:
        for _ in range(a.warmup):
            run_tryon(os.path.join(base, rows[0]["person"]), items_of(rows[0], base), pose, cfg)

    summary, gate_total, gate_ok, e2e, gate_ms = [], 0, 0, [], []
    for row in rows:
        for r in range(a.repeat):
            res = run_tryon(os.path.join(base, row["person"]), items_of(row, base), pose, cfg)
            st = res["eligibility"]["status"]
            exp = (row.get("expected_status") or "").strip()
            if exp and r == 0:
                gate_total += 1
                gate_ok += int(exp == st)
            gate_ms.append(res["timings_ms"]["gate"] or 0)
            if res["status"] == "completed":
                e2e.append(res["timings_ms"]["total"])
            summary.append({"case_id": row["case_id"], "repeat": r, "status": res["status"], "gate_status": st,
                            "expected_status": exp, "codes": "|".join(i["code"] for i in res["eligibility"]["issues"]),
                            "total_ms": res["timings_ms"]["total"], "output": res.get("output_image") or "",
                            "error": res.get("error", "")})

    with open(os.path.join(out, "summary.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0].keys()) if summary else ["case_id"])
        w.writeheader()
        w.writerows(summary)
    json.dump({"scored": gate_total, "correct": gate_ok, "accuracy": (gate_ok / gate_total) if gate_total else None},
              open(os.path.join(out, "gate_metrics.json"), "w"), indent=2)
    json.dump({"profile": a.profile, "n_completed": len(e2e), "e2e_p50_ms": pct(e2e, 0.5), "e2e_p95_ms": pct(e2e, 0.95),
               "e2e_mean_ms": statistics.mean(e2e) if e2e else None, "gate_p50_ms": pct(gate_ms, 0.5)},
              open(os.path.join(out, "latency.json"), "w"), indent=2)

    # Human review sheet: rate each result 1-5 on the rubric in docs/07-evaluation.md
    firsts = [s for s in summary if s["repeat"] == 0]
    with open(os.path.join(out, "ratings_template.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["case_id", "garment_fidelity", "fit_and_drape", "shape_length", "identity_body", "artifacts", "notes"])
        for s in firsts:
            w.writerow([s["case_id"], "", "", "", "", "", ""])
    cells = []
    for s, row in zip(firsts, rows):
        imgs = [os.path.join(base, row["person"])] + [os.path.join(base, row[k]) for k in ("top", "bottom", "one_piece", "shoes") if row.get(k)]
        if s["output"]:
            imgs.append(s["output"])
        tags = "".join(f'<img src="file://{html.escape(p)}">' for p in imgs)
        cells.append(f"<tr><td><b>{html.escape(s['case_id'])}</b><br>{s['status']}<br>{html.escape(s['codes'])}</td><td>{tags}</td></tr>")
    open(os.path.join(out, "review.html"), "w", encoding="utf-8").write(
        "<html><meta charset=utf-8><style>img{height:320px;margin:2px}td{vertical-align:top;font:13px sans-serif}</style>"
        f"<table>{''.join(cells)}</table></html>")
    print(json.dumps(json.load(open(os.path.join(out, "latency.json"))), indent=2))
    print(json.dumps(json.load(open(os.path.join(out, "gate_metrics.json"))), indent=2))
    print("report:", out)


if __name__ == "__main__":
    main()
