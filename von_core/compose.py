"""Crop a region (feet) to give the shoe engine more pixels, then paste the result back with a feathered edge."""
from __future__ import annotations

from typing import Tuple

import cv2
import numpy as np

from .keypoints import FOOT_POINTS
from .regions import bbox_of
from .types import PersonPose

Box = Tuple[int, int, int, int]


def feet_box(p: PersonPose, w: int, h: int, pad_ratio: float = 0.35, min_score: float = 0.35) -> Box:
    b = bbox_of(p, ["l_ankle", "r_ankle"] + FOOT_POINTS, min_score)
    if b is None:
        raise ValueError("no feet keypoints: eligibility gate should have blocked this request")
    x0, y0, x1, y1 = b
    side = max(x1 - x0, y1 - y0)
    side = side * (1 + 2 * pad_ratio)
    side = max(side, 0.18 * h)                       # never crop absurdly small
    side = min(side, float(min(w, h)))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 - 0.15 * side   # bias upward: lower shin gives context
    nx0 = int(round(min(max(cx - side / 2, 0), w - side)))
    ny0 = int(round(min(max(cy - side / 2, 0), h - side)))
    s = int(round(side))
    return nx0, ny0, nx0 + s, ny0 + s


def crop(image_bgr: np.ndarray, box: Box, out_size: int) -> np.ndarray:
    x0, y0, x1, y1 = box
    return cv2.resize(image_bgr[y0:y1, x0:x1], (out_size, out_size), interpolation=cv2.INTER_LANCZOS4)


def paste_back(base_bgr: np.ndarray, patch_bgr: np.ndarray, box: Box, feather_ratio: float = 0.08) -> np.ndarray:
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    patch = cv2.resize(patch_bgr, (bw, bh), interpolation=cv2.INTER_AREA)
    f = max(1, int(min(bw, bh) * feather_ratio))
    mask = np.zeros((bh, bw), np.float32)
    mask[f:bh - f, f:bw - f] = 1.0
    # Edges that touch the image border need no feathering.
    if y1 >= base_bgr.shape[0]:
        mask[bh - f:, f:bw - f] = 1.0
    mask = cv2.GaussianBlur(mask, (0, 0), sigmaX=f / 2)[..., None]
    out = base_bgr.copy()
    roi = out[y0:y1, x0:x1].astype(np.float32)
    out[y0:y1, x0:x1] = (patch.astype(np.float32) * mask + roi * (1 - mask)).astype(np.uint8)
    return out
