# 04 — Data model

## TryOnRequest (`schemas/tryon_request.schema.json`)
| Trường | Kiểu | Ghi chú |
|---|---|---|
| request_id | string | tuỳ chọn, SaaS cấp |
| person_image | string | đường dẫn / URI |
| items[] | 1-4 | `category` ∈ top, bottom, one_piece, shoes; `image`; `length` short/long; `photo_type` auto/flat_lay/model; `sku` |
| profile | string | mock / mac / gpu / gpu_fast |
| options | object | seed, return_stages, skip_gate (chỉ admin) |

## EligibilityReport (`schemas/eligibility_report.schema.json`)
`ok`, `status` (pass | retake_person | replace_garment | retake_both), `issues[]` (code, severity block|warn, target person|request|garment:i, message_vi, message_en, details), `regions` (cờ từng vùng, feet_cropped, foot_length_px, back_view, person_height_ratio, quality), `timings_ms`.

## TryOnResult (`schemas/tryon_result.schema.json`)
`run_id`, `status` (completed | rejected | failed), `profile`, `eligibility`, `stages[]` (index, category, engine, ms, output), `output_image`, `error`, `timings_ms` (gate, total).

## Mã lỗi (ổn định — SaaS map theo mã)
IMG_UNREADABLE, IMG_TOO_SMALL, IMG_BLURRY, IMG_TOO_DARK, IMG_TOO_BRIGHT, NO_PERSON, MULTIPLE_PERSONS, PERSON_TOO_SMALL, BACK_VIEW, MISSING_SHOULDERS, MISSING_HIPS, MISSING_KNEES, MISSING_ANKLES, MISSING_FEET, FEET_CROPPED, FEET_TOO_SMALL (warn), MISSING_ELBOWS (warn), GARMENT_UNREADABLE, GARMENT_TOO_SMALL, GARMENT_NOT_ISOLATED, CONFLICTING_ITEMS, DUPLICATE_CATEGORY.

## Lưu trữ trên đĩa
```
runs/<run_id>/result.json  result.png  stage<i>_<category>.png
runs/bench-<ts>/summary.csv gate_metrics.json latency.json review.html ratings_template.csv
```
