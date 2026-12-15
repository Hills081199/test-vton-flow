"""Pose backends. Real: rtmlib Wholebody (DWPose/RTMW, ONNX, runs on CPU/Mac). Test: JSON fixtures."""
from __future__ import annotations

import json
from typing import List, Optional, Protocol

import numpy as np

from .keypoints import KP, NUM_KEYPOINTS
from .types import PersonPose


class PoseBackend(Protocol):
    def estimate(self, image_bgr: np.ndarray) -> List[PersonPose]: ...


class RtmlibPoseBackend:
    """Wraps rtmlib.Wholebody. Install: pip install rtmlib onnxruntime.

    VERIFY (D-004): output layout (N,133,2) + (N,133) in COCO-WholeBody order with to_openpose=False.
    """

    def __init__(self, mode: str = "balanced", device: str = "cpu", backend: str = "onnxruntime"):
        import contextlib
        import sys
        from rtmlib import Wholebody  # lazy: optional dependency
        # rtmlib prints "load <model>" on stdout; keep stdout clean so CLIs can emit pure JSON.
        with contextlib.redirect_stdout(sys.stderr):
            self._model = Wholebody(to_openpose=False, mode=mode, backend=backend, device=device)

    def estimate(self, image_bgr: np.ndarray) -> List[PersonPose]:
        keypoints, scores = self._model(image_bgr)
        if keypoints is None or len(keypoints) == 0:
            return []
        out = []
        for k, s in zip(np.asarray(keypoints), np.asarray(scores)):
            s = np.clip(s.astype(np.float32), 0.0, 1.0)  # some RTM heads emit >1 scores
            out.append(PersonPose(keypoints=k[:NUM_KEYPOINTS].astype(np.float32), scores=s[:NUM_KEYPOINTS]))
        return out


class FixturePoseBackend:
    """Reads fixtures/pose/*.json: {"image_size":[w,h], "persons":[{"l_shoulder":[x,y,score], ...}]}.

    Named points only; every unnamed keypoint gets score 0. Fixtures are FICTIONAL, hand-made.
    """

    def __init__(self, path: str):
        with open(path, "r", encoding="utf-8") as f:
            self.data = json.load(f)

    @property
    def image_size(self) -> Optional[tuple]:
        s = self.data.get("image_size")
        return tuple(s) if s else None

    def estimate(self, image_bgr: np.ndarray) -> List[PersonPose]:
        persons = []
        for p in self.data.get("persons", []):
            k = np.zeros((NUM_KEYPOINTS, 2), dtype=np.float32)
            s = np.zeros((NUM_KEYPOINTS,), dtype=np.float32)
            for name, (x, y, score) in p.items():
                if name.startswith("_"):
                    continue
                k[KP[name]] = (x, y)
                s[KP[name]] = score
            persons.append(PersonPose(keypoints=k, scores=s))
        return persons


def make_backend(spec: str) -> PoseBackend:
    """'rtmlib' | 'rtmlib:performance' | 'fixture:<path>'"""
    if spec.startswith("fixture:"):
        return FixturePoseBackend(spec.split(":", 1)[1])
    if spec.startswith("rtmlib"):
        mode = spec.split(":", 1)[1] if ":" in spec else "balanced"
        return RtmlibPoseBackend(mode=mode)
    raise ValueError(f"unknown pose backend: {spec}")
