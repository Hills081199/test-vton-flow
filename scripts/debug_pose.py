#!/usr/bin/env python3
"""Try your own photo: draw the detected keypoints and show what the gate says for every kind of request.
  python scripts/debug_pose.py --person data/me.jpg
Writes runs/debug/<name>_keypoints.png (green = visible, red = below min_score, numbers = COCO-WholeBody index).
No garment images needed; only the person photo is read. Nothing leaves your machine.
"""
import argparse
import os

import cv2

from _common import ROOT, load_env

load_env()
from von_core import eligibility  # noqa: E402
from von_core.keypoints import KP  # noqa: E402
from von_core.pose import make_backend  # noqa: E402
from von_core.types import Item  # noqa: E402

SCENARIOS = [
    ("chỉ áo", [Item("top", "")]),
    ("chỉ quần dài", [Item("bottom", "", length="long")]),
    ("chỉ quần ngắn", [Item("bottom", "", length="short")]),
    ("áo + quần", [Item("top", ""), Item("bottom", "", length="long")]),
    ("đầm liền thân", [Item("one_piece", "", length="short")]),
    ("chỉ giày", [Item("shoes", "")]),
    ("áo + quần + giày", [Item("top", ""), Item("bottom", "", length="long"), Item("shoes", "")]),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--person", required=True)
    ap.add_argument("--pose", default=os.environ.get("VON_POSE_BACKEND", "rtmlib"))
    ap.add_argument("--rules")
    ap.add_argument("--out", default=os.path.join(ROOT, "runs", "debug"))
    a = ap.parse_args()

    img = cv2.imread(a.person, cv2.IMREAD_COLOR)
    if img is None:
        raise SystemExit(f"cannot read image: {a.person}")
    rules = eligibility.load_rules(a.rules)
    pose = make_backend(a.pose)

    persons = pose.estimate(img)
    print(f"ảnh {img.shape[1]}x{img.shape[0]} · phát hiện {len(persons)} người")
    min_score = rules["keypoints"]["min_score"]
    if persons:
        p = max(persons, key=lambda q: q.top_body_score())
        vis = img.copy()
        for name, idx in KP.items():
            x, y = p.keypoints[idx]
            c = (0, 200, 0) if p.scores[idx] >= min_score else (0, 0, 255)
            cv2.circle(vis, (int(x), int(y)), 6, c, -1)
            cv2.putText(vis, str(idx), (int(x) + 7, int(y) - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, c, 1)
        os.makedirs(a.out, exist_ok=True)
        path = os.path.join(a.out, os.path.splitext(os.path.basename(a.person))[0] + "_keypoints.png")
        cv2.imwrite(path, vis)
        print("keypoints:", path)
        print("điểm chân (cổ chân/bàn chân) — kiểm tra index 17-22 (D-004):")
        for n in ("l_ankle", "r_ankle", "l_big_toe", "l_small_toe", "l_heel", "r_big_toe", "r_small_toe", "r_heel"):
            i = KP[n]
            print(f"  {i:3d} {n:12s} x={p.keypoints[i][0]:7.1f} y={p.keypoints[i][1]:7.1f} score={p.scores[i]:.2f}")

    print()
    for label, items in SCENARIOS:
        issues, reg, t, _ = eligibility.check_person(img, items, pose, rules)
        blocks = [i.code for i in issues if i.severity == "block"]
        warns = [i.code for i in issues if i.severity == "warn"]
        print(f"{label:18s} -> {'PASS' if not blocks else 'CHẶN ' + ','.join(blocks)}" + (f"  (cảnh báo: {','.join(warns)})" if warns else ""))
    if persons:
        print("\nvùng thấy được:", {k: v for k, v in reg.items() if isinstance(v, bool)})
        if reg.get("inconsistent_points"):
            print("điểm bị loại do vô lý giải phẫu:", reg["inconsistent_points"])
        print("thời gian (ms):", {k: round(v) for k, v in t.items()})


if __name__ == "__main__":
    main()
