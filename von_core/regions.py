"""Turn keypoints into body-region visibility facts used by the rules."""
from __future__ import annotations

from typing import Any, Dict

import numpy as np

from .keypoints import KP
from .types import PersonPose


def _visible(p: PersonPose, name: str, w: int, h: int, min_score: float, margin: float) -> bool:
    i = KP[name]
    if p.scores[i] < min_score:
        return False
    x, y = p.keypoints[i]
    return (-margin <= x <= w + margin) and (-margin <= y <= h + margin)


def _drop_inconsistent_legs(p: PersonPose, vis: Dict[str, bool], ccfg: Dict[str, Any]) -> list:
    """Pose models still 'guess' legs that are outside the frame. In a standing photo y grows hip < knee < ankle.
    If a knee is not below its hip, or an ankle is not below its knee (both with score >= min_score), the lower
    body is not really in the photo: mark the knee/ankle on that side as not visible. Returns dropped names."""
    if not ccfg.get("enabled"):
        return []
    min_score = ccfg.get("min_score", 0.2)
    dropped = set()
    for side in ("l", "r"):
        hip, knee, ankle = f"{side}_hip", f"{side}_knee", f"{side}_ankle"
        y = {n: float(p.keypoints[KP[n]][1]) for n in (hip, knee, ankle)}
        ok = {n: p.scores[KP[n]] >= min_score for n in (hip, knee, ankle)}
        if ok[hip] and ok[knee] and y[knee] <= y[hip]:
            dropped.add(knee)
        if ok[knee] and ok[ankle] and y[ankle] <= y[knee]:
            dropped.update((knee, ankle))
    for n in dropped:
        vis[n] = False
    return sorted(dropped)


def analyse(p: PersonPose, w: int, h: int, rules: Dict[str, Any]) -> Dict[str, Any]:
    kcfg = rules["keypoints"]
    min_score = kcfg["min_score"]
    margin_px = kcfg["border_margin_ratio"] * h
    vis = {name: _visible(p, name, w, h, min_score, 0.0) for name in KP}
    inconsistent = _drop_inconsistent_legs(p, vis, kcfg.get("consistency", {}))

    regions: Dict[str, Any] = {"inconsistent_points": inconsistent}
    for region, spec in rules["regions"].items():
        n = sum(1 for pt in spec["points"] if vis[pt])
        regions[region] = n >= spec["min_visible"]

    # Feet touching the bottom edge => cropped (shoe would be cut off).
    near_bottom = []
    for side in ("l", "r"):
        for pt in (f"{side}_big_toe", f"{side}_small_toe", f"{side}_heel"):
            if vis[pt] and p.keypoints[KP[pt]][1] >= h - margin_px:
                near_bottom.append(pt)
        ankle = f"{side}_ankle"
        foot_any = any(vis[f"{side}_{q}"] for q in ("big_toe", "small_toe", "heel"))
        if vis[ankle] and not foot_any and p.keypoints[KP[ankle]][1] >= h * (1 - rules["keypoints"]["ankle_bottom_ratio"]):
            near_bottom.append(ankle)
    regions["feet_cropped"] = len(near_bottom) > 0

    # Foot length in px (heel -> big toe), min over visible feet.
    lengths = []
    for side in ("l", "r"):
        a, b = f"{side}_heel", f"{side}_big_toe"
        if vis[a] and vis[b]:
            lengths.append(float(np.linalg.norm(p.keypoints[KP[a]] - p.keypoints[KP[b]])))
    regions["foot_length_px"] = min(lengths) if lengths else None

    # Back view heuristic: in a frontal photo the person's LEFT shoulder is on the image RIGHT.
    back = False
    if vis["l_shoulder"] and vis["r_shoulder"]:
        lx, rx = p.keypoints[KP["l_shoulder"]][0], p.keypoints[KP["r_shoulder"]][0]
        face_seen = vis["nose"] or vis["l_eye"] or vis["r_eye"]
        back = (lx < rx) and not face_seen
    regions["back_view"] = bool(back)

    # Person vertical extent (visible points) as share of image height.
    ys = [p.keypoints[KP[n]][1] for n in KP if vis[n]]
    regions["person_height_ratio"] = float((max(ys) - min(ys)) / h) if len(ys) >= 2 else 0.0
    regions["visible_points"] = sorted(n for n, v in vis.items() if v)
    return regions


def bbox_of(p: PersonPose, names, min_score: float):
    pts = [p.keypoints[KP[n]] for n in names if p.scores[KP[n]] >= min_score]
    if not pts:
        return None
    arr = np.array(pts)
    return float(arr[:, 0].min()), float(arr[:, 1].min()), float(arr[:, 0].max()), float(arr[:, 1].max())
