# saas/

Chỗ dành cho phần SaaS (làm sau). Điền `SAAS_REQUIREMENTS.md`, rồi dùng skill idea-to-vibecode ở chế độ cập nhật
hoặc yêu cầu Claude Code lập kế hoạch từ file đó.

Ranh giới với core: SaaS chỉ nói chuyện với core qua `schemas/tryon_request.schema.json` → `schemas/tryon_result.schema.json`
(hoặc một HTTP wrapper mỏng quanh `von_core.pipeline.run_tryon`).
