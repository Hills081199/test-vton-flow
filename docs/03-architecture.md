# 03 — Kiến trúc & lựa chọn công nghệ

> Brief chỉ định **ComfyUI** (bắt buộc). Các lựa chọn còn lại là đề xuất — trạng thái **cần bạn xác nhận** (docs/DECISIONS.md).

## Thành phần
| Thành phần | Công nghệ | Vai trò |
|---|---|---|
| Inference server | ComfyUI (HTTP API `/prompt`, `/history`, `/view`, `/upload/image`) | Chạy model diffusion, giữ model nóng trong VRAM |
| Core orchestration | Python ≥3.10, package `von_core` | Gate, lập kế hoạch stage, gọi ComfyUI, crop/paste, lưu kết quả |
| Pose | rtmlib `Wholebody` (DWPose/RTMW, ONNX Runtime) | 133 keypoints toàn thân gồm bàn chân; chạy CPU trên Mac |
| Engine quần áo | FASHN VTON v1.5 qua node `ComfyUI-FASHN-VTON` | top / bottom / one-piece |
| Engine giày | Qwen-Image-Edit-2509 (node có sẵn của ComfyUI) | Chỉnh ảnh đa tham chiếu trên crop bàn chân |
| Custom nodes | `comfyui_nodes/ComfyUI-VON` | Gate + crop/paste trong graph ComfyUI |
| Hợp đồng | JSON Schema (`schemas/`) | Ranh giới với SaaS sau này |

## Đề xuất stack & lý do
1. **Orchestrator Python bên ngoài + ComfyUI làm inference server** (D-001).
   Lý do: test được bằng pytest, gate không tốn GPU, đổi engine bằng config, SaaS sau này chỉ cần gọi 1 hàm/HTTP.
   Phương án khác: (a) toàn bộ trong 1 graph ComfyUI (dễ demo, khó test/nhánh logic); (b) bỏ ComfyUI, dùng diffusers trực tiếp (nhanh hơn chút, nhưng trái với brief).
2. **Engine quần áo: FASHN VTON v1.5** (D-002). Apache-2.0 cả code và weights, ~972M tham số (~2 GB), mask-free, có node ComfyUI cộng đồng.
   Phương án khác: Leffa (MIT; ~6 s/A100 theo FASHN blog), CatVTON (<8 GB VRAM nhưng CC BY-NC-SA → chỉ dùng làm mốc so sánh nội bộ).
3. **Engine giày: Qwen-Image-Edit-2509 + crop bàn chân** (D-003). Apache-2.0, 20B tham số, nhận nhiều ảnh tham chiếu.
   Phương án khác: FLUX.2 [klein] 4B (Apache-2.0, nhẹ hơn nhiều — ứng viên cho mục tiêu tốc độ; 9B là non-commercial); OmniTry (hỗ trợ giày/phụ kiện nhưng dựa trên FLUX.1-Fill-dev non-commercial, cần ≥28 GB VRAM).
4. **Pose: rtmlib Wholebody** (D-004). Có keypoints bàn chân (cần cho kiểm tra thử giày), chạy ONNX CPU nên dùng được trên Mac.
   Phương án khác: DWPose trong `comfyui_controlnet_aux`; Sapiens (chính xác hơn, nặng hơn).

## Phần cứng
| Giai đoạn | Máy | Chạy được gì (ước tính — phải đo) |
|---|---|---|
| Dev | MacBook Air M2 (giả định 16 GB RAM) | gate (CPU), FASHN qua MPS (cần kiểm chứng), giày = mock |
| Đánh giá giày | GPU thuê theo giờ, ≥24 GB VRAM | Qwen-Image-Edit-2509 fp8 |
| Production | ≥ RTX 4090 / L4 / L40S (24 GB+) | Mục tiêu 2-5 s/món với profile `gpu_fast` |

RTX 4060 (8 GB) / 4060 Ti 16 GB: đủ cho gate + FASHN; giày với model 20B cần offload/GGUF → chậm. Xem D-009.

## Đường tối ưu hiệu năng (sau khi đã đạt độ chính xác)
- Giữ model nóng (ComfyUI không unload), warm-up khi khởi động worker.
- Giảm bước: FASHN 30 → 12-20 bước, `skip_cfg_last_n_steps`; giày: LoRA Lightning 4/8 bước.
- fp8 / nvfp4 weights trên GPU hỗ trợ; `torch.compile` nếu ổn định.
- Crop vùng cần sửa (đã làm cho giày) để giảm pixel phải sinh.
- Gộp top+bottom thành 1 stage nếu engine hỗ trợ (ví dụ LoRA try-on đa ảnh) — đánh giá ở M6.
- Chạy song song gate (CPU) với upload ảnh; hàng đợi theo GPU worker.

## Bảo mật & quyền riêng tư (core)
- Không log ảnh người ra ngoài `runs/`; `runs/` và `data/` bị git-ignore.
- Không key/secret trong code; `.env` bị ignore, chỉ commit `.env.example`.
