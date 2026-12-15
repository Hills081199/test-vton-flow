"""Try-on engines. One stage = one item applied to the current person image.

- mock          : no AI, pastes a labelled thumbnail (tests the whole pipeline on any machine)
- comfy         : clothes via a ComfyUI API-format workflow (default: FASHN VTON v1.5)
- comfy_shoes   : feet crop -> ComfyUI edit workflow -> feathered paste-back
"""
from __future__ import annotations

import os
import random
import tempfile
import time
from typing import Any, Dict, Optional

import cv2
import numpy as np

from . import compose, viz
from .comfy_client import ComfyClient, fill_template, load_template
from .regions import bbox_of
from .types import Item, PersonPose

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

REGION_POINTS = {
    "top": ["l_shoulder", "r_shoulder", "l_hip", "r_hip"],
    "bottom": ["l_hip", "r_hip", "l_knee", "r_knee", "l_ankle", "r_ankle"],
    "one_piece": ["l_shoulder", "r_shoulder", "l_hip", "r_hip", "l_knee", "r_knee"],
}


class Engine:
    name = "base"

    def __init__(self, name: str, cfg: Dict[str, Any], comfy: Optional[ComfyClient] = None):
        self.name, self.cfg, self.comfy = name, cfg, comfy
        # Filled during run() for the debug trace: images (name -> BGR array) and info (JSON-able).
        self.debug: Dict[str, Any] = {"images": {}, "info": {}}

    def run(self, person_bgr: np.ndarray, item: Item, pose: Optional[PersonPose]) -> np.ndarray:
        raise NotImplementedError


class MockEngine(Engine):
    def run(self, person_bgr, item, pose):
        h, w = person_bgr.shape[:2]
        if item.category == "shoes" and pose is not None:
            box = compose.feet_box(pose, w, h)
        elif pose is not None and bbox_of(pose, REGION_POINTS[item.category], 0.35):
            x0, y0, x1, y1 = bbox_of(pose, REGION_POINTS[item.category], 0.35)
            box = (int(x0), int(y0), int(max(x1, x0 + 10)), int(max(y1, y0 + 10)))
        else:
            box = (w // 4, h // 4, 3 * w // 4, 3 * h // 4)
        g = cv2.imread(item.image_path, cv2.IMREAD_COLOR)
        out = person_bgr.copy()
        x0, y0, x1, y1 = box
        if g is not None and x1 > x0 and y1 > y0:
            patch = cv2.resize(g, (x1 - x0, y1 - y0))
            out[y0:y1, x0:x1] = cv2.addWeighted(out[y0:y1, x0:x1], 0.4, patch, 0.6, 0)
        cv2.rectangle(out, (x0, y0), (x1, y1), (0, 0, 255), 2)
        cv2.putText(out, f"MOCK {item.category}", (x0 + 4, max(20, y0 + 20)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        self.debug["info"] = {"box_xyxy": [int(v) for v in (x0, y0, x1, y1)], "note": "mock: garment pasted at 60% into the region box, no AI"}
        return out


class ComfyEngine(Engine):
    def _values(self, person_name: str, garment_name: str, item: Item) -> Dict[str, Any]:
        p = dict(self.cfg.get("params", {}))
        seed = p.get("seed", -1)
        return {
            "PERSON_IMAGE": person_name,
            "GARMENT_IMAGE": garment_name,
            "CATEGORY": self.cfg.get("category_map", {}).get(item.category, item.category),
            "VON_CATEGORY": item.category,
            "GARMENT_PHOTO_TYPE": self.cfg.get("photo_type_map", {}).get(item.photo_type, item.photo_type),
            "STEPS": p.get("steps", 30),
            "CFG": p.get("cfg", 2.5),
            "SEED": seed if seed >= 0 else random.randint(0, 2**31 - 1),
            "SKIP_CFG_LAST": p.get("skip_cfg_last_n_steps", 1),
            "PROMPT": self.cfg.get("prompt", ""),
        }

    def _run_comfy(self, person_bgr: np.ndarray, item: Item) -> np.ndarray:
        assert self.comfy is not None, "ComfyUI client required"
        with tempfile.TemporaryDirectory() as td:
            pp = os.path.join(td, "von_person.png")
            cv2.imwrite(pp, person_bgr)
            person_name = self.comfy.upload_image(pp)
        garment_name = self.comfy.upload_image(item.image_path)
        if "timeout_s" in self.cfg:      # slow hardware (e.g. FASHN on a Mac) needs more than the client default
            self.comfy.timeout_s = float(self.cfg["timeout_s"])
        values = self._values(person_name, garment_name, item)
        wf = fill_template(load_template(os.path.join(ROOT, self.cfg["template"])), values)
        t0 = time.perf_counter()
        prompt_id = self.comfy.queue(wf)
        hist = self.comfy.wait(prompt_id)
        imgs = self.comfy.output_images(hist)
        self.debug["info"].update({"template": self.cfg["template"], "values": {k: v for k, v in values.items() if k != "PROMPT" or v},
                                   "prompt_id": prompt_id, "comfy_ms": round((time.perf_counter() - t0) * 1000, 1),
                                   "workflow_sent": wf})
        if not imgs:
            raise RuntimeError(f"engine {self.name}: workflow produced no image")
        arr = cv2.imdecode(np.frombuffer(imgs[-1], np.uint8), cv2.IMREAD_COLOR)
        return arr

    def run(self, person_bgr, item, pose):
        h, w = person_bgr.shape[:2]
        p = self.cfg.get("params", {})
        if not p.get("crop_person") or pose is None:
            out = self._run_comfy(person_bgr, item)
            if out.shape[:2] != (h, w):
                out = cv2.resize(out, (w, h), interpolation=cv2.INTER_LANCZOS4)
            return out
        # D-014: 2:3 crop around the person -> more model pixels for the garment; paste back into the full image.
        box = compose.person_box(pose, w, h, aspect=p.get("crop_aspect", 2 / 3), pad_ratio=p.get("crop_pad_ratio", 0.12))
        x0, y0, x1, y1 = box
        crop = person_bgr[y0:y1, x0:x1].copy()
        self.debug["images"]["person_box"] = viz.draw_box(person_bgr, box, "person crop 2:3")
        self.debug["info"]["person_box_xyxy"] = [int(v) for v in box]
        edited = self._run_comfy(crop, item)
        if edited.shape[:2] != crop.shape[:2]:
            edited = cv2.resize(edited, (x1 - x0, y1 - y0), interpolation=cv2.INTER_LANCZOS4)
        self.debug["images"]["crop_out"] = edited
        out = person_bgr.copy()
        out[y0:y1, x0:x1] = edited   # the composite node already kept original pixels outside the garment
        return out


class ComfyShoesEngine(ComfyEngine):
    def run(self, person_bgr, item, pose):
        if pose is None:
            raise ValueError("shoes engine needs pose keypoints")
        p = self.cfg.get("params", {})
        h, w = person_bgr.shape[:2]
        box = compose.feet_box(pose, w, h, pad_ratio=p.get("crop_pad_ratio", 0.35))
        crop = compose.crop(person_bgr, box, p.get("crop_size", 1024))
        self.debug["images"]["feet_box"] = viz.draw_box(person_bgr, box, "feet crop")
        self.debug["images"]["crop_in"] = crop
        edited = self._run_comfy(crop, item)
        self.debug["images"]["crop_out"] = edited
        self.debug["info"]["feet_box_xyxy"] = [int(v) for v in box]
        return compose.paste_back(person_bgr, edited, box, p.get("feather_ratio", 0.08))


TYPES = {"mock": MockEngine, "comfy": ComfyEngine, "comfy_shoes": ComfyShoesEngine}


def build(name: str, engines_cfg: Dict[str, Any], comfy: Optional[ComfyClient]) -> Engine:
    cfg = engines_cfg["engines"][name]
    return TYPES[cfg["type"]](name, cfg, comfy)
