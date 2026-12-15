"""Eligibility gate (F1/F2): decide BEFORE any diffusion run whether the photos can give an accurate try-on."""
from __future__ import annotations

import json
import os
import time
from collections import Counter
from typing import Any, Dict, List, Optional

import cv2
import numpy as np

from . import garment as garment_mod
from . import quality, regions as regions_mod
from .messages import render
from .pose import PoseBackend
from .types import EligibilityReport, Issue, Item, PersonPose

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_RULES = os.path.join(ROOT, "config", "eligibility_rules.json")


def load_rules(path: Optional[str] = None) -> Dict[str, Any]:
    with open(path or DEFAULT_RULES, "r", encoding="utf-8") as f:
        return json.load(f)


def _issue(code: str, severity: str, target: str, details: Optional[dict] = None, **fmt) -> Issue:
    vi, en = render(code, **fmt)
    return Issue(code=code, severity=severity, target=target, message_vi=vi, message_en=en, details=details or {})


def effective_length(item: Item, rules: Dict[str, Any]) -> Optional[str]:
    if item.category not in ("bottom", "one_piece"):
        return None
    return item.length or rules["default_length"][item.category]


def requirements_for(items: List[Item], rules: Dict[str, Any]):
    """Per-item and merged region requirements. Returns (per_item, required_union, recommended_union)."""
    reqs = rules["category_requirements"]
    per_item, required, recommended = [], [], []
    for it in items:
        r = reqs[it.category]
        req = list(r.get("required", []))
        rec = list(r.get("recommended", []))
        if effective_length(it, rules) == "long":
            req += r.get("required_if_long", [])
        per_item.append({"category": it.category, "length": effective_length(it, rules), "required": req, "recommended": rec})
        required += req
        recommended += rec
    return per_item, required, recommended


def check_items(items: List[Item], rules: Dict[str, Any]) -> List[Issue]:
    issues: List[Issue] = []
    counts = Counter(i.category for i in items)
    if any(c > 1 for c in counts.values()):
        issues.append(_issue("DUPLICATE_CATEGORY", "block", "request", {"counts": dict(counts)}))
    if counts.get("one_piece") and (counts.get("top") or counts.get("bottom")):
        issues.append(_issue("CONFLICTING_ITEMS", "block", "request"))
    gcfg = rules["garment_image"]
    for idx, it in enumerate(items):
        tgt = f"garment:{idx}"
        m = garment_mod.measure(it.image_path)
        if not m.get("readable"):
            issues.append(_issue("GARMENT_UNREADABLE", "block", tgt))
            continue
        if m["short_side"] < gcfg["min_short_side_px"]:
            issues.append(_issue("GARMENT_TOO_SMALL", "block", tgt, m, min_px=gcfg["min_short_side_px"]))
        fr = m["foreground_ratio"]
        if it.photo_type != "model" and not (gcfg["foreground_ratio_min"] <= fr <= gcfg["foreground_ratio_max"]):
            sev = "block" if it.photo_type == "flat_lay" else "warn"
            issues.append(_issue("GARMENT_NOT_ISOLATED", sev, tgt, {"foreground_ratio": round(fr, 3)}))
    return issues


def _pick_person(persons: List[PersonPose], rules) -> List[PersonPose]:
    pcfg = rules["person_image"]
    k = pcfg.get("person_score_top_k", 8)
    return [p for p in persons if p.top_body_score(k) >= pcfg["min_person_mean_score"]]


def check_person(image_bgr: Optional[np.ndarray], items: List[Item], pose: PoseBackend,
                 rules: Dict[str, Any]) -> (List[Issue], Dict[str, Any], Dict[str, float], Optional[PersonPose]):
    t: Dict[str, float] = {}
    issues: List[Issue] = []
    if image_bgr is None:
        return [_issue("IMG_UNREADABLE", "block", "person")], {}, t, None
    pcfg = rules["person_image"]
    t0 = time.perf_counter()
    q = quality.measure(image_bgr)
    t["quality"] = (time.perf_counter() - t0) * 1000
    if q["short_side"] < pcfg["min_short_side_px"]:
        issues.append(_issue("IMG_TOO_SMALL", "block", "person", q, min_px=pcfg["min_short_side_px"]))
    if q["blur_laplacian_var"] < pcfg["blur_laplacian_min"]:
        issues.append(_issue("IMG_BLURRY", "block", "person", {"blur_laplacian_var": round(q["blur_laplacian_var"], 1)}))
    if q["brightness_mean"] < pcfg["brightness_min"]:
        issues.append(_issue("IMG_TOO_DARK", "block", "person", {"brightness_mean": round(q["brightness_mean"], 1)}))
    if q["brightness_mean"] > pcfg["brightness_max"]:
        issues.append(_issue("IMG_TOO_BRIGHT", "block", "person", {"brightness_mean": round(q["brightness_mean"], 1)}))

    t0 = time.perf_counter()
    persons = _pick_person(pose.estimate(image_bgr), rules)
    t["pose"] = (time.perf_counter() - t0) * 1000
    if not persons:
        issues.append(_issue("NO_PERSON", "block", "person"))
        return issues, {"quality": q}, t, None
    if len(persons) > 1:
        issues.append(_issue("MULTIPLE_PERSONS", "block", "person", {"count": len(persons)}))
    person = max(persons, key=lambda p: p.top_body_score(rules["person_image"].get("person_score_top_k", 8)))

    h, w = image_bgr.shape[:2]
    reg = regions_mod.analyse(person, w, h, rules)
    reg["quality"] = q

    if reg["person_height_ratio"] < pcfg["min_person_height_ratio"]:
        issues.append(_issue("PERSON_TOO_SMALL", "block", "person", {"person_height_ratio": round(reg["person_height_ratio"], 3)}))
    if reg["back_view"]:
        issues.append(_issue("BACK_VIEW", "block", "person"))

    # Required regions = union over requested items.
    reqs = rules["category_requirements"]
    _, required, recommended = requirements_for(items, rules)
    seen_codes = set()
    for region in dict.fromkeys(required):
        if not reg.get(region):
            code = rules["region_issue_codes"][region]
            if code == "MISSING_FEET" and reg["feet_cropped"]:
                code = "FEET_CROPPED"
            if code not in seen_codes:
                seen_codes.add(code)
                issues.append(_issue(code, "block", "person", {"region": region}))
    for region in dict.fromkeys(recommended):
        if not reg.get(region):
            code = rules["region_issue_codes"][region]
            if code not in seen_codes:
                seen_codes.add(code)
                issues.append(_issue(code, "warn", "person", {"region": region}))

    if any(i.category == "shoes" for i in items):
        s = reqs["shoes"]
        if s.get("block_if_feet_cropped") and reg["feet_cropped"] and "FEET_CROPPED" not in seen_codes:
            issues.append(_issue("FEET_CROPPED", "block", "person"))
        fl = reg["foot_length_px"]
        if fl is not None and fl < s["min_foot_length_px"]:
            issues.append(_issue("FEET_TOO_SMALL", "warn", "person", {"foot_length_px": round(fl, 1)}))
    return issues, reg, t, person


def status_of(issues: List[Issue]) -> str:
    blocking = [i for i in issues if i.severity == "block"]
    if not blocking:
        return "pass"
    person = any(i.target == "person" for i in blocking)
    other = any(i.target != "person" for i in blocking)
    if person and other:
        return "retake_both"
    return "retake_person" if person else "replace_garment"


def run(person_path: str, items: List[Item], pose: PoseBackend, rules: Optional[Dict[str, Any]] = None,
        image_bgr: Optional[np.ndarray] = None):
    """Returns (EligibilityReport, PersonPose|None)."""
    rules = rules or load_rules()
    t0 = time.perf_counter()
    if image_bgr is None:
        image_bgr = cv2.imread(person_path, cv2.IMREAD_COLOR)
    issues = check_items(items, rules)
    p_issues, reg, timings, person = check_person(image_bgr, items, pose, rules)
    issues = p_issues + issues
    timings["total"] = (time.perf_counter() - t0) * 1000
    st = status_of(issues)
    rep = EligibilityReport(ok=(st == "pass"), status=st, issues=issues, regions=reg,
                            timings_ms={k: round(v, 1) for k, v in timings.items()})
    return rep, person
