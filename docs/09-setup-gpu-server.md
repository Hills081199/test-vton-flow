# 09 — Chạy trên GPU server thuê

## Cấu hình đề xuất để thuê (đề xuất 2026-12-15)
- **GPU:** 1× NVIDIA L40S 48 GB (hoặc RTX 6000 Ada / A6000 48 GB) → Qwen-Image-Edit-2509 fp8 + text encoder + FASHN nằm trọn VRAM, không offload.
- **Rẻ hơn:** 1× RTX 4090 24 GB (có offload, chậm hơn) — dùng thêm một buổi ngắn ở M6 để so với mục tiêu p50 ≤ 5 s/món.
- Tránh card 8–16 GB cho giày. CPU ≥ 8 vCPU, RAM ≥ 64 GB, NVMe ≥ 200 GB, Ubuntu 22.04/24.04, driver CUDA 12.x.
- Thuê on-demand theo giờ (không spot), key SSH riêng/tạm; không mở cổng 8188 ra internet. Không upload ảnh người thật lên server thuê nếu chưa đồng ý rõ.
- Trên Mac, node FASHN cần bản vá MPS: `git -C ../ComfyUI/custom_nodes/ComfyUI-FASHN-VTON apply $PWD/scripts/patches/fashn_mps_rope.patch` (GPU NVIDIA không cần).
- Trên NVIDIA dùng `onnxruntime-gpu` theo requirements của node; trên Mac thay bằng `onnxruntime` (không có wheel GPU cho Mac).

## Server Windows 11 + RTX 5060 Ti 16 GB (thuê giờ, truy cập RDP)
- **Không có SSH/shell từ xa** → chạy một lần trong PowerShell của phiên RDP: `.\scripts\setup_windows_gpu.ps1 -RepoUrl <git url>`
  (hoặc đặt sẵn thư mục repo ở `%USERPROFILE%\von\test-vton-flow`). Log ở `%USERPROFILE%\von\setup.log`.
- RTX 50-series (Blackwell) cần driver ≥ 570 và PyTorch bản CUDA ≥ 12.8 (`-CudaTag cu128`, thử `cu130` nếu lỗi). Script kiểm tra bằng một phép nhân ma trận trên GPU.
- 16 GB VRAM: đủ cho gate + **quần áo FASHN (profile `gpu_clothes`)**. Giày Qwen-Image-Edit-2509 (20B) **không vừa** nếu không offload/GGUF → thử FLUX.2 klein 4B hoặc GGUF ở M4; ghi kết quả đo, đừng đoán (D-009).
- DWPose dùng `onnxruntime` CPU (tránh lỗi DLL CUDA trên GPU mới). ComfyUI chỉ nghe 127.0.0.1; xem UI bằng chính trình duyệt trong RDP.
- Không lưu mật khẩu RDP vào repo/tài liệu. Chỉ dùng ảnh mẫu CC0 (`scripts/fetch_samples.py`) trên máy thuê, trừ khi bạn đồng ý đưa ảnh người thật lên.

Khuyến nghị cho đánh giá giày: 1 GPU ≥24 GB VRAM (ví dụ RTX 4090 / L4 / A10G 24 GB / L40S), Ubuntu, CUDA driver mới.

```bash
git clone <repo của bạn> von-tryon && cd von-tryon
bash scripts/setup_comfyui.sh
# NVIDIA: đổi onnxruntime -> onnxruntime-gpu nếu muốn gate chạy GPU (không bắt buộc, CPU đủ nhanh)
# Tải weights theo docs/06-models-and-licenses.md vào ComfyUI/models/...
cd ../ComfyUI && source .venv/bin/activate && python main.py --listen 127.0.0.1 --port 8188
```
Trong terminal khác:
```bash
cd von-tryon && source ../ComfyUI/.venv/bin/activate
python scripts/benchmark.py --manifest data/eval/manifest.csv --profile gpu --repeat 3
```
- Không mở cổng 8188 ra internet; dùng SSH tunnel: `ssh -L 8188:127.0.0.1:8188 user@server`.
- Ghi GPU, driver, VRAM peak (`nvidia-smi`), p50/p95 vào docs/PROGRESS.md.
- RTX 4060 8 GB: chạy được gate + quần áo; giày 20B cần offload/GGUF → đo trước khi chốt (D-009).
