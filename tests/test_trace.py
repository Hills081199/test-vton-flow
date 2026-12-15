import json
import os

from von_core.pipeline import PipelineConfig, run_gate_traced, run_tryon
from von_core.pose import FixturePoseBackend
from von_core.types import Item

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def _pose(name):
    return FixturePoseBackend(os.path.join(ROOT, "fixtures", "pose", name + ".json"))


def _trace(out_dir):
    return json.load(open(os.path.join(out_dir, "trace.json"), encoding="utf-8"))["steps"]


def test_completed_run_has_every_step_with_existing_images(tmp_path, person_img, garment_img):
    items = [Item("top", garment_img), Item("bottom", garment_img, length="long"), Item("shoes", garment_img)]
    res = run_tryon(person_img, items, _pose("full_body_front"), PipelineConfig(profile="mock", out_dir=str(tmp_path)))
    assert res["status"] == "completed"
    out = os.path.join(str(tmp_path), res["run_id"])
    steps = _trace(out)
    ids = [s["id"] for s in steps]
    assert ids[:6] == ["request", "input", "quality", "pose", "regions", "verdict"]
    assert ids[6] == "plan" and ids[-1] == "result"
    assert [i for i in ids if i.startswith("stage")] == ["stage0", "stage1", "stage2"]
    for s in steps:
        for im in s["images"]:
            assert os.path.exists(os.path.join(out, im["file"])), im
    # pose step lists key points; stage steps show input/garment/output
    assert any(r["name"] == "l_knee" for r in next(s for s in steps if s["id"] == "pose")["rows"])
    assert [i["label"] for i in steps[ids.index("stage0")]["images"]][:2] == ["ảnh vào stage", "ảnh sản phẩm"]
    assert res["trace_file"] == "trace.json"


def test_rejected_run_stops_before_engines(tmp_path, person_img, garment_img):
    items = [Item("bottom", garment_img, length="short")]
    res = run_tryon(person_img, items, _pose("upper_body_only"), PipelineConfig(profile="mock", out_dir=str(tmp_path)))
    assert res["status"] == "rejected"
    steps = _trace(os.path.join(str(tmp_path), res["run_id"]))
    assert steps[-1]["id"] == "stop" and not any(s["id"].startswith("stage") for s in steps)
    regions = next(s for s in steps if s["id"] == "regions")
    assert regions["status"] == "fail"
    assert {r["vùng"] for r in regions["rows"] if not r["thấy"]} == {"knees", "ankles"}


def test_gate_only_trace(tmp_path, person_img, garment_img):
    rep, tf = run_gate_traced(person_img, [Item("top", garment_img)], _pose("upper_body_only"), str(tmp_path / "g"))
    assert rep.ok and os.path.exists(tf)
    assert [s["id"] for s in json.load(open(tf, encoding="utf-8"))["steps"]][-1] == "verdict"
