"""COCO-WholeBody (133 kpts) indices used by the gate.

Order 0-16 = COCO body, 17-22 = feet (per COCO-WholeBody spec).
VERIFY against the pose backend actually used (see docs/DECISIONS.md D-004).
"""
from __future__ import annotations

NUM_KEYPOINTS = 133

KP = {
    "nose": 0, "l_eye": 1, "r_eye": 2, "l_ear": 3, "r_ear": 4,
    "l_shoulder": 5, "r_shoulder": 6, "l_elbow": 7, "r_elbow": 8,
    "l_wrist": 9, "r_wrist": 10, "l_hip": 11, "r_hip": 12,
    "l_knee": 13, "r_knee": 14, "l_ankle": 15, "r_ankle": 16,
    "l_big_toe": 17, "l_small_toe": 18, "l_heel": 19,
    "r_big_toe": 20, "r_small_toe": 21, "r_heel": 22,
}

FOOT_POINTS = ["l_big_toe", "l_small_toe", "l_heel", "r_big_toe", "r_small_toe", "r_heel"]
BODY_POINTS = [k for k in KP if k not in FOOT_POINTS]
