import os
import sys

import cv2
import numpy as np
import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)


@pytest.fixture
def person_img(tmp_path):
    """Synthetic sharp, mid-brightness 768x1024 'photo' (pose comes from fixtures)."""
    rng = np.random.default_rng(0)
    img = rng.integers(60, 200, size=(1024, 768, 3), dtype=np.uint8)
    p = tmp_path / "person.png"
    cv2.imwrite(str(p), img)
    return str(p)


@pytest.fixture
def garment_img(tmp_path):
    img = np.full((768, 576, 3), 245, np.uint8)
    cv2.rectangle(img, (120, 100), (460, 650), (40, 70, 160), -1)
    p = tmp_path / "garment.png"
    cv2.imwrite(str(p), img)
    return str(p)
