"""Garment image sanity checks: size + can we separate the product from a plain background."""
from __future__ import annotations

from typing import Dict

import cv2
import numpy as np


def load_rgba(path: str):
    img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    return img


def foreground_ratio(img: np.ndarray, diff_threshold: int = 30, border_px: int = 6) -> float:
    if img.ndim == 3 and img.shape[2] == 4:
        alpha = img[:, :, 3]
        if alpha.min() < 250:                      # real transparency present
            return float((alpha > 127).mean())
        img = img[:, :, :3]
    if img.ndim == 2:
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    b = border_px
    border = np.concatenate([img[:b].reshape(-1, 3), img[-b:].reshape(-1, 3),
                             img[:, :b].reshape(-1, 3), img[:, -b:].reshape(-1, 3)])
    bg = np.median(border, axis=0)
    diff = np.abs(img.astype(np.int16) - bg.astype(np.int16)).max(axis=2)
    return float((diff > diff_threshold).mean())


def measure(path: str) -> Dict[str, float]:
    img = load_rgba(path)
    if img is None:
        return {"readable": 0.0}
    h, w = img.shape[:2]
    return {"readable": 1.0, "short_side": float(min(h, w)), "foreground_ratio": foreground_ratio(img)}
