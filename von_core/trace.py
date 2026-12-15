"""Step-by-step trace of one run (for debugging/visualisation). Written next to result.json as trace.json.

Kept separate from result.json on purpose: result.json is the SaaS contract, the trace is for developers.
Each step: {id, title, status ok|warn|fail|skip, ms, summary, rows?, data?, images:[{label, file}]}.
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional

import cv2
import numpy as np

from . import eligibility, viz
from .types import Item, PersonPose


class Trace:
    def __init__(self, out_dir: str):
        self.out_dir = out_dir
        self.steps: List[Dict[str, Any]] = []
        os.makedirs(out_dir, exist_ok=True)

    def image(self, name: str, img: np.ndarray, max_side: int = 1024) -> str:
        fn = f"{name}.jpg"
        cv2.imwrite(os.path.join(self.out_dir, fn), viz.thumb(img, max_side), [cv2.IMWRITE_JPEG_QUALITY, 92])
        return fn

    def add(self, sid: str, title: str, status: str = "ok", ms: Optional[float] = None, summary: str = "",
            rows: Optional[List[Dict[str, Any]]] = None, data: Optional[Dict[str, Any]] = None,
            images: Optional[List[Dict[str, str]]] = None) -> Dict[str, Any]:
        step = {"id": sid, "title": title, "status": status, "ms": None if ms is None else round(ms, 1),
                "summary": summary, "rows": rows or [], "data": data or {}, "images": images or []}
        self.steps.append(step)
        return step

    def save(self) -> str:
        p = os.path.join(self.out_dir, "trace.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump({"steps": self.steps}, f, ensure_ascii=False, indent=1, default=str)
        return p


def gate_steps(tr: Trace, person_bgr: Optional[np.ndarray], items: List[Item], report, person: Optional[PersonPose],
               rules: Dict[str, Any]) -> None:
    """Steps 1-5: request, image quality, pose, region requirements, verdict."""
    t = report.timings_ms
    reg = report.regions or {}
    q = reg.get("quality") or {}
    pc, kc = rules["person_image"], rules["keypoints"]

    tr.add("request", "1. Yêu cầu", summary=f"{len(items)} món: " + ", ".join(i.category for i in items),
           rows=[{"món": i.category, "độ dài": eligibility.effective_length(i, rules) or "-", "loại ảnh": i.photo_type,
                  "file": os.path.basename(i.image_path)} for i in items])
    if person_bgr is None:
        tr.add("verdict", "Kết luận gate", status="fail", summary="Không đọc được ảnh người")
        return

    tr.add("input", "2. Ảnh người đầu vào", ms=t.get("quality"),
           summary=f"{int(q.get('width', 0))}×{int(q.get('height', 0))} px",
           images=[{"label": "ảnh gốc", "file": tr.image("01_input", person_bgr)}])

    def row(name, value, rule, ok):
        return {"kiểm tra": name, "giá trị": value, "quy tắc": rule, "đạt": ok}
    rows = []
    if q:
        rows += [
            row("cạnh ngắn (px)", round(q["short_side"]), f"≥ {pc['min_short_side_px']}", q["short_side"] >= pc["min_short_side_px"]),
            row("độ nét (Laplacian)", round(q["blur_laplacian_var"], 1), f"≥ {pc['blur_laplacian_min']}", q["blur_laplacian_var"] >= pc["blur_laplacian_min"]),
            row("độ sáng TB", round(q["brightness_mean"], 1), f"{pc['brightness_min']} – {pc['brightness_max']}", pc["brightness_min"] <= q["brightness_mean"] <= pc["brightness_max"]),
        ]
    if "person_height_ratio" in reg:
        rows.append(row("người cao / khung hình", round(reg["person_height_ratio"], 3), f"≥ {pc['min_person_height_ratio']}", reg["person_height_ratio"] >= pc["min_person_height_ratio"]))
    if person is not None:
        k = pc.get("person_score_top_k", 8)
        rows.append(row(f"điểm người (TB top-{k})", round(person.top_body_score(k), 2), f"≥ {pc['min_person_mean_score']}", person.top_body_score(k) >= pc["min_person_mean_score"]))
        rows.append(row("quay lưng", reg.get("back_view"), "không", not reg.get("back_view")))
    tr.add("quality", "3. Chất lượng ảnh & có người", status="ok" if all(r["đạt"] for r in rows) else "fail", ms=t.get("quality"),
           rows=rows)

    if person is None:
        tr.add("pose", "4. Pose (keypoints)", status="fail", ms=t.get("pose"), summary="Không tìm thấy người")
    else:
        ms_ = kc["min_score"]
        overlay = viz.draw_pose(person_bgr, person, reg, ms_)
        table = viz.point_table(person, reg, ms_)
        drop = reg.get("inconsistent_points") or []
        tr.add("pose", "4. Pose (keypoints)", ms=t.get("pose"),
               summary=f"thấy {sum(1 for r in table if r['status'] == 'visible')}/23 điểm thân+chân (ngưỡng điểm ≥ {ms_})"
                       + (f"; bị loại do vô lý giải phẫu: {', '.join(drop)}" if drop else ""),
               rows=[r for r in table if r["index"] >= 5], images=[{"label": "keypoints", "file": tr.image("02_pose", overlay)}])

        per_item, _, _ = eligibility.requirements_for(items, rules)
        rrows = []
        for pi in per_item:
            for kind, names in (("bắt buộc", pi["required"]), ("khuyến nghị", pi["recommended"])):
                for rg in names:
                    rrows.append({"món": pi["category"] + (f" ({pi['length']})" if pi["length"] else ""), "loại": kind, "vùng": rg,
                                  "thấy": bool(reg.get(rg)), "mã lỗi nếu thiếu": rules["region_issue_codes"].get(rg)})
        facts = {k: reg[k] for k in ("feet_cropped", "foot_length_px") if k in reg}
        tr.add("regions", "5. Vùng cơ thể cần cho từng món", rows=rrows, data=facts,
               status="ok" if all(r["thấy"] or r["loại"] != "bắt buộc" for r in rrows) else "fail",
               summary="yêu cầu của các món được gộp lại (áo+quần → toàn thân)")

    blocks = [i for i in report.issues if i.severity == "block"]
    tr.add("verdict", "6. Kết luận gate", status="ok" if report.ok else "fail",
           summary=f"{report.status} · tổng {t.get('total', 0):.0f} ms",
           rows=[{"mã": i.code, "mức": i.severity, "đối tượng": i.target, "thông báo": i.message_vi} for i in report.issues],
           data={"blocking": len(blocks)})
