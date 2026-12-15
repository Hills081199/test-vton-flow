# 07 — Đánh giá độ chính xác

Ưu tiên độ chính xác trước, tốc độ sau (brief). Mọi thay đổi engine/tham số phải so trên **cùng tập eval**.

## Tập dữ liệu (data/eval/, không commit)
- Gate: ≥40 ảnh người có nhãn `expected_status`, gồm: toàn thân, nửa người, tới gối, chân bị cắt, quay lưng, 2 người, thiếu sáng, mờ.
- Try-on: 30-50 cặp người × sản phẩm cho quần áo (đa dạng dáng người, màu da, hoạ tiết, chữ/logo, áo dài tay, váy, quần dài/ngắn); ≥20 cặp cho giày (sneaker, cao gót, sandal, boot; nhiều màu sàn).
- Chỉ dùng ảnh có quyền sử dụng.

## Chỉ số
| Nhóm | Chỉ số | Mục tiêu |
|---|---|---|
| Gate | accuracy pass/retake | ≥95% |
| Gate | chặn nhầm ảnh tốt (false reject) | ≤3% |
| Try-on | rubric người chấm (1-5) | garment fidelity ≥4.0 (giày ≥3.8) |
| Hiệu năng | p50 / p95 end-to-end / món, đã warm | báo cáo theo GPU; mục tiêu production p50 ≤5 s |

## Rubric chấm (ratings_template.csv)
1. **garment_fidelity** — màu, hoạ tiết, logo/chữ, chi tiết (cổ, nút, dây giày, đế) giống ảnh sản phẩm.
2. **fit_and_drape** — đồ ôm theo dáng, nếp gấp tự nhiên, đúng vị trí.
3. **shape_length** — đúng độ dài/kiểu (tay ngắn/dài, quần lửng/dài, cổ giày).
4. **identity_body** — mặt, da, tóc, dáng, tay, nền ngoài vùng đồ không bị đổi.
5. **artifacts** — 5 = không lỗi (tay thừa, vệt, viền dán, ngón chân lạ).

Tính trung bình từng tiêu chí; báo cáo trong docs/PROGRESS.md kèm profile, GPU, số bước, seed.

## Chỉ số tự động (tuỳ chọn, M3+)
- Giữ nguyên vùng không đổi: SSIM/LPIPS trên vùng ngoài crop (giày) hoặc ngoài mask áo.
- Độ giống sản phẩm: cosine DINOv2/CLIP giữa crop sản phẩm và vùng đồ trên ảnh kết quả.
Chỉ dùng để so sánh tương đối, không thay chấm người.
