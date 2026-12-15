"""Cheap image-quality checks (CPU, a few ms)."""
from __future__ import annotations

from typing import Dict

import cv2
import numpy as np


def measure(image_bgr: np.ndarray) -> Dict[str, float]:
    h, w = image_bgr.shape[:2]
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    # Normalise scale so the blur threshold does not depend on resolution.
    scale = 512.0 / min(h, w)
    if scale < 1.0:
        gray = cv2.resize(gray, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    return {
        "width": float(w),
        "height": float(h),
        "short_side": float(min(h, w)),
        "blur_laplacian_var": float(cv2.Laplacian(gray, cv2.CV_64F).var()),
        "brightness_mean": float(gray.mean()),
    }
