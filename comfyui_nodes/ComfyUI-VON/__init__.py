"""ComfyUI custom nodes for VON. Install: symlink this folder into ComfyUI/custom_nodes/ (see docs/08-setup-mac-m2.md).

Nodes:
  VON Eligibility Check : IMAGE + categories -> report JSON (STRING) + passed (BOOLEAN)
  VON Gate              : stops the workflow with the user message when passed == False
  VON Feet Crop         : IMAGE -> square feet crop + crop box JSON
  VON Paste Back        : base IMAGE + edited crop + box JSON -> IMAGE
  VON Garment Composite : original IMAGE + try-on IMAGE -> original outside the garment area (needs fashn-human-parser)
"""
import json
import os
import sys

import numpy as np

_REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

from von_core import compose, eligibility  # noqa: E402
from von_core.pose import make_backend  # noqa: E402
from von_core.types import Item  # noqa: E402

_POSE = {}


def _pose(spec):
    if spec not in _POSE:
        _POSE[spec] = make_backend(spec)
    return _POSE[spec]


def _to_bgr(image):
    """ComfyUI IMAGE tensor [B,H,W,C] float 0..1 RGB -> uint8 BGR (first image)."""
    arr = (image[0].cpu().numpy() * 255.0).clip(0, 255).astype(np.uint8)
    return arr[:, :, ::-1].copy()


def _to_tensor(bgr):
    import torch
    rgb = bgr[:, :, ::-1].astype(np.float32) / 255.0
    return torch.from_numpy(rgb.copy())[None, ...]


class VONEligibilityCheck:
    CATEGORY = "VON"
    RETURN_TYPES = ("STRING", "BOOLEAN")
    RETURN_NAMES = ("report_json", "passed")
    FUNCTION = "check"

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "person": ("IMAGE",),
            "categories": ("STRING", {"default": "top"}),
            "bottom_length": (["long", "short"],),
            "pose_backend": (["rtmlib", "rtmlib:performance", "rtmlib:lightweight"],),
        }}

    def check(self, person, categories, bottom_length, pose_backend):
        # Garment images are checked by von_core.pipeline; inside ComfyUI we only gate the person photo.
        import tempfile
        import cv2
        cats = [c.strip() for c in categories.split(",") if c.strip()]
        with tempfile.TemporaryDirectory() as td:
            dummy = os.path.join(td, "g.png")
            cv2.imwrite(dummy, np.full((512, 512, 3), 255, np.uint8))
            items = [Item(category=c, image_path=dummy, length=bottom_length if c in ("bottom", "one_piece") else None,
                          photo_type="model") for c in cats]
            rules = eligibility.load_rules()
            issues, reg, t, _ = eligibility.check_person(_to_bgr(person), items, _pose(pose_backend), rules)
        st = eligibility.status_of(issues)
        rep = {"ok": st == "pass", "status": st, "issues": [i.__dict__ for i in issues], "timings_ms": t}
        return (json.dumps(rep, ensure_ascii=False), st == "pass")


class VONGate:
    CATEGORY = "VON"
    RETURN_TYPES = ("IMAGE",)
    FUNCTION = "gate"

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"image": ("IMAGE",), "passed": ("BOOLEAN",), "report_json": ("STRING", {"forceInput": True})}}

    def gate(self, image, passed, report_json):
        if not passed:
            rep = json.loads(report_json)
            msgs = [i["message_vi"] for i in rep.get("issues", []) if i["severity"] == "block"]
            raise RuntimeError("VON_GATE_REJECTED: " + " | ".join(msgs))
        return (image,)


class VONFeetCrop:
    CATEGORY = "VON"
    RETURN_TYPES = ("IMAGE", "STRING")
    RETURN_NAMES = ("crop", "box_json")
    FUNCTION = "crop"

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"image": ("IMAGE",), "size": ("INT", {"default": 1024, "min": 256, "max": 2048, "step": 64}),
                             "pad_ratio": ("FLOAT", {"default": 0.35, "min": 0.0, "max": 1.5, "step": 0.05})}}

    def crop(self, image, size, pad_ratio):
        bgr = _to_bgr(image)
        persons = _pose("rtmlib").estimate(bgr)
        if not persons:
            raise RuntimeError("VON_FEET_CROP: no person")
        p = max(persons, key=lambda x: x.mean_body_score)
        h, w = bgr.shape[:2]
        box = compose.feet_box(p, w, h, pad_ratio=pad_ratio)
        return (_to_tensor(compose.crop(bgr, box, size)), json.dumps(list(box)))


class VONPasteBack:
    CATEGORY = "VON"
    RETURN_TYPES = ("IMAGE",)
    FUNCTION = "paste"

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"base": ("IMAGE",), "patch": ("IMAGE",), "box_json": ("STRING", {"forceInput": True}),
                             "feather_ratio": ("FLOAT", {"default": 0.08, "min": 0.0, "max": 0.3, "step": 0.01})}}

    def paste(self, base, patch, box_json, feather_ratio):
        out = compose.paste_back(_to_bgr(base), _to_bgr(patch), tuple(json.loads(box_json)), feather_ratio)
        return (_to_tensor(out),)


_PARSER = {}


def _parser():
    """FASHN human parser (fashn-human-parser package, installed with ComfyUI-FASHN-VTON), kept on the GPU."""
    if "p" not in _PARSER:
        import comfy.model_management
        from fashn_human_parser import FashnHumanParser
        _PARSER["p"] = FashnHumanParser(device=str(comfy.model_management.get_torch_device()))
    return _PARSER["p"]


class VONGarmentComposite:
    """Keep the original pixels outside the garment area (D-014): parse original + try-on output, union of the
    category's garment/skin labels, dilate, feather, blend. The output is resized to the original size."""
    CATEGORY = "VON"
    RETURN_TYPES = ("IMAGE", "MASK")
    RETURN_NAMES = ("image", "mask")
    FUNCTION = "composite"

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "original": ("IMAGE",), "tryon": ("IMAGE",),
            "category": (["top", "bottom", "one_piece"],),
            "dilate_ratio": ("FLOAT", {"default": 0.015, "min": 0.0, "max": 0.1, "step": 0.005}),
            "feather_ratio": ("FLOAT", {"default": 0.01, "min": 0.0, "max": 0.05, "step": 0.005}),
        }}

    def composite(self, original, tryon, category, dilate_ratio, feather_ratio):
        import cv2
        import torch
        orig = _to_bgr(original)
        out = _to_bgr(tryon)
        h, w = orig.shape[:2]
        out = cv2.resize(out, (w, h), interpolation=cv2.INTER_LANCZOS4)
        parser = _parser()
        lab_before = parser.predict(orig[:, :, ::-1].copy())
        lab_after = parser.predict(out[:, :, ::-1].copy())
        mask = compose.garment_region_mask(lab_before, lab_after, category, dilate_ratio, feather_ratio)
        res = compose.composite(orig, out, mask)
        return (_to_tensor(res), torch.from_numpy(mask)[None, ...])


NODE_CLASS_MAPPINGS = {
    "VONEligibilityCheck": VONEligibilityCheck,
    "VONGate": VONGate,
    "VONFeetCrop": VONFeetCrop,
    "VONPasteBack": VONPasteBack,
    "VONGarmentComposite": VONGarmentComposite,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "VONEligibilityCheck": "VON Eligibility Check",
    "VONGate": "VON Gate",
    "VONFeetCrop": "VON Feet Crop",
    "VONPasteBack": "VON Paste Back",
    "VONGarmentComposite": "VON Garment Composite",
}
