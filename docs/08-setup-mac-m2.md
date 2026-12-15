# 08 — Chạy trên MacBook Air M2

## 1. Core (không cần GPU)
```bash
cd von-tryon
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
pytest                                     # 25 test, phải xanh
python scripts/run_tryon.py --person <ảnh> --top <ảnh> --profile mock \
  --pose fixture:fixtures/pose/full_body_front.json   # chưa cần ảnh thật có người
```
Với ảnh thật: bỏ `--pose ...` để dùng rtmlib (lần đầu tự tải ONNX model).

```bash
python scripts/check_image.py --person data/me.jpg --shoes data/shoe.jpg
```
Exit code 0 = pass, 2 = cần chụp lại / đổi ảnh.

## 2. ComfyUI + engine quần áo
```bash
bash scripts/setup_comfyui.sh            # clone ComfyUI cạnh repo, cài node FASHN + symlink ComfyUI-VON
cd ../ComfyUI && source .venv/bin/activate
python main.py --listen 127.0.0.1 --port 8188
```
- Mở http://127.0.0.1:8188, dựng graph FASHN, chạy thử, Export (API) → cập nhật `workflows/api/tryon_clothes_fashn_v15.api.json` (milestone M2).
- Chạy: `python scripts/run_tryon.py --person data/me.jpg --top data/shirt.jpg --profile mac`

## Lưu ý Mac
- PyTorch dùng backend MPS; nếu một op chưa hỗ trợ, thử `PYTORCH_ENABLE_MPS_FALLBACK=1` (chậm hơn).
- 20B model giày không thực tế trên Air → profile `mac` để giày ở chế độ mock; đánh giá giày trên GPU thuê (docs/09).
- Ghi lại thời gian thực tế vào docs/PROGRESS.md; đừng kỳ vọng tốc độ production trên Air.
