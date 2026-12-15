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


def test_paste_back_keeps_outside_pixels():
    base = np.random.default_rng(0).integers(0, 255, (1024, 768, 3), dtype=np.uint8)
    box = (200, 700, 500, 1000)
    out = compose.paste_back(base, np.zeros((1024, 1024, 3), np.uint8), box)
    assert out.shape == base.shape
    assert (out[:690] == base[:690]).all()
    assert out[850, 350].sum() < base[850, 350].sum() or base[850, 350].sum() == 0
