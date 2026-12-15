# PROGRESS

Cập nhật sau mỗi phiên làm việc: ngày, milestone, đã làm, số liệu, bước tiếp theo.

## 2026-12-15 — Sửa "ảnh nhoè" (F3 AC2, D-014): crop 2:3 quanh người + giữ pixel gốc ngoài vùng đồ
- Phản hồi của bạn (ảnh 600×600, hoodie flat-lay): 8 và 12 bước vẫn nhoè. Nguyên nhân đo được: (1) FASHN vẽ ở 576×864 cố định → ảnh vuông bị thu còn 576×576, người chỉ ~250 px; (2) model vẽ lại toàn ảnh → nền/mặt/quần mềm đi, bậc thang cạnh tay áo nhoè; (3) ít bước/ít CFG → áo thiếu texture.
- Làm: `compose.person_box` (khung 2:3 quanh keypoints, kẹp trong ảnh), `compose.garment_region_mask` + `compose.composite`; node ComfyUI `VONGarmentComposite` (parser FASHN trên GPU); template `tryon_clothes_fashn_v15_composite.api.json` (DRAFT → chạy thật OK); engine param `crop_person`. Test mới: 3 test trong `tests/test_compose.py` → 42/42 xanh.
- Kết quả trên ảnh của bạn: nền, mặt, tay, quần giữ nguyên pixel gốc (sắc nét); màu áo xám đúng hơn (bản cũ ngả xanh). Áo vẫn mềm hơn bản 30 bước ở texture vải.
- Thí nghiệm bộ lấy mẫu (in-process, cùng seed 7, crop ảnh của bạn; SSIM so Euler 30 bước; thời gian gồm tiền xử lý, khi ComfyUI cũng đang giữ GPU): Euler 12/CFG 4: 6,63 s, 0,972 · 12/CFG 11: 9,56 s, 0,988 · 12/CFG 8: 8,32 s, 0,985 · 10/CFG 9: 7,90 s, 0,982 · 10/CFG 6: 6,66 s, 0,978 · 8/CFG 7: 6,27 s, 0,975 · 16/CFG 4: 8,23 s, 0,972 · Heun 6/CFG 2: 6,22 s, 0,973 · Heun 8/CFG 3: 8,69 s, 0,980 · mu 0,5: 0,923 · mu 2,5: 0,957 · cfg 2,0: 0,843. → CFG ở nhiều bước quan trọng hơn số bước; Heun/mu không đáng dùng.
- E2E `run_tryon.py` (ảnh của bạn + blouse CC0): `gpu_clothes_sharp` (10 bước, CFG 6) 7,47–7,78 s; `gpu_clothes_sharp_12` (12 bước, CFG 11) 10,46–10,77 s. Chậm hơn mục tiêu 5 s: trên RTX 5060 Ti chưa có cấu hình vừa ≤5 s vừa giữ chi tiết áo.
- Chưa làm: chấm rubric nhiều ảnh (M3); kiểm tra mask khi tay/túi che áo, quần/đầm; chạy trên Mac.

## 2026-12-15 — GPU server (Windows 11, RTX 5060 Ti 16 GB) + tối ưu tốc độ FASHN (M6 sớm, D-013)
- Máy: RTX 5060 Ti 16 GB (sm_120), driver 616.56, RAM 28 GB. Cài bằng `scripts/setup_windows_gpu.ps1` (chạy được lần đầu; Git + Python 3.11 cài qua winget). PyTorch 2.11.0+cu128 thấy GPU, matmul OK. ComfyUI ở 127.0.0.1:8188. `pytest` 39/39 xanh.
- Template FASHN chạy end-to-end trên CUDA (không cần bản vá MPS). FASHN dùng bf16, PyTorch SDPA; độ phân giải model cố định 864×576.
- **Đo trước tối ưu (warm, 1 cặp ảnh, ComfyUI exec time):** tuyến tính ≈ 2,3 s cố định + 1,17 s/bước → 30 bước 37,5 s; 12 bước 16,5 s; 8 bước 11,6 s. Profile trong tiến trình: DWPose 1,42–1,52 s (chạy **CPU** vì chỉ cài `onnxruntime` CPU), human parser 0,34–0,41 s; mỗi bước CFG = batch 2.
- **Microbench 1 bước transformer:** CFG batch 2: 1186 ms; chỉ conditional batch 1: 584 ms; + cuDNN attention: 400 ms (rel err so với efficient 1%); + fp8 Linear (`torch._scaled_mm`, 140 lớp): 370 ms nhưng rel err 6% → bỏ. FlashAttention không có trong wheel Windows; không có triton → không `torch.compile`.
- **Đã làm:** (1) `scripts/patches/fashn_gpu_speed.patch` cho node FASHN (commit 7baa084): bước không áp CFG chạy batch 1 (cùng toán học), ưu tiên cuDNN attention trên CUDA. (2) `onnxruntime-gpu==1.22.0` (CUDA 12; bản 1.32 cần CUDA 13 → DWPose rơi về CPU) → DWPose trên GPU. (3) Template thêm placeholder `SKIP_CFG_LAST` (`params.skip_cfg_last_n_steps`, mặc định 1). (4) `gpu_clothes_fast` = 8 bước, CFG chỉ 2 bước đầu; thêm `gpu_clothes_fast_nocfg` = 12 bước không CFG. (5) Setup script cài ort-gpu 1.22 + áp bản vá.
- **Sau tối ưu (ComfyUI exec, median 2 lần, seed khác nhau):** 30 bước/CFG 24,5 s · 12 bước/CFG 9,7 s · **8 bước/CFG 2 bước đầu 4,3 s** · 12 bước không CFG 5,1 s · 8 bước không CFG 3,5 s. Chi phí cố định còn ~0,3 s.
- **E2E `run_tryon.py` (gồm gate ~0,3 s, upload, lưu ảnh/trace), 2 áo:** `gpu_clothes_fast` 5,13 / 5,34 s; `gpu_clothes_fast_nocfg` 5,85 / 5,93 s. VRAM peak (in-process) 3,2 GB.
- **Chất lượng (nhìn, 1 người × 1 áo blouse, chưa chấm rubric):** 30 bước bản vá ≈ bản cũ. 8 bước/CFG 2 bước: mềm hơn, nếp ly kém sắc. 12 bước không CFG: giữ chi tiết khá, màu nhạt hơn. 8 bước không CFG: nhoè rõ → không dùng. Mọi cấu hình với garment `photo_type=model` trên ma-nơ-canh đều có lúc đổi luôn quần (segmentation_free=true).
- **Bẫy benchmark:** ComfyUI cache kết quả khi input y hệt (cùng ảnh + seed cố định 42) → lần chạy lặp trả về ~0,02 s. `benchmark.py --repeat` với seed cố định sẽ đo cache, không đo suy luận — cần đổi seed mỗi lần lặp (chưa sửa).
- Chưa đạt / còn mở: chất lượng chưa chấm (M3); nền/tay áo bị dính hoạ tiết thảm với ảnh hoodie flat-lay nền rối (F3 AC2, B4); giày (M4) chưa làm.

## 2026-12-15 — M2 (một phần): FASHN VTON v1.5 chạy thật trên MacBook Air M2 (MPS)
- Cài: ComfyUI + node `drphero/ComfyUI-FASHN-VTON` (Python 3.11, PyTorch 2.15 MPS). Node yêu cầu `onnxruntime-gpu` (không có trên Mac) → dùng `onnxruntime` CPU. Weights tự tải về `ComfyUI/models/fashn-vton/` (~2 GB + DWPose).
- **Template `tryon_clothes_fashn_v15.api.json` sửa theo mã nguồn node** (trước đó là đoán): loader có input `model`; `garment_photo_type` chỉ nhận `model`|`flat-lay`; `category` `tops`|`bottoms`|`one-pieces`; thêm `cfg`, `seed`, `keep_model_loaded`, `pose_source`, `parser_backend`. `auto` → `flat-lay` trong engines.json.
- **Lỗi thật #1 (đã vá):** `TypeError: Cannot convert a MPS Tensor to float64` ở `rope()` (`tryon_mmdit.py:35`). Bản vá `scripts/patches/fashn_mps_rope.patch` (tính bảng tần số trên CPU rồi chuyển về MPS). Chỉ cần trên Mac.
- **Lỗi thật #2 (đã sửa):** client ComfyUI timeout cứng 600 s trong khi một món mất >10 phút → thêm `timeout_s` theo engine (1800 s cho FASHN).
- **Số đo (1 mẫu, M2 Air 16 GB, 30 bước, ảnh vào 1074×1087):** tổng 10 phút 47 s/món; sampling 20.4 s/bước (dao động 12–30 s/bước, chậm hơn khi chạy việc khác song song). Không dùng được cho production (mục tiêu ≤5 s/món, D-009); chỉ để kiểm tra luồng.
- **Chất lượng (1 mẫu — áo polo CC0 dạng người mẫu, `photo_type=model`):** màu + logo áo chuyển đúng. Nhưng **mặt người thay đổi rõ so với ảnh gốc**, nền bên phải (cờ, xe trắng) bị méo/nhoè và ảnh ra 576×583 (bị thu nhỏ/cắt khung so với 1074×1087). Chưa kết luận nguyên nhân (ảnh vào vuông, bị cắt ở đùi, garment là ảnh người mẫu, `segmentation_free=true`); cần thêm mẫu và thử `segmentation_free=false`. Rubric `identity_body` (docs/07) hiện sẽ thấp.
- **Run 3 — end-to-end qua pipeline/trang test (profile `mac`, áo hoodie flat-lay CC0, `photo_type=flat_lay`):** `status=completed`, 798.8 s (13.3 phút; chậm hơn run 2 vì máy chạy việc khác song song), ảnh ra 1074×1087 (engine trả ảnh nhỏ hơn, pipeline resize lại → ảnh mềm hơn). Template đánh dấu VERIFIED (chạy được; chất lượng chưa đạt).
  - Tốt: mặt/kính/túi/tay giữ nguyên (khác hẳn run 2 với garment là ảnh người mẫu); hoạ tiết lửa chuyển sang, màu đúng.
  - **Chưa đạt F3 AC2 (giữ nguyên nền ngoài vùng đồ):** nền quanh thân bị biến dạng (vệt trắng "ma" cạnh xe, vỉa hè gợn, cờ méo gần vai); hoodie rất dài che kín quần. Đề xuất (chưa làm): composite lại pixel gốc ngoài vùng đồ (mask từ human parser/chênh lệch), như đã làm cho giày; thử `segmentation_free=false`; thử ảnh vào 3:4 toàn thân.
- Trace từng bước (`trace.json` + ảnh trung gian) và trang `scripts/serve_demo.py` đã dùng được để xem luồng này.
- Tiếp theo: GPU thuê (Windows 11 + RTX 5060 Ti 16 GB) bằng `scripts/setup_windows_gpu.ps1`; đo p50/p95 trên GPU; thêm mẫu để đánh giá identity/background; thử `segmentation_free=false`.

## 2026-12-15 — M1: dọn rủi ro trước khi bạn test ảnh thật (D-012)
- `one_piece` giờ cần toàn thân (vai+hông+gối+cổ chân) — mặc định tạm, ghi D-012 là proposed. Đổi lại bằng 1 dòng trong `config/eligibility_rules.json` nếu bạn không muốn.
- "Có người" dùng `PersonPose.top_body_score(k=8)` (config `person_score_top_k`) thay vì TB 17 điểm → ảnh chỉ thân dưới/thân trên không bị `NO_PERSON` vì các điểm ngoài khung. Test đơn vị ở `tests/test_person_score.py`. **Chưa kiểm chứng với rtmlib trên ảnh thân dưới thật** (YOLOX vẫn có thể không phát hiện người nếu không có thân trên).
- rtmlib không còn in `load ...` ra stdout (chuyển sang stderr) → `check_image.py | python -m json.tool` chạy được.
- Thêm `scripts/debug_pose.py --person <ảnh>`: vẽ keypoints ra `runs/debug/<tên>_keypoints.png`, in điểm cổ chân/bàn chân (đối chiếu index 17–22, D-004) và kết quả gate cho 7 kiểu yêu cầu (chỉ áo, quần dài/ngắn, áo+quần, đầm, giày, trọn bộ). Không cần ảnh sản phẩm.
- Test: 36/36 xanh; 23 ca gate (thêm `one_piece_knees_blocked`, `one_piece_upper_blocked`). Chạy thật trên `ảnh test 1.jpg`: áo PASS, mọi tổ hợp có quần/đầm/giày đều bị chặn.
- Việc bạn làm tiếp: chạy `python scripts/debug_pose.py --person data/<ảnh>.jpg` với (a) ảnh nửa trên, (b) ảnh hông→chân, (c) ảnh toàn thân có giày; gửi lại kết quả/ảnh keypoints để tôi chốt D-004 và tune ngưỡng.

## 2026-12-15 — M1: sửa luồng yêu cầu ảnh theo món (D-011)
- Luồng mới: chỉ áo → vai+hông; chỉ quần → hông+gối+cổ chân (dài/ngắn đều cần); áo+quần → toàn thân. Sửa trong `config/eligibility_rules.json` (bottom bỏ `required_if_long`), không hard-code.
- `von_core/regions.py`: thêm `_drop_inconsistent_legs` (hông<gối<cổ chân, cấu hình `keypoints.consistency`) — sửa false-pass quần ngắn ở `ảnh test 1.jpg`. Thông báo `MISSING_KNEES`/`MISSING_ANKLES` viết lại (mã giữ nguyên).
- Test: 32/32 xanh (trước 25). Fixture: thay `knees_shorts_ok` bằng `knees_shorts_blocked` (hành vi cũ "quần ngắn chỉ cần gối" đã bỏ có chủ đích), thêm 7 ca (21 ca tổng) + 2 pose fixture hư cấu (`lower_body_only`, `legs_guessed_out_of_frame`). Đã kiểm tra mutation: tắt consistency thì `bottom_legs_guessed_blocked` fail.
- Ảnh thật `ảnh test 1.jpg` (rtmlib): áo → pass; quần dài/ngắn → chặn `MISSING_KNEES`+`MISSING_ANKLES`; áo+quần → chặn; giày → chặn. Đúng như luồng mong muốn.
- **Rủi ro chưa kiểm chứng:** ảnh chỉ thân dưới (hông→chân). Fixture pass nhưng chưa thử với rtmlib thật: (1) YOLOX có thể không phát hiện người khi không có đầu/thân trên; (2) `_pick_person` dùng điểm TB của 17 điểm thân (`min_person_mean_score` 0.25) — ảnh thân dưới chỉ có ~6 điểm cao nên có thể bị coi là `NO_PERSON`. Cần 1–2 ảnh thật hông→chân để đo trước khi tin luồng "chỉ quần".
- Chưa đổi: `one_piece`. Hỏi bạn: đầm/jumpsuit có cũng yêu cầu toàn thân không?

## 2026-12-15 — M1 bước 1: rtmlib thật trên `data/ảnh test 1.jpg` (1074×1087, đầu → đùi, 1 người)
- rtmlib 0.0.16 `Wholebody(mode=balanced)` tải về `~/.cache/rtmlib` (yolox_m 90 MB + rtmw-dw-x-l 203 MB), load 42 s (gồm tải). Suy luận 353 / 325 ms (2 lần, CPU Mac, 1 mẫu — chưa phải benchmark). Output đúng `(133,2)` + `(133,)`, điểm trong [0.16, 1.0].
- **D-004 — xác minh một phần.** Index thân 0–16 khớp COCO: mũi/mắt/tai, vai 5–6, khuỷu 7–8, cổ tay 9–10 (đúng chỗ ngón cái), hông 11–12 đều đúng vị trí; trái/phải theo người trong ảnh (l_shoulder ở bên phải ảnh). **Index bàn chân 17–22 CHƯA xác minh**: ảnh không có chân nên các điểm này điểm thấp (0.16–0.38) và toạ độ vô nghĩa (vd. `l_big_toe` nằm giữa thân). Cần ảnh toàn thân có giày.
- Gate thật (`--pose rtmlib`, 350 ms tổng, trong đó pose 329 ms): top → `pass` ✔; bottom dài → `retake_person` `MISSING_ANKLES` ✔; giày → `MISSING_ANKLES` + `MISSING_FEET` ✔.
- **Lỗi gate (false pass):** bottom ngắn → `pass`, nhưng ảnh dừng ở giữa đùi, đầu gối không có trong ảnh. rtmlib vẫn "đoán" 2 đầu gối với điểm 0.73–0.76 ở y≈1070/1087 (sát mép dưới, cách mép 1.7% > `border_margin_ratio` 0.012), và đặt cổ chân (y≈1002–1032, điểm 0.34–0.36) *phía trên* đầu gối — vô lý về giải phẫu. Đề xuất (chưa làm, cần bạn đồng ý; ghi D-005): (a) kiểm tra thứ tự dọc hông < gối < cổ chân, sai thì coi điểm không đáng tin; (b) tăng `border_margin_ratio` cho mép dưới hoặc yêu cầu margin theo kích thước thân; (c) xác nhận bằng ảnh có nhãn.
- Rủi ro F1 AC5 (gate ≤ 300 ms): pose một mình ~330 ms với mode `balanced`. Cần đo p50 chuẩn bằng `benchmark.py` và thử mode `lightweight`/`performance`.
- Lưu ý: rtmlib in dòng `load ...` ra stdout nên `check_image.py | json` bị lỗi parse — cần chuyển log sang stderr hoặc chặn khi dùng pipe.
- Tiếp theo: (1) thêm ảnh toàn thân có giày để xác minh 17–22; (2) quyết định hướng sửa false-pass đầu gối; (3) gom dần ≥40 ảnh có nhãn.

## 2026-12-15 — M0 hoàn thành (Mac)
- Xác nhận D-002, D-003, D-009, D-010 → accepted (docs/DECISIONS.md). D-001, D-004–D-008 vẫn proposed.
- Môi trường: `.venv` bằng Python 3.11.18 (Homebrew; python3 hệ thống là 3.9.6 < 3.10 yêu cầu). Cài đủ requirements.txt: rtmlib 0.0.16, onnxruntime 1.32.0, numpy 2.4.6, opencv 5.1.0.95, jsonschema 4.26.0.
- `pytest`: 25/25 xanh (3.5 s).
- `run_tryon.py --profile mock --pose fixture:fixtures/pose/full_body_front.json`: status `completed`, có `result.png` (1024×768, cùng kích thước ảnh gốc), `stage0_top.png`, `result.json` hợp lệ theo `tryon_result.schema.json`. Gate 13.6 ms, tổng 69 ms (mock, ảnh tổng hợp, chỉ để kiểm tra pipeline — không phải số đo hiệu năng).
- `data/` chưa có ảnh thật → dùng ảnh tổng hợp hư cấu `data/synthetic/{person,top}.png` (git-ignored) sinh theo `tests/conftest.py`.
- Quan sát: với fixture `full_body_front`, thử giày ra cảnh báo `FEET_TOO_SMALL` (foot_length 39.05 px < ngưỡng 40) — chỉ là `warn`, không chặn. Ngưỡng 40 px chưa đo trên ảnh thật, xem lại ở M1 (D-005).
- Chưa verify: layout keypoints rtmlib (M1), template FASHN/Qwen (M2/M4), ngưỡng gate trên ảnh thật (M1).
- Tiếp theo (M1, bước 1): chạy rtmlib thật (`--pose rtmlib`) trên 1–2 ảnh thật của bạn để tải model ONNX, in 133 keypoints và đối chiếu index bàn chân 17–22 / thân với `von_core/keypoints.py` (D-004). Chưa cần bộ 40 ảnh có nhãn cho bước này.

## 2026-12-15 — Khởi tạo (v0.1.0)
- Đã có: `von_core` (gate, pose backends, regions, compose, ComfyUI client, engines, pipeline), custom nodes ComfyUI-VON, template workflow DRAFT, 9 pose fixtures + 14 gate cases (fictional), 25 test pytest xanh, CLI `check_image.py`, `run_tryon.py`, `benchmark.py`.
- Chưa verify: template FASHN & Qwen (M2/M4), layout keypoints rtmlib (M1), ngưỡng gate trên ảnh thật (M1).
- Tiếp theo: M0 trên máy bạn → M1.

| Ngày | Profile | Máy/GPU | Bước | Gate p50 | E2E p50/p95 (ms) | Fidelity TB | Ghi chú |
|---|---|---|---|---|---|---|---|
| 2026-12-15 | gpu_clothes (trước tối ưu) | RTX 5060 Ti 16 GB | 30 | ~380–610 | 39 400 (n=1) | — | 1 cặp ảnh, không phải benchmark.py |
| 2026-12-15 | gpu_clothes_fast (D-013) | RTX 5060 Ti 16 GB | 8 (CFG 2 đầu) | ~290–320 | 5 130 / 5 340 (n=2) | — | E2E run_tryon, 2 áo khác nhau |
| 2026-12-15 | gpu_clothes_fast_nocfg | RTX 5060 Ti 16 GB | 12 (không CFG) | ~275–280 | 5 850 / 5 930 (n=2) | — | E2E run_tryon, 2 áo khác nhau |
