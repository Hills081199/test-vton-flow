# 01 — Features (phạm vi Core AI)

ID cố định — không đổi số khi cập nhật. Mỗi feature có ≥3 tiêu chí chấp nhận (AC).

## F1 — Kiểm tra ảnh người (Eligibility gate)
Trước khi chạy diffusion, kiểm tra ảnh người có đủ điều kiện cho các món đồ được yêu cầu.
- Chất lượng: cạnh ngắn ≥ 512px, không mờ (Laplacian), không quá tối/cháy sáng.
- Đúng 1 người, quay mặt về máy ảnh, đủ lớn trong khung hình.
- Vùng cơ thể bắt buộc theo món cần thử (config/eligibility_rules.json; yêu cầu của nhiều món được **gộp lại**):
  - **Chỉ áo (top)** → nửa trên là đủ: 2 vai + 2 hông.
  - **Chỉ quần (bottom)** → thấy từ hông xuống chân: hông + 2 gối + 2 cổ chân (dài hay ngắn đều cần, D-011).
  - **Áo + quần** → toàn thân (hợp của hai yêu cầu trên): vai + hông + gối + cổ chân.
  - one_piece → toàn thân như áo+quần (D-012, tạm) · shoes → 2 cổ chân + 2 bàn chân (≥2/3 điểm mỗi chân), không bị cắt mép ảnh.
- Chống "đoán" sai của model pose: nếu gối không nằm dưới hông hoặc cổ chân không nằm dưới gối (cùng bên), coi điểm gối/cổ chân đó là không thấy (`regions.inconsistent_points`).
**AC**
1. 23 test case trong `fixtures/requests/` cho đúng `status` và đúng tập mã lỗi `block`.
2. Mỗi issue có `code` ổn định + `message_vi` + `message_en` hướng dẫn chụp lại cụ thể.
3. Thử giày với ảnh không thấy chân → `MISSING_FEET`/`MISSING_ANKLES`; thử quần (dài hoặc ngắn) hoặc áo + quần với ảnh nửa người → `MISSING_KNEES`/`MISSING_ANKLES`; chỉ thử áo với ảnh nửa người → pass.
4. Trên tập ảnh thật có nhãn (M1), độ chính xác quyết định pass/retake ≥ 95%, tỉ lệ chặn nhầm ảnh tốt ≤ 3%.
5. Gate chạy ≤ 300 ms trên CPU Mac M2 (không tính lần load model đầu tiên).

## F2 — Kiểm tra ảnh sản phẩm & yêu cầu
- Ảnh sản phẩm đọc được, cạnh ngắn ≥ 256px, tách được khỏi nền (với ảnh flat-lay).
- Không trùng loại, không ghép one_piece với top/bottom.
**AC**
1. Ảnh nhiễu/không tách nền + `photo_type=flat_lay` → `replace_garment`.
2. `photo_type=model` bỏ qua kiểm tra tách nền.
3. Yêu cầu one_piece + top → `CONFLICTING_ITEMS` (target `request`).

## F3 — Thử quần áo (top / bottom / one_piece)
Engine mặc định FASHN VTON v1.5 qua ComfyUI (Apache-2.0, ~972M tham số, mask-free).
**AC**
1. Chạy được end-to-end qua `scripts/run_tryon.py --profile mac|gpu` với template đã verify (M2).
2. Ảnh kết quả cùng kích thước ảnh gốc; giữ nguyên khuôn mặt, tư thế, nền ngoài vùng đồ.
3. Điểm trung bình đánh giá người ≥ 4.0/5 cho "garment fidelity" trên tập eval (M3).
4. Engine thay được bằng cấu hình (config/engines.json) mà không sửa code pipeline.

## F4 — Thử giày dép
Crop vùng bàn chân (từ keypoints) → engine chỉnh ảnh đa tham chiếu (mặc định Qwen-Image-Edit-2509) → dán lại có feather.
**AC**
1. Vùng crop vuông, chứa cả cổ chân và mũi chân, không vượt mép ảnh (test_compose).
2. Pixel ngoài vùng crop không đổi (test_compose).
3. Điểm "garment fidelity" giày ≥ 3.8/5 trên tập eval giày (M4); màu/logo/đế không sai rõ rệt ở ≥ 80% case.

## F5 — Ghép trọn bộ (outfit)
Thứ tự: one_piece | bottom → top → shoes. Mỗi stage nhận output của stage trước.
**AC**
1. Request top+bottom+shoes chạy đủ 3 stage đúng thứ tự (test_pipeline_mock).
2. `runs/<run_id>/` có `result.png`, `stage*.png`, `result.json` hợp lệ theo `schemas/tryon_result.schema.json`.
3. Lỗi engine → `status=failed` + `error` rõ ràng, không crash.

## F6 — Đánh giá & benchmark
**AC**
1. `scripts/benchmark.py` xuất `summary.csv`, `gate_metrics.json`, `latency.json` (p50/p95), `review.html`, `ratings_template.csv`.
2. Rubric chấm điểm 5 tiêu chí trong docs/07-evaluation.md.
3. Có warm-up để tách thời gian load model khỏi thời gian suy luận.

## F7 — Tích hợp ComfyUI
**AC**
1. Custom nodes `VON Eligibility Check`, `VON Gate`, `VON Feet Crop`, `VON Paste Back` load được trong ComfyUI.
2. Template API-format có placeholder `{{...}}`, được điền đầy đủ (test_schemas_and_templates).
3. Client báo lỗi node của ComfyUI nguyên văn trong `error`.

## F8 — Profile hiệu năng
`mock` (không AI) · `mac` (quần áo thật, giày mock) · `gpu` (chính xác) · `gpu_fast` (ít bước).
**AC**
1. Đổi profile bằng `--profile`/`VON_PROFILE`, không sửa code.
2. Mỗi profile được benchmark và ghi kết quả vào docs/PROGRESS.md.
3. Mục tiêu production: p50 ≤ 5 s/món trên GPU đã chọn (M6), không giảm điểm fidelity quá 0.3 so với profile `gpu`.

## F9 — Hợp đồng cho SaaS (placeholder)
**AC**
1. `schemas/tryon_request.schema.json` và `tryon_result.schema.json` là hợp đồng duy nhất giữa SaaS và core.
2. Thư mục `saas/` có template yêu cầu để bạn điền sau.
3. Core không phụ thuộc vào bất kỳ chi tiết SaaS nào (auth, billing, storage).

## Ngoài phạm vi (Extension proposals)
Xem docs/05-milestones.md mục "Extension proposals".
