# 05 — Milestones

Mỗi milestone kết thúc bằng: `pytest` xanh, cập nhật docs/PROGRESS.md, quyết định mới ghi vào docs/DECISIONS.md.

| ID | Tên | Máy | Kết quả / tiêu chí xong |
|---|---|---|---|
| M0 | Setup + mock E2E | Mac | venv, `pytest` 25/25 xanh, `run_tryon.py --profile mock` ra result.png |
| M1 | Gate thật (rtmlib) | Mac | verify layout keypoints (D-004); ≥40 ảnh thật có nhãn; tinh chỉnh ngưỡng; gate accuracy ≥95%, chặn nhầm ≤3% (F1) |
| M2 | Quần áo trên Mac | Mac | ComfyUI + FASHN node chạy; verify template; E2E top/bottom/one-piece; ghi thời gian thực tế trên M2 |
| M3 | Tập eval + baseline chất lượng | Mac / GPU thuê | 30-50 case quần áo, chấm rubric; nếu FASHN < 4.0 → thử Leffa (D-002) |
| M4 | Giày | GPU thuê ≥24 GB | verify template Qwen-Image-Edit-2509; tune crop/prompt; ≥20 case giày, fidelity ≥3.8; so sánh FLUX.2 klein 4B |
| M5 | Trọn bộ outfit | GPU | top+bottom+shoes; kiểm tra lỗi tích luỹ qua stage; chốt thứ tự stage (D-006) |
| M6 | Tối ưu hiệu năng | GPU 4060/4090/L4 | profile `gpu_fast`; p50 ≤5 s/món trên GPU đã chọn; fidelity giảm ≤0.3 |
| M7 | Đóng băng hợp đồng cho SaaS | — | schemas v1, ví dụ request/response, hướng dẫn gọi từ service |

## Extension proposals (ngoài phạm vi hiện tại)
- **Fit theo size thật** (S/M/L, số đo cơ thể): try-on hiện nay mô phỏng *hình ảnh* đồ trên người, không mô phỏng vải/size. Cần ước lượng số đo (ví dụ SMPL-X từ ảnh) + bảng size của shop.
- Phân loại tự động loại đồ từ ảnh sản phẩm (CLIP/VLM) để kiểm tra người dùng chọn đúng category.
- Phân đoạn người (human parsing) để kiểm tra che khuất (túi xách, tay che thân).
- Phụ kiện: túi, mũ, kính, trang sức (OmniTry-style).
- Video try-on, nhiều góc nhìn.
- Gợi ý chụp lại theo thời gian thực trên camera (chạy pose trên thiết bị).
- Fine-tune LoRA theo catalog của shop.
