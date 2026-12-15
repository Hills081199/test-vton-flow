import cv2
import numpy as np

from von_core import eligibility
from von_core.pose import FixturePoseBackend
from von_core.types import Item

import os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FULL = os.path.join(ROOT, "fixtures", "pose", "full_body_front.json")


def _codes(img, garment_img):
    rep, _ = eligibility.run("x", [Item("top", garment_img)], FixturePoseBackend(FULL), image_bgr=img)
    return {i.code for i in rep.issues}


def test_blurry_dark_small(garment_img):
    flat = np.full((1024, 768, 3), 128, np.uint8)
    assert "IMG_BLURRY" in _codes(flat, garment_img)
    dark = np.random.default_rng(1).integers(0, 30, (1024, 768, 3), dtype=np.uint8)
    assert "IMG_TOO_DARK" in _codes(dark, garment_img)
    small = np.random.default_rng(2).integers(60, 200, (400, 300, 3), dtype=np.uint8)
    assert "IMG_TOO_SMALL" in _codes(small, garment_img)


def test_garment_not_isolated(tmp_path, person_img):
    noisy = np.random.default_rng(3).integers(0, 255, (600, 600, 3), dtype=np.uint8)
    p = str(tmp_path / "g.png")
    cv2.imwrite(p, noisy)
    rep, _ = eligibility.run(person_img, [Item("top", p, photo_type="flat_lay")], FixturePoseBackend(FULL))
    assert rep.status == "replace_garment"
    rep2, _ = eligibility.run(person_img, [Item("top", p, photo_type="model")], FixturePoseBackend(FULL))
    assert rep2.ok
