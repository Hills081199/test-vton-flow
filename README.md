# test-vton-flow — VON Virtual Try-On Core (ComfyUI)

Lõi AI thử đồ ảo: **kiểm tra ảnh trước** (đủ vùng cơ thể cho loại đồ, chất lượng ảnh) → **thử áo/quần/đồ liền thân/giày** qua ComfyUI → ảnh kết quả + JSON.
Phần SaaS làm sau: mô tả yêu cầu trong `saas/SAAS_REQUIREMENTS.md`.

## Chạy nhanh (Mac, không cần GPU)
```bash
python3.11 -m venv .venv && source .venv/bin/activate   # cần Python >= 3.10
pip install -r requirements.txt
pytest
python scripts/check_image.py --person data/me.jpg --shoes data/shoe.jpg
python scripts/run_tryon.py --person data/me.jpg --top data/shirt.jpg --bottom data/jeans.jpg --shoes data/shoe.jpg --profile mock
```
**Trang test (upload ảnh, xem kết quả):** `python scripts/serve_demo.py` rồi mở http://127.0.0.1:8765
Thử ảnh của bạn qua gate + xem keypoints: `python scripts/debug_pose.py --person data/me.jpg`

Profile: `mock` (không AI) · `mac` (quần áo thật qua ComfyUI) · `gpu` (chính xác, cần GPU ≥24 GB cho giày) · `gpu_fast`.

## Luồng chạy & debug từng bước
```
ảnh người + món đồ → [gate: chất lượng → pose → vùng cơ thể cần cho món → kết luận] → (bị chặn: dừng, không gọi GPU)
                   → [kế hoạch: bottom → top → shoes] → [engine từng stage qua ComfyUI] → result.png
```
- Yêu cầu ảnh theo món (D-011): chỉ áo → nửa trên · chỉ quần → từ hông xuống chân · áo+quần/đầm → toàn thân.
- `python scripts/serve_demo.py` → http://127.0.0.1:8765: upload ảnh, xem **dòng thời gian từng bước** (ảnh gốc, overlay keypoints,
  bảng vùng cơ thể, kết luận gate, ảnh vào/ra mỗi stage, workflow đã gửi ComfyUI, lỗi thật nếu có).
- Mỗi lần chạy ghi `runs/<id>/` gồm `result.json` (hợp đồng SaaS), `trace.json` + ảnh trung gian (chỉ để debug).
- `python scripts/debug_pose.py --person <ảnh>`: keypoints + kết quả gate cho 7 kiểu yêu cầu, không cần ảnh sản phẩm.
- `python scripts/fetch_samples.py`: tải vài ảnh quần/áo CC0 (Wikimedia) vào `data/samples/` để thử.

## Trạng thái (2026-12-15)
- Gate: hoạt động với rtmlib thật; 39 test xanh. Chưa tune ngưỡng trên bộ ảnh có nhãn (M1).
- Quần áo (FASHN VTON v1.5) chạy được thật trên MacBook M2 qua MPS nhưng **~10 phút/món** (không dùng cho production), cần
  bản vá `scripts/patches/fashn_mps_rope.patch`; chất lượng mới thử 2 mẫu (xem docs/PROGRESS.md).
- Giày (Qwen-Image-Edit-2509): template còn DRAFT, cần GPU ≥ 24 GB (docs/09-setup-gpu-server.md).
- ComfyUI cài ngoài repo: `bash scripts/setup_comfyui.sh` (clone `../ComfyUI`, cài node FASHN, link ComfyUI-VON).

## Cấu trúc
```
von_core/            gate, pose, regions, compose, comfy_client, engines, pipeline
comfyui_nodes/       custom nodes ComfyUI-VON (symlink vào ComfyUI/custom_nodes)
workflows/api/       template workflow API-format (DRAFT tới khi verify)
config/              eligibility_rules.json, engines.json
schemas/             hợp đồng JSON với SaaS
scripts/             check_image, run_tryon, benchmark, setup_comfyui.sh
fixtures/  tests/    dữ liệu test giả lập + pytest
docs/                spec, kiến trúc, milestones, quyết định, tiến độ
saas/                chỗ để bạn mô tả hệ thống SaaS sau
```
Bắt đầu đọc: `docs/01-features.md`, `docs/03-architecture.md`, `docs/05-milestones.md`.
