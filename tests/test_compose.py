import os

import numpy as np

from von_core import compose
from von_core.pose import FixturePoseBackend

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def test_feet_box_inside_and_square():
    p = FixturePoseBackend(os.path.join(ROOT, "fixtures/pose/full_body_front.json")).estimate(None)[0]
    x0, y0, x1, y1 = compose.feet_box(p, 768, 1024)
    assert 0 <= x0 < x1 <= 768 and 0 <= y0 < y1 <= 1024
    assert (x1 - x0) == (y1 - y0)
    assert y0 < 890 < y1 and y0 < 960 < y1          # ankles and toes inside


def _pose(name="full_body_front"):
    return FixturePoseBackend(os.path.join(ROOT, f"fixtures/pose/{name}.json")).estimate(None)[0]


def test_person_box_is_2x3_inside_and_contains_body():
    p = _pose()
    for w, h in ((768, 1024), (1024, 1024), (2000, 1000)):
        x0, y0, x1, y1 = compose.person_box(p, w, h)
        assert 0 <= x0 < x1 <= w and 0 <= y0 < y1 <= h
        bw, bh = x1 - x0, y1 - y0
        if bw < w and bh < h:                          # not limited by the image: exact 2:3
            assert abs(bw / bh - 2 / 3) < 0.01
    x0, y0, x1, y1 = compose.person_box(p, 768, 1024)
    s, kp = p.scores, p.keypoints
    vis = kp[s >= 0.3]
    assert (vis[:, 0] >= x0).all() and (vis[:, 0] <= x1).all()
    assert (vis[:, 1] >= y0).all() and (vis[:, 1] <= y1).all()


def test_garment_region_mask_union_dilated_and_keeps_face():
    L = compose.PARSER_LABELS
    before = np.zeros((200, 100), np.uint8)
    after = np.zeros((200, 100), np.uint8)
    before[20:40, 40:60] = L["face"]
    before[60:120, 30:70] = L["top"]                   # old jacket
    after[60:150, 20:80] = L["top"]                    # new, longer and wider hoodie
    after[150:200, 30:70] = L["pants"]                 # not part of a top swap
    m = compose.garment_region_mask(before, after, "top", dilate_ratio=0.01, feather_ratio=0.0)
    assert m[100, 50] > 0.99 and m[140, 25] > 0.99    # old and new garment areas
    assert m[30, 50] < 0.01                            # face kept
    assert m[180, 50] < 0.01                           # pants kept for a top
    assert m[5, 5] < 0.01                              # background kept
    mb = compose.garment_region_mask(before, after, "bottom", dilate_ratio=0.01, feather_ratio=0.0)
    assert mb[180, 50] > 0.99 and mb[100, 50] < 0.01


def test_composite_keeps_original_outside_mask_and_resizes():
    rng = np.random.default_rng(1)
    orig = rng.integers(0, 255, (300, 200, 3), dtype=np.uint8)
    out = np.zeros((150, 100, 3), np.uint8)            # engine output at another resolution
    mask = np.zeros((300, 200), np.float32)
    mask[100:200, 50:150] = 1.0
    res = compose.composite(orig, out, mask)
    assert res.shape == orig.shape
    keep = mask == 0
    assert (res[keep] == orig[keep]).all()
    assert (res[150, 100] == 0).all()


def test_paste_back_keeps_outside_pixels():
    base = np.random.default_rng(0).integers(0, 255, (1024, 768, 3), dtype=np.uint8)
    box = (200, 700, 500, 1000)
    out = compose.paste_back(base, np.zeros((1024, 1024, 3), np.uint8), box)
    assert out.shape == base.shape
    assert (out[:690] == base[:690]).all()
    assert out[850, 350].sum() < base[850, 350].sum() or base[850, 350].sum() == 0
