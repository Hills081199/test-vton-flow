# Bootstrap prompt (dán vào Claude Code khi mở repo lần đầu)

```
Bạn đang làm việc trong repo VON virtual try-on core. Hãy:
1. Đọc CLAUDE.md, docs/01-features.md, docs/03-architecture.md, docs/05-milestones.md, docs/DECISIONS.md, docs/PROGRESS.md.
2. Tóm tắt cho tôi (tiếng Việt, ≤15 dòng): hệ thống làm gì, các quyết định đang ở trạng thái "proposed" cần tôi xác nhận (đặc biệt D-002, D-003, D-009, D-010).
3. Hỏi tôi xác nhận các quyết định đó. Chưa sửa code trước khi tôi trả lời.
4. Sau khi tôi xác nhận, chạy milestone M0: tạo venv, cài requirements.txt, chạy pytest, chạy
   scripts/run_tryon.py với --profile mock và --pose fixture:fixtures/pose/full_body_front.json trên một ảnh bất kỳ trong data/.
5. Ghi kết quả vào docs/PROGRESS.md và đề xuất bước đầu tiên của M1.
Không tự bịa tên node ComfyUI, tên file model hay thông số; chỗ nào chưa chắc hãy đánh dấu verify và hỏi tôi.
```
