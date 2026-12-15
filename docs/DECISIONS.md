# DECISIONS

Trạng thái: **proposed (cần xác nhận)** · accepted · superseded. Thêm quyết định mới ở cuối, không xoá cái cũ.

| ID | Quyết định | Trạng thái | Lý do / phương án khác |
|---|---|---|---|
| D-001 | Orchestrator Python (`von_core`) ngoài ComfyUI; ComfyUI làm inference server qua HTTP API | proposed | Test được, gate không tốn GPU. Khác: toàn bộ trong graph; diffusers thuần |
| D-002 | Engine quần áo mặc định FASHN VTON v1.5 | accepted (2026-12-15) | Apache-2.0, ~2 GB, có node ComfyUI. Khác: Leffa (MIT); CatVTON/IDM-VTON chỉ để so sánh (NC) |
| D-003 | Engine giày: Qwen-Image-Edit-2509 trên crop bàn chân + paste feather | accepted (2026-12-15) | Apache-2.0, đa tham chiếu. Khác: FLUX.2 klein 4B (nhanh, Apache-2.0); OmniTry (NC base, ≥28 GB) |
| D-004 | Pose: rtmlib Wholebody, layout COCO-WholeBody 133 điểm (17-22 = bàn chân) | proposed — **verify index ở M1**: thân 0–16 đã khớp (2026-12-15, 1 ảnh); bàn chân 17–22 chưa verify (cần ảnh toàn thân) | Có điểm bàn chân, chạy CPU. Khác: DWPose trong controlnet_aux; Sapiens |
| D-005 | Ngưỡng gate ban đầu trong `config/eligibility_rules.json` | proposed — tune ở M1 | Giá trị khởi điểm, chưa đo trên ảnh thật |
| D-006 | Thứ tự stage: one_piece \| bottom → top → shoes | proposed — xác nhận ở M5 | Áo phủ cạp quần (kiểu không sơ vin); giày cuối trên bộ đồ hoàn chỉnh |
| D-007 | Profile production chỉ dùng weights cho phép thương mại | proposed | Sản phẩm SaaS thương mại |
| D-008 | Trên Mac M2 Air: giày = mock; đánh giá giày trên GPU thuê theo giờ | proposed | Model 20B không thực tế trên Air |
| D-009 | Mục tiêu 2-5 s/món là cho GPU ≥24 GB + ít bước; RTX 4060 8 GB có thể không đạt với giày | accepted (2026-12-15) — số liệu vẫn là ước tính, đo ở M6 | Số liệu hiện là ước tính, chưa benchmark |
| D-010 | "Độ chính xác fit" = độ trung thực hình ảnh đồ trên người, không phải fit theo size | accepted (2026-12-15) | Fit theo size là extension (docs/05) |
| D-011 | Luồng yêu cầu ảnh theo món: chỉ áo → nửa trên (vai+hông); chỉ quần → từ hông xuống chân (hông+gối+cổ chân, kể cả quần ngắn); áo+quần → toàn thân (hợp yêu cầu). Thêm kiểm tra thứ tự hông<gối<cổ chân để bỏ điểm chân bị model "đoán" ngoài khung | accepted (2026-12-15, theo yêu cầu của bạn) | Ảnh thật M1 cho thấy rtmlib đoán gối/cổ chân với điểm cao dù chân không có trong ảnh (false pass). `one_piece` chưa đổi (vẫn gối, +cổ chân nếu dài) — cần bạn quyết định. Ngưỡng `consistency.min_score=0.2` chưa tune trên tập ảnh có nhãn (D-005) |
| D-012 | `one_piece` (đầm/jumpsuit) luôn yêu cầu toàn thân (vai+hông+gối+cổ chân), cùng tinh thần D-011. "Có người" xét theo điểm TB của 8 điểm thân tin cậy nhất (`person_score_top_k`) thay vì TB 17 điểm, để ảnh chỉ thân trên/thân dưới không bị `NO_PERSON` | proposed — mặc định tạm do Claude chọn khi bạn bảo "cứ phát triển", bạn xem lại | Đầm che cả áo lẫn quần nên coi như áo+quần. Top-k chưa kiểm trên ảnh thân dưới thật; k=8 và ngưỡng 0.25 chưa tune (D-005) |
