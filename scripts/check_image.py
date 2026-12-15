#!/usr/bin/env python3
"""Run only the eligibility gate. Example:
  python scripts/check_image.py --person data/me.jpg --shoes data/sneaker.jpg
"""
import argparse
import json

from _common import add_item_args, items_from_args, load_env

load_env()
from von_core import eligibility  # noqa: E402
from von_core.pose import make_backend  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    add_item_args(ap)
    ap.add_argument("--rules")
    a = ap.parse_args()
    rep, _ = eligibility.run(a.person, items_from_args(a), make_backend(a.pose), eligibility.load_rules(a.rules))
    d = rep.to_dict()
    d["regions"].pop("visible_points", None)
    print(json.dumps(d, ensure_ascii=False, indent=2))
    raise SystemExit(0 if rep.ok else 2)


if __name__ == "__main__":
    main()
