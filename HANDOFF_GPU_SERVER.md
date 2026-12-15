# HANDOFF — tiếp tục dự án VON try-on trên GPU server

> Dán nguyên file này cho Claude Code đang chạy **trên GPU server** (Windows 11, PowerShell). Người dùng nói tiếng Việt; trả lời tiếng Việt.
> Bạn không có ngữ cảnh trước đó. Mọi thứ cần biết nằm ở đây và trong repo. Đọc hết file rồi làm theo mục "Việc cần làm".

## 1. Dự án là gì (3 dòng)
Lõi AI cho sản phẩm thử đồ ảo (virtual try-on): (1) **cổng kiểm tra ảnh** (ảnh người có đủ vùng cơ thể cho món đồ không) chạy trước mọi việc GPU, rồi (2) các stage thử đồ chạy trên **ComfyUI**
(quần áo: FASHN VTON v1.5; giày: Qwen-Image-Edit-2509, chưa làm). Ưu tiên độ chính xác trước, tốc độ sau (mục tiêu production p50 ≤ 5 s/món). SaaS nằm ngoài phạm vi.
Repo: `Hills081199/test-vton-flow` (GitHub). Đọc `CLAUDE.md` (quy tắc), `docs/PROGRESS.md` (tiến độ chi tiết), `docs/DECISIONS.md`, `docs/09-setup-gpu-server.md`.

## 2. Máy này
- Windows 11, Intel i7, **NVIDIA RTX 5060 Ti (16 GB VRAM, Blackwell)**, thuê theo giờ (mỗi giờ tốn tiền: làm gọn, đừng để chạy rảnh). Truy cập người dùng qua RDP; bạn có shell cục bộ.
- RTX 50-series cần driver ≥ 570 và PyTorch CUDA ≥ 12.8 (`cu128`, thử `cu130` nếu lỗi).
- 16 GB VRAM: đủ cho quần áo FASHN (~2 GB weights). **Qwen-Image-Edit-2509 (20B) không vừa nếu không offload/GGUF** → đừng tải trước khi kiểm tra RAM/đĩa và hỏi người dùng.

## 3. Đã làm được (trên MacBook M2, 2026-12-15) — chi tiết ở docs/PROGRESS.md
- Gate (kiểm tra ảnh) chạy với rtmlib thật; **39 test pytest xanh**. Luồng yêu cầu ảnh (D-011/D-012): chỉ áo → nửa trên; chỉ quần → từ hông xuống chân; áo+quần/đầm → toàn thân.
- FASHN VTON v1.5 **chạy thật** qua ComfyUI trên Mac nhưng **~11–13 phút/món** (MPS, 30 bước) — chỉ dùng để kiểm tra luồng. Cần bản vá MPS `scripts/patches/fashn_mps_rope.patch` (**chỉ Mac; GPU NVIDIA không cần**).
- Template `workflows/api/tryon_clothes_fashn_v15.api.json` đã sửa theo mã nguồn node và chạy được (VERIFIED trên Mac). Input thật của node: loader `model`; inference `garment_photo_type` ∈ {`model`,`flat-lay`}, `category` ∈ {`tops`,`bottoms`,`one-pieces`}, `steps`, `cfg`, `seed`, `skip_cfg_last_n_steps`, `segmentation_free`, `keep_model_loaded`, `pose_source`, `parser_backend`.
- **Chất lượng mới thử 2 mẫu, CHƯA đạt:** màu/hoạ tiết áo chuyển đúng, nhưng nền quanh người bị biến dạng (vệt "ma", cờ/xe méo) và với garment là ảnh người mẫu thì mặt bị đổi (F3 AC2 chưa đạt).
- Có công cụ debug: `scripts/serve_demo.py` (trang test cục bộ với dòng thời gian từng bước + ảnh trung gian), `scripts/debug_pose.py`, mỗi lần chạy ghi `runs/<id>/trace.json`.

## 4. Quy tắc bắt buộc (rút từ CLAUDE.md)
- **Không bịa** tên node ComfyUI, tên input, tên file model, số liệu. Kiểm tra mã nguồn node, `GET http://127.0.0.1:8188/object_info/<Node>`, hoặc model card; không chắc thì ghi `verify` và hỏi người dùng.
- **Đo, đừng đoán:** mọi số hiệu năng phải từ lần chạy thật (warm, p50/p95, tên GPU, VRAM peak bằng `nvidia-smi`).
- ComfyUI chỉ nghe `127.0.0.1`; không mở cổng ra internet. Không lưu mật khẩu/khoá nào vào repo hay file.
- **Riêng tư:** chỉ dùng ảnh mẫu CC0 (`python scripts\fetch_samples.py`) trên máy thuê. Không upload ảnh người thật của người dùng nếu họ chưa đồng ý rõ.
- Không commit ảnh người, `.env`, weights, `runs/`. Chỉ commit/push khi người dùng yêu cầu.
- Mỗi lựa chọn mới (model, ngưỡng, thư viện) → thêm dòng vào `docs/DECISIONS.md` (không xoá dòng cũ). Kết thúc mỗi phần: `pytest` xanh + ghi `docs/PROGRESS.md`.
- Gate phải chạy trước mọi việc GPU; request bị chặn không bao giờ tới ComfyUI.

## 5. Việc cần làm (theo thứ tự; báo kết quả từng bước cho người dùng)
**B0. Kiểm tra máy:** `nvidia-smi` (driver ≥ 570?), RAM, ổ đĩa trống, `winget --version`, `git --version`, `python --version`.

**B1. Cài đặt:** nếu repo chưa nằm trên máy, clone `Hills081199/test-vton-flow` vào `%USERPROFILE%\von\test-vton-flow` (nếu repo private thì người dùng sẽ chép file zip sang).
Chạy `.\scripts\setup_windows_gpu.ps1` (`Set-ExecutionPolicy -Scope Process Bypass -Force` trước). **Script này chưa từng chạy thử trên Windows** → đọc nó trước, nếu lỗi thì sửa script (đây là việc của bạn) và ghi lại. Log: `%USERPROFILE%\von\setup.log`.
Mong đợi: PyTorch thấy GPU và phép nhân ma trận CUDA chạy được (kiểm Blackwell), ComfyUI lên ở 127.0.0.1:8188, node FASHN load (`/object_info/FashnVtonLoader` có kết quả).

**B2. Chạy thử đầu cuối (profile `gpu_clothes` = quần áo thật, giày mock):**
```powershell
cd $HOME\von\test-vton-flow
$py = "$HOME\von\ComfyUI\.venv\Scripts\python.exe"
& $py -m pytest                                   # 39 test phải xanh
& $py scripts\fetch_samples.py                    # ảnh quần/áo CC0 -> data\samples
& $py scripts\run_tryon.py --person data\samples\polo_wp_cc0.jpg --top data\samples\top_hoodie_cc0.jpg --photo-type flat_lay --profile gpu_clothes
```
Lần đầu tải weights FASHN (~2 GB) qua ComfyUI (HF không token có thể chậm; token tuỳ chọn `HF_TOKEN`). Chạy lại lần 2 để lấy thời gian **warm**. Mở `runs\<id>\result.png` và `trace.json`.
Mong đợi nhanh hơn Mac rất nhiều (Mac: 20 s/bước). Ghi thời gian/bước, VRAM peak.

**B3. Benchmark thật:** tạo `data\eval\manifest.csv` (cột trong `data/README.md`) từ ảnh mẫu CC0, rồi
`& $py scripts\benchmark.py --manifest data\eval\manifest.csv --profile gpu_clothes --repeat 3` → ghi GPU, driver, VRAM peak, p50/p95 vào bảng ở cuối `docs/PROGRESS.md`. Thử thêm profile `gpu_clothes_fast` (12 bước, `fashn_vton_comfy_fast` trong `config/engines.json`) và đo chênh lệch chất lượng.

**B4. Điều tra chất lượng (F3 AC2 — nền bị biến dạng):** trên cùng ảnh, thử (a) `segmentation_free=false`, (b) steps 20/30/50, (c) garment flat-lay vs ảnh người mẫu, (d) ảnh người 3:4 toàn thân. Đề xuất sẵn: **composite lại pixel gốc ngoài vùng đồ** (mask từ human parser hoặc chênh lệch) như đã làm cho giày trong `von_core/compose.py`. Làm thử, đo bằng mắt + (tuỳ chọn) SSIM ngoài vùng đồ, ghi kết quả. Mọi thay đổi engine phải so trên cùng tập ảnh.

**B5. Giày (M4) — chỉ sau B2–B4 và khi người dùng đồng ý:** kiểm tra RAM/đĩa; verify tên node + file model của Qwen-Image-Edit-2509 và FLUX.2 klein 4B từ ComfyUI thật (`/object_info`), sửa `workflows/api/tryon_shoes_qwen_edit_2509*.api.json` (đang DRAFT), thử bản GGUF/offload vừa 16 GB, hoặc FLUX.2 klein 4B (Apache-2.0). Không dùng model non-commercial (CatVTON, IDM-VTON, FLUX.1-dev, FLUX.2 klein 9B) trong profile production.

**B6. Báo cáo:** cập nhật `docs/PROGRESS.md` (ngày, GPU, bước, số liệu, ghi chú) và `docs/DECISIONS.md`; chạy `pytest`; tóm tắt cho người dùng bằng tiếng Việt: đã chạy gì, số đo, lỗi, bước tiếp theo, **việc cần họ quyết định**.

## 6. Điểm cần người dùng quyết định (đừng tự chốt)
- `one_piece` (đầm) hiện mặc định yêu cầu toàn thân (D-012, tạm) — đúng ý chưa?
- Có đưa ảnh người thật lên máy thuê này để đánh giá chất lượng không?
- Chọn hướng giày trên 16 GB: GGUF/offload Qwen 20B, hay FLUX.2 klein 4B, hay thuê GPU 24–48 GB riêng cho giày.
- Bao nhiêu giờ thuê còn lại; khi xong hãy nhắc họ **tắt/xoá máy trên trang nhà cung cấp** (đóng cửa sổ RDP không dừng tính phí).

## 7. Bẫy đã gặp (đỡ mất thời gian)
- rtmlib từng in `load ...` ra stdout làm hỏng JSON → đã chuyển sang stderr; nếu parse lỗi, cắt từ ký tự `{` đầu.
- Client ComfyUI từng timeout cứng 600 s → đã có `timeout_s` theo engine (1800 s cho FASHN).
- Node FASHN đòi `onnxruntime-gpu`; script dùng `onnxruntime` CPU cho DWPose (nhỏ, tránh lỗi DLL CUDA trên GPU mới). Nếu muốn GPU, thử thay và đo.
- Windows: dùng `\`, không có `bash`/symlink thường (script dùng Junction). `scripts\setup_comfyui.sh` là cho Mac/Linux; Windows dùng `.ps1`.
- Gate: ảnh chỉ nửa trên → chỉ thử được áo; thử quần cần thấy hông→cổ chân. rtmlib hay "đoán" gối/cổ chân ngoài khung với điểm cao; gate đã có kiểm tra thứ tự hông<gối<cổ chân (`keypoints.consistency`).

## 8. Lệnh hay dùng
```powershell
& $py scripts\serve_demo.py --port 8765        # trang test: http://127.0.0.1:8765 (mở bằng trình duyệt trong phiên RDP)
& $py scripts\debug_pose.py --person <ảnh>      # keypoints + gate cho 7 kiểu yêu cầu
& $py scripts\check_image.py --person <ảnh> --top <ảnh sản phẩm>
Invoke-RestMethod http://127.0.0.1:8188/object_info/FashnVtonInference   # tên input thật của node
```
