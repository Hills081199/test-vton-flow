#!/usr/bin/env python3
"""End-to-end try-on. Examples:
  python scripts/run_tryon.py --person data/me.jpg --top data/shirt.jpg --profile mock
  python scripts/run_tryon.py --person data/me.jpg --top data/shirt.jpg --bottom data/jeans.jpg --shoes data/shoe.jpg --profile gpu
Outputs go to runs/<run_id>/ (result.png, stage*.png, result.json).
"""
import argparse
import json
import os

from _common import add_item_args, items_from_args, load_env

load_env()
from von_core.pipeline import PipelineConfig, run_tryon  # noqa: E402
from von_core.pose import make_backend  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    add_item_args(ap)
    ap.add_argument("--profile", default=os.environ.get("VON_PROFILE", "mock"))
    ap.add_argument("--comfy-url", default=os.environ.get("COMFYUI_URL", "http://127.0.0.1:8188"))
    ap.add_argument("--rules")
    a = ap.parse_args()
    cfg = PipelineConfig(profile=a.profile, comfy_url=a.comfy_url, rules_path=a.rules)
    res = run_tryon(a.person, items_from_args(a), make_backend(a.pose), cfg)
    res["eligibility"]["regions"].pop("visible_points", None)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    raise SystemExit({"completed": 0, "rejected": 2}.get(res["status"], 1))


if __name__ == "__main__":
    main()
