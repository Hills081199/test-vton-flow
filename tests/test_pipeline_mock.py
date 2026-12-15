import json
import os

import jsonschema
from referencing import Registry, Resource

from von_core.pipeline import PipelineConfig, run_tryon
from von_core.pose import FixturePoseBackend
from von_core.types import Item

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def _validator():
    reg = Registry()
    for n in ("eligibility_report", "tryon_result"):
        s = json.load(open(os.path.join(ROOT, "schemas", f"{n}.schema.json")))
        reg = reg.with_resource(s["$id"], Resource.from_contents(s))
    res = json.load(open(os.path.join(ROOT, "schemas", "tryon_result.schema.json")))
    return jsonschema.Draft202012Validator(res, registry=reg)


def test_mock_end_to_end(tmp_path, person_img, garment_img):
    items = [Item("shoes", garment_img), Item("top", garment_img), Item("bottom", garment_img, length="long")]
    cfg = PipelineConfig(profile="mock", out_dir=str(tmp_path))
    res = run_tryon(person_img, items, FixturePoseBackend(os.path.join(ROOT, "fixtures/pose/full_body_front.json")), cfg)
    assert res["status"] == "completed", res.get("error")
    assert [s["category"] for s in res["stages"]] == ["bottom", "top", "shoes"]
    assert os.path.exists(res["output_image"])
    _validator().validate(json.loads(json.dumps(res)))


def test_mock_rejected(tmp_path, person_img, garment_img):
    cfg = PipelineConfig(profile="mock", out_dir=str(tmp_path))
    res = run_tryon(person_img, [Item("shoes", garment_img)],
                    FixturePoseBackend(os.path.join(ROOT, "fixtures/pose/head_to_knees.json")), cfg)
    assert res["status"] == "rejected" and res["output_image"] is None
    _validator().validate(json.loads(json.dumps(res)))
