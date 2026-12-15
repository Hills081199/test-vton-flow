import glob
import json
import os

import jsonschema

from von_core.comfy_client import fill_template, load_template

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def test_all_json_parses():
    for p in glob.glob(os.path.join(ROOT, "**", "*.json"), recursive=True):
        if "/runs/" in p or "/node_modules/" in p:
            continue
        json.load(open(p, encoding="utf-8"))


def test_gate_cases_match_schema():
    s = json.load(open(os.path.join(ROOT, "schemas", "gate_test_case.schema.json")))
    for p in glob.glob(os.path.join(ROOT, "fixtures", "requests", "*.json")):
        jsonschema.validate(json.load(open(p, encoding="utf-8")), s)


def test_templates_fill_completely():
    values = {k: "x" for k in ("PERSON_IMAGE", "GARMENT_IMAGE", "CATEGORY", "VON_CATEGORY", "GARMENT_PHOTO_TYPE", "PROMPT")}
    values.update(STEPS=4, CFG=1.0, SEED=1, SKIP_CFG_LAST=1)
    for p in glob.glob(os.path.join(ROOT, "workflows", "api", "*.api.json")):
        wf = fill_template(load_template(p), values)
        assert "_von" not in wf
        assert "{{" not in json.dumps(wf), p
        for node in wf.values():
            assert "class_type" in node and "inputs" in node


def test_engines_reference_existing_templates():
    cfg = json.load(open(os.path.join(ROOT, "config", "engines.json")))
    for prof in cfg["profiles"].values():
        for eng in prof.values():
            assert eng in cfg["engines"]
    for e in cfg["engines"].values():
        if "template" in e:
            assert os.path.exists(os.path.join(ROOT, e["template"])), e["template"]


def test_request_schema_example():
    s = json.load(open(os.path.join(ROOT, "schemas", "tryon_request.schema.json")))
    jsonschema.validate({"person_image": "p.jpg", "items": [{"category": "shoes", "image": "s.jpg"}]}, s)
