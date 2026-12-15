# 02 — Pipeline AI

```
request(person, items[])
  │
  ├─ F2 check_items ── size / isolation / conflicts           (CPU, ~ms)
  ├─ F1 check_person
  │    ├─ quality: short side, blur, brightness                (CPU, ~5 ms)
  │    ├─ pose: rtmlib Wholebody → 133 keypoints               (CPU, ~100-300 ms, cần đo)
  │    └─ regions → rules per category → issues                (CPU, <1 ms)
  │
  ├─ status != pass  → trả report (mã lỗi + lời nhắc chụp lại), KHÔNG chạy GPU
  │
  └─ plan stages: one_piece | bottom → top → shoes
       ├─ clothes stage: ComfyUI workflow (FASHN VTON v1.5)  ← person hiện tại + garment
       └─ shoes stage : feet_box → crop 1024² → ComfyUI edit (Qwen-Image-Edit-2509) → paste_back
                         (crop giúp engine có nhiều pixel cho bàn chân → chính xác hơn, nhanh hơn)
  → runs/<run_id>/result.png + result.json
```

## Vì sao gate nằm ngoài ComfyUI khi chạy thật
- Request bị từ chối không chiếm hàng đợi GPU; phản hồi < 0.5 s để người dùng chụp lại ngay.
- Logic quy tắc dễ test (pytest) và đổi ngưỡng không cần sửa graph.
- Vẫn có custom nodes để demo/debug toàn bộ graph trong UI ComfyUI.

## Keypoints dùng (COCO-WholeBody)
0 mũi · 1-2 mắt · 5-6 vai · 7-8 khuỷu · 11-12 hông · 13-14 gối · 15-16 cổ chân · 17-19 bàn chân trái (ngón cái, ngón út, gót) · 20-22 bàn chân phải. Phải verify với backend thật (D-004).

## Quy tắc mặt trước / quay lưng
Ảnh chụp chính diện: vai TRÁI của người nằm bên PHẢI ảnh. Nếu ngược lại và không thấy mặt → `BACK_VIEW`.

## Thay engine
Thêm entry trong `config/engines.json` (type `comfy` hoặc `comfy_shoes`) + template API trong `workflows/api/`. Xem skill `.claude/skills/add-tryon-engine`.
