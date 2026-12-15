"""End-to-end orchestration (F3/F4): gate -> stage plan -> engines -> artifacts on disk."""
from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import cv2

from . import eligibility, engines
from . import trace as trace_mod
from .comfy_client import ComfyClient
from .pose import PoseBackend
from .trace import Trace
from .types import Item

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Bottom before top so the top's hem lies over the waistband; shoes last on the finished outfit (D-006).
STAGE_ORDER = ["one_piece", "bottom", "top", "shoes"]


@dataclass
class PipelineConfig:
    profile: str = "mock"
    comfy_url: str = "http://127.0.0.1:8188"
    rules_path: Optional[str] = None
    engines_path: str = os.path.join(ROOT, "config", "engines.json")
    out_dir: str = os.path.join(ROOT, "runs")
    save_stages: bool = True


def plan(items: List[Item]) -> List[Item]:
    return sorted(items, key=lambda i: STAGE_ORDER.index(i.category))


def run_gate_traced(person_path: str, items: List[Item], pose: PoseBackend, out_dir: str,
                    rules_path: Optional[str] = None):
    """Gate only, with a step trace (no engines, no result.json). Returns (report, trace_file)."""
    rules = eligibility.load_rules(rules_path)
    person_bgr = cv2.imread(person_path, cv2.IMREAD_COLOR)
    report, person_pose = eligibility.run(person_path, items, pose, rules, image_bgr=person_bgr)
    tr = Trace(out_dir)
    trace_mod.gate_steps(tr, person_bgr, items, report, person_pose, rules)
    return report, tr.save()


def run_tryon(person_path: str, items: List[Item], pose: PoseBackend, cfg: PipelineConfig) -> Dict[str, Any]:
    t_all = time.perf_counter()
    run_id = time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
    out_dir = os.path.join(cfg.out_dir, run_id)
    os.makedirs(out_dir, exist_ok=True)
    tr = Trace(out_dir)

    rules = eligibility.load_rules(cfg.rules_path)
    person_bgr = cv2.imread(person_path, cv2.IMREAD_COLOR)
    report, person_pose = eligibility.run(person_path, items, pose, rules, image_bgr=person_bgr)
    trace_mod.gate_steps(tr, person_bgr, items, report, person_pose, rules)
    result: Dict[str, Any] = {
        "run_id": run_id, "profile": cfg.profile, "eligibility": report.to_dict(),
        "stages": [], "output_image": None, "timings_ms": {"gate": report.timings_ms.get("total")},
        "trace_file": "trace.json",
    }
    if not report.ok:
        result["status"] = "rejected"
        tr.add("stop", "Dừng: ảnh bị chặn", status="skip", summary="Yêu cầu bị từ chối ở gate — không gọi ComfyUI/GPU, không chạy engine nào.")
        return _finish(result, out_dir, t_all, tr)

    with open(cfg.engines_path, "r", encoding="utf-8") as f:
        engines_cfg = json.load(f)
    profile = engines_cfg["profiles"][cfg.profile]
    ordered = plan(items)
    tr.add("plan", "7. Kế hoạch chạy", summary=f"profile {cfg.profile}; thứ tự: " + " → ".join(i.category for i in ordered) + " (D-006)",
           rows=[{"stage": n, "món": i.category, "engine": profile["shoes" if i.category == "shoes" else "clothes"],
                  "loại engine": engines_cfg["engines"][profile["shoes" if i.category == "shoes" else "clothes"]]["type"]}
                 for n, i in enumerate(ordered)])
    comfy = None
    if any(engines_cfg["engines"][n]["type"] != "mock" for n in profile.values()):
        comfy = ComfyClient(cfg.comfy_url)
        ok = comfy.health()
        tr.add("comfy", "8. Kết nối ComfyUI", status="ok" if ok else "fail", summary=cfg.comfy_url + (" — sẵn sàng" if ok else " — KHÔNG kết nối được"))
        if not ok:
            result["status"] = "failed"
            result["error"] = f"ComfyUI not reachable at {cfg.comfy_url}"
            return _finish(result, out_dir, t_all, tr)

    current = person_bgr
    try:
        for idx, item in enumerate(ordered):
            role = "shoes" if item.category == "shoes" else "clothes"
            eng = engines.build(profile[role], engines_cfg, comfy)
            before = current
            t0 = time.perf_counter()
            try:
                current = eng.run(current, item, person_pose)
            except Exception as e:
                _stage_trace(tr, idx, item, eng, before, None, (time.perf_counter() - t0) * 1000, error=f"{type(e).__name__}: {e}")
                raise
            ms = (time.perf_counter() - t0) * 1000
            stage = {"index": idx, "category": item.category, "engine": eng.name, "ms": round(ms, 1)}
            if cfg.save_stages:
                p = os.path.join(out_dir, f"stage{idx}_{item.category}.png")
                cv2.imwrite(p, current)
                stage["output"] = p
            result["stages"].append(stage)
            _stage_trace(tr, idx, item, eng, before, current, ms)
    except Exception as e:  # report, never hide
        result["status"] = "failed"
        result["error"] = f"{type(e).__name__}: {e}"
        return _finish(result, out_dir, t_all, tr)

    final = os.path.join(out_dir, "result.png")
    cv2.imwrite(final, current)
    result["output_image"] = final
    result["status"] = "completed"
    tr.add("result", "Kết quả cuối", summary=f"{len(ordered)} stage, tổng {(time.perf_counter() - t_all) * 1000:.0f} ms",
           images=[{"label": "result.png", "file": tr.image("99_result", current, 1600)}])
    return _finish(result, out_dir, t_all, tr)


def _stage_trace(tr: Trace, idx: int, item: Item, eng, before, after, ms: float, error: Optional[str] = None) -> None:
    images = [{"label": "ảnh vào stage", "file": tr.image(f"s{idx}_in", before)}]
    g = cv2.imread(item.image_path, cv2.IMREAD_COLOR)
    if g is not None:
        images.append({"label": "ảnh sản phẩm", "file": tr.image(f"s{idx}_garment", g, 640)})
    for name, img in eng.debug.get("images", {}).items():
        images.append({"label": name, "file": tr.image(f"s{idx}_{name}", img)})
    if after is not None:
        images.append({"label": "ảnh ra stage", "file": tr.image(f"s{idx}_out", after)})
    info = dict(eng.debug.get("info", {}))
    if error:
        info["error"] = error
    tr.add(f"stage{idx}", f"Stage {idx}: {item.category} · engine {eng.name}", status="fail" if error else "ok", ms=ms,
           summary=error or f"{ms:.0f} ms", data=info, images=images)


def _finish(result: Dict[str, Any], out_dir: str, t_all: float, tr: Optional[Trace] = None) -> Dict[str, Any]:
    result["timings_ms"]["total"] = round((time.perf_counter() - t_all) * 1000, 1)
    if tr is not None:
        tr.save()
    with open(os.path.join(out_dir, "result.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    return result
