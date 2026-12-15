"""Crop a region (feet, or the person for clothes) to give the engine more pixels, then put the result back.

Clothes (D-014): FASHN always generates at 576x864 (2:3). `person_box` crops a 2:3 box around the person so the
garment gets more model pixels; `garment_region_mask` + `composite` keep original pixels outside the garment area.
"""
from __future__ import annotations

from typing import Dict, Iterable, Tuple

import cv2
import numpy as np

from .keypoints import BODY_POINTS, FOOT_POINTS
from .regions import bbox_of
from .types import PersonPose

Box = Tuple[int, int, int, int]

# FASHN human parser label ids (fashn_human_parser.IDS_TO_LABELS, checked 2026-12-15 on the installed package).
PARSER_LABELS: Dict[str, int] = {
    "background": 0, "face": 1, "hair": 2, "top": 3, "dress": 4, "skirt": 5, "pants": 6, "belt": 7, "bag": 8,
    "hat": 9, "scarf": 10, "glasses": 11, "arms": 12, "hands": 13, "legs": 14, "feet": 15, "torso": 16, "jewelry": 17,
}
# Labels that may change when a garment of this category is replaced: the garment labels of
# fashn_human_parser.BODY_COVERAGE_TO_LABELS + the skin a new garment can cover or uncover.
CHANGE_LABELS: Dict[str, Tuple[str, ...]] = {
    "top": ("top", "dress", "scarf", "arms", "torso"),
    "bottom": ("skirt", "pants", "belt", "legs", "torso"),
    "one_piece": ("top", "dress", "scarf", "skirt", "pants", "belt", "arms", "legs", "torso"),
}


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


def person_box(p: PersonPose, w: int, h: int, aspect: float = 2 / 3, pad_ratio: float = 0.12,
               min_score: float = 0.3) -> Box:
    """Box around the person with width/height == aspect when the image allows it, clipped to the image.

    pad_ratio is relative to the person's keypoint height; the top gets 2x pad (hair/hood above the eyes).
    """
    b = bbox_of(p, BODY_POINTS + FOOT_POINTS, min_score)
    if b is None:
        return 0, 0, w, h
    x0, y0, x1, y1 = b
    ph = max(y1 - y0, 1.0)
    x0, x1 = x0 - pad_ratio * ph, x1 + pad_ratio * ph
    y0, y1 = y0 - 2 * pad_ratio * ph, y1 + pad_ratio * ph
    bw, bh = x1 - x0, y1 - y0
    if bw / bh < aspect:
        bw = bh * aspect
    else:
        bh = bw / aspect
    bw, bh = min(bw, w), min(bh, h)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    nx0 = int(round(min(max(cx - bw / 2, 0), w - bw)))
    ny0 = int(round(min(max(cy - bh / 2, 0), h - bh)))
    return nx0, ny0, nx0 + int(round(bw)), ny0 + int(round(bh))


def label_mask(labels: np.ndarray, names: Iterable[str]) -> np.ndarray:
    return np.isin(labels, [PARSER_LABELS[n] for n in names])


def garment_region_mask(labels_before: np.ndarray, labels_after: np.ndarray, category: str,
                        dilate_ratio: float = 0.015, feather_ratio: float = 0.01) -> np.ndarray:
    """Float mask in [0,1]: where the try-on output may replace the original (old OR new garment area).

    Dilated so garment edges come from the output, the original face is always kept, edges feathered.
    """
    h, w = labels_before.shape[:2]
    if labels_after.shape[:2] != (h, w):
        labels_after = cv2.resize(labels_after.astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST)
    names = CHANGE_LABELS[category]
    m = (label_mask(labels_before, names) | label_mask(labels_after, names)).astype(np.uint8)
    k = max(1, int(round(dilate_ratio * h)))
    m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1)))
    m[label_mask(labels_before, ("face",))] = 0
    f = max(0.5, feather_ratio * h)
    return np.clip(cv2.GaussianBlur(m.astype(np.float32), (0, 0), sigmaX=f), 0.0, 1.0)


def composite(original_bgr: np.ndarray, output_bgr: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """original outside the mask, output inside; output is resized to the original size first."""
    h, w = original_bgr.shape[:2]
    if output_bgr.shape[:2] != (h, w):
        output_bgr = cv2.resize(output_bgr, (w, h), interpolation=cv2.INTER_LANCZOS4)
    m = mask[..., None].astype(np.float32)
    return (output_bgr.astype(np.float32) * m + original_bgr.astype(np.float32) * (1 - m)).round().clip(0, 255).astype(np.uint8)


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
