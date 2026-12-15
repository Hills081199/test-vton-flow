# 06 — Model & giấy phép

Kiểm tra ngày 2026-12-15. **Luôn đọc lại model card trước khi dùng thương mại.** SaaS thương mại chỉ được dùng weights cho phép thương mại (D-007).

| Model | Dùng cho | Code / Weights license | Ghi chú (nguồn) |
|---|---|---|---|
| FASHN VTON v1.5 | quần áo (mặc định) | Apache-2.0 / Apache-2.0 | 972M tham số (~2 GB), mask-free, pixel space; node `ComfyUI-FASHN-VTON` (drphero) tự tải weights về `models/fashn-vton/` |
| Leffa | quần áo (dự phòng) | MIT / MIT | ~6 s trên A100 (FASHN blog); kiểm tra license của base checkpoints & dữ liệu huấn luyện |
| CatVTON | mốc so sánh | CC BY-NC-SA 4.0 | <8 GB VRAM ở 1024×768; **không dùng thương mại** |
| IDM-VTON | mốc so sánh | CC BY-NC-SA 4.0 | SDXL, ~17 s A100; **không dùng thương mại** |
| Qwen-Image-Edit-2509 | giày (mặc định) | Apache-2.0 | 20B tham số; file ComfyUI do Comfy-Org đóng gói (bf16/fp8) |
| FLUX.2 [klein] 4B | giày/edit nhanh (ứng viên) | Apache-2.0 | 9B là FLUX Non-Commercial License |
| OmniTry | giày/phụ kiện (tham khảo) | Apache-2.0 LoRA trên FLUX.1-Fill-dev (non-commercial) | cần ≥28 GB VRAM |
| rtmlib Wholebody (DWPose/RTMW) | pose 133 điểm | kiểm tra license repo rtmlib & weights trước khi dùng thương mại | chạy ONNX CPU |

## File cần tải (profile `gpu`, verify tên chính xác ở M4)
```
ComfyUI/models/diffusion_models/qwen_image_edit_2509_fp8_e4m3fn.safetensors
ComfyUI/models/text_encoders/qwen_2.5_vl_7b_fp8_scaled.safetensors
ComfyUI/models/vae/qwen_image_vae.safetensors
ComfyUI/models/loras/<Lightning 4-step LoRA cho 2509>   # profile gpu_fast
```
Nguồn: Hugging Face `Comfy-Org/Qwen-Image-Edit_ComfyUI`. FASHN weights: `fashn-ai/fashn-vton-1.5` (node tự tải).

## Nguồn tham khảo
- https://github.com/fashn-AI/fashn-vton-1.5
- https://fashn.ai/blog/comparing-the-top-4-open-source-virtual-try-on-viton-models
- https://github.com/XQ0820/open-virtual-try-on-models (bảng license, kiểm tra 2026-10-19)
- https://comfy.icu/extension/drphero__ComfyUI-FASHN-VTON
- https://huggingface.co/Comfy-Org/Qwen-Image-Edit_ComfyUI
- https://bfl.ai/blog/flux2-klein-towards-interactive-visual-intelligence
- https://omnitry.github.io
