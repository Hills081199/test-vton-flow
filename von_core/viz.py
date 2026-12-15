"""Debug drawings: keypoint overlay, boxes, per-point table. Pure functions, no I/O."""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

from .keypoints import KP
from .types import PersonPose

# COCO body + foot links (indices of keypoints.KP)
LINKS = [(0, 1), (0, 2), (1, 3), (2, 4), (5, 6), (5, 7), (7, 9), (6, 8), (8, 10), (5, 11), (6, 12), (11, 12),
         (11, 13), (13, 15), (12, 14), (14, 16), (15, 17), (15, 18), (15, 19), (16, 20), (16, 21), (16, 22)]
GREEN, ORANGE, RED, WHITE = (0, 200, 0), (0, 140, 255), (0, 0, 230), (255, 255, 255)


def point_status(name: str, person: PersonPose, regions: Dict[str, Any], min_score: float) -> str:
    """visible | dropped (score ok but anatomically impossible) | low (score below min_score)."""
    if name in (regions.get("inconsistent_points") or []):
        return "dropped"
    return "visible" if person.scores[KP[name]] >= min_score else "low"


def point_table(person: PersonPose, regions: Dict[str, Any], min_score: float) -> List[Dict[str, Any]]:
    rows = []
    for name, idx in KP.items():
        x, y = person.keypoints[idx]
        rows.append({"index": idx, "name": name, "x": round(float(x), 1), "y": round(float(y), 1),
                     "score": round(float(person.scores[idx]), 2), "status": point_status(name, person, regions, min_score)})
    return rows


def draw_pose(image_bgr: np.ndarray, person: PersonPose, regions: Dict[str, Any], min_score: float) -> np.ndarray:
    out = image_bgr.copy()
    h, w = out.shape[:2]
    r = max(4, min(h, w) // 150)
    fs = max(0.4, min(h, w) / 1600)
    st = {n: point_status(n, person, regions, min_score) for n in KP}
    names = list(KP)
    for a, b in LINKS:
        if st[names[a]] == "visible" and st[names[b]] == "visible":
            cv2.line(out, tuple(int(v) for v in person.keypoints[a]), tuple(int(v) for v in person.keypoints[b]), WHITE, max(1, r // 3))
    for n, idx in KP.items():
        x, y = (int(v) for v in person.keypoints[idx])
        col = {"visible": GREEN, "dropped": ORANGE, "low": RED}[st[n]]
        cv2.circle(out, (x, y), r, col, -1)
        cv2.circle(out, (x, y), r, (0, 0, 0), 1)
        if st[n] != "low" or idx < 17:
            cv2.putText(out, str(idx), (x + r + 2, y - r), cv2.FONT_HERSHEY_SIMPLEX, fs, col, max(1, r // 4))
    legend = [("thay duoc", GREEN), ("bi loai: vo ly giai phau", ORANGE), (f"diem thap < {min_score}", RED)]
    for i, (t, c) in enumerate(legend):
        cv2.circle(out, (14, 18 + 22 * i), 6, c, -1)
        cv2.putText(out, t, (28, 23 + 22 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 3)
        cv2.putText(out, t, (28, 23 + 22 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.55, WHITE, 1)
    return out


def draw_box(image_bgr: np.ndarray, box: Tuple[int, int, int, int], label: str, color=(0, 0, 255)) -> np.ndarray:
    out = image_bgr.copy()
    x0, y0, x1, y1 = box
    t = max(2, min(out.shape[:2]) // 300)
    cv2.rectangle(out, (x0, y0), (x1, y1), color, t)
    cv2.putText(out, label, (x0 + 4, max(18, y0 + 18)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
    return out


def thumb(image_bgr: np.ndarray, max_side: int = 768) -> np.ndarray:
    h, w = image_bgr.shape[:2]
    s = max_side / max(h, w)
    return image_bgr if s >= 1 else cv2.resize(image_bgr, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
