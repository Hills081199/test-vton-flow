import glob
import json
import os

import pytest

from von_core import eligibility
from von_core.pose import FixturePoseBackend
from von_core.types import Item

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CASES = sorted(glob.glob(os.path.join(ROOT, "fixtures", "requests", "*.json")))


@pytest.mark.parametrize("case_path", CASES, ids=[os.path.basename(c)[:-5] for c in CASES])
def test_gate_case(case_path, person_img, garment_img):
    case = json.load(open(case_path, encoding="utf-8"))
    items = [Item(category=i["category"], image_path=garment_img, length=i.get("length")) for i in case["items"]]
    pose = FixturePoseBackend(os.path.join(ROOT, case["pose_fixture"]))
    rep, _ = eligibility.run(person_img, items, pose)
    blocks = sorted({i.code for i in rep.issues if i.severity == "block"})
    assert rep.status == case["expected_status"], (rep.status, blocks)
    assert blocks == sorted(case["expected_block_codes"])
    for i in rep.issues:
        assert i.message_vi and i.message_en
