# Milestone · NHOM313 · Day 16 · Đề A

> File này giải thích **từng mốc làm gì, vì sao, làm thế nào và khi nào coi là xong**.
> Ai làm việc gì (dạng checklist ngắn): [PHAN_CONG.md](PHAN_CONG.md) · Protocol & quyết định kỹ thuật: [PLAN.md](PLAN.md)

---

## Bức tranh 30 giây

Nhóm cần chứng minh: *"Không nhìn đáp án, cách của nhóm vẫn lọc ra được nhiều ảnh có **người nhỏ bị detector bỏ sót** hơn là bốc ngẫu nhiên."*

```
 M1 Khởi động ─► M2 Dữ liệu & dự đoán ─► M3 Chốt phương pháp (trên DEV)
                                                   │
 M6 Nộp bài ◄─ M5 Kết quả & hình ◄─ M4 Khóa danh sách ─► rồi mới Kiểm chứng (trên POOL)
```

| Mốc | Tên | Hạn | Câu hỏi mốc này trả lời |
|---|---|---|---|
| **M1** | Khởi động | H+1h | Mọi người đã hiểu đề, có môi trường và dữ liệu chưa? |
| **M2** | Dữ liệu & dự đoán | H+3h | Đã có dev/pool, manifest và kết quả detector cho mọi ảnh chưa? |
| **M3** | Chốt phương pháp trên DEV | H+4.5h | Cách chọn ảnh nào tốt nhất? (thử trên dev, chưa đụng pool) |
| **M4** | Khóa danh sách → Kiểm chứng | H+5.5h | Hai danh sách 50 ảnh trúng bao nhiêu ảnh lỗi? |
| **M5** | Kết quả & minh họa | H+6.5h | Kết quả nói lên điều gì? Ca nào sai, vì sao? |
| **M6** | Nộp bài | H+7.5h | Bài nộp đúng định dạng, chạy lại được, người chấm xem được? |

> "H" = giờ nhóm bắt đầu làm. Ví dụ bắt đầu 8:00 thì M2 hạn 11:00.

### Từ điển nhanh (dùng xuyên suốt)

| Từ | Nghĩa |
|---|---|
| **dev** | 300 ảnh để nhóm **thử nghiệm thoải mái**, được xem nhãn. |
| **pool** | 1000 ảnh để **thi thật**. Chỉ được xem nhãn **sau** khi khóa danh sách. |
| **GT** (ground truth) | Nhãn gốc của COCO – "đáp án". |
| **Người nhỏ** | Người trong GT có khung cao < 32 px (bỏ qua `iscrowd=1`). |
| **Bỏ sót** | Người nhỏ đó không được detector phát hiện với conf ≥ 0.30 và IoU ≥ 0.50. |
| **Ảnh lỗi** | Ảnh có ≥ 1 người nhỏ bị bỏ sót → `verified=true`. |
| **Baseline** | Bốc ngẫu nhiên 50 ảnh từ pool (seed 16). |
| **Proposed** | Cách chọn 50 ảnh của nhóm (P1/P2/P3/kết hợp). |
| **Cache** | File lưu sẵn kết quả detector để không phải chạy lại mô hình. |

### Định dạng file trung gian (cả nhóm dùng chung — **không tự ý đổi**)

| File | Ai tạo | Nội dung |
|---|---|---|
| `outputs/splits.csv` | Nhất | `sample_id,coco_id,file_name,role` — vd `img-397133,397133,000000397133.jpg,pool` |
| `outputs/preds_plain.json` | Hùng | `{"img-397133": [[x1,y1,x2,y2,conf], ...], ...}` — chỉ lớp person, conf ≥ 0.05, tọa độ pixel ảnh gốc |
| `outputs/preds_sahi.json` | Hùng | Cùng định dạng, kết quả SAHI |
| `outputs/dev_results.csv` | Lộc | `method,k,hits,precision` — kết quả thử trên dev |
| `outputs/locked_lists.csv` | Lộc | `method,rank,sample_id,score` — **không có cột verified** |
| `A/evidence/selected.csv` | Thắng | `method,rank,sample_id,verified,reference` (định dạng của đề) |

`sample_id` luôn có dạng `img-<coco_id>` để mọi bảng nối được với nhau.

---

## M1 · Khởi động · hạn H+1h

### 🎯 Mục tiêu
Cả nhóm **hiểu giống nhau** về đề và định nghĩa, có môi trường chạy được, dữ liệu bắt đầu tải. Sai ở đây (vd mỗi người hiểu "người nhỏ" một kiểu) sẽ phải làm lại mọi thứ phía sau.

### 📥 Cần có trước
Không có gì. Repo đã có sẵn: [PLAN.md](PLAN.md), [personal_guide.md](personal_guide.md), [check.py](check.py).

### 👤 Việc từng người

**👥 Cả nhóm (15 phút, họp nhanh)**
- Lộc trình bày 5 phút: đề A là gì, đọc [PLAN.md](PLAN.md) mục 0 cùng nhau.
- Thống nhất 5 con số: **32 px · conf 0.30 · IoU 0.50 · K = 50 · seed 16**. Ai có ý kiến khác thì nói **ngay bây giờ**.
- Mỗi người clone repo, tạo nhánh của mình: `git checkout -b <ten>-<viec>`.

**🖥️ Hùng – dựng môi trường**
- Tạo Colab (khuyên dùng GPU T4) hoặc venv Python 3.11.
- `pip install ultralytics pycocotools sahi pandas matplotlib tqdm` → `pip freeze > requirements.txt`.
- Tạo `src/config.py` chứa mọi hằng số, ví dụ:
  ```python
  SEED = 16
  K = 50
  N_DEV, N_POOL = 300, 1000
  SMALL_H = 32          # px
  CONF_OP = 0.30        # ngưỡng hoạt động
  CONF_LOW = 0.05       # ngưỡng thấp để lấy "near-miss"
  IOU_MATCH = 0.50
  MODEL = "yolov8n.pt"
  ```
- Thử `from ultralytics import YOLO; YOLO("yolov8n.pt").predict("https://ultralytics.com/images/bus.jpg")` chạy được.

**📦 Nhất – tải dữ liệu**
- Tải về Drive chung: `val2017.zip` (~1 GB) và `annotations_trainval2017.zip` từ https://cocodataset.org/#download.
- Giải nén, kiểm có thư mục `val2017/` (5000 ảnh) và file `annotations/instances_val2017.json`, `instances_train2017.json`.
- **Chưa** cần tải `train2017` (18 GB) — ảnh dev sẽ tải lẻ ở M2.

**👑 Lộc – nền tảng phương pháp**
- Đọc lướt: COCO paper (mục định nghĩa small/medium/large) và SAHI paper (ý tưởng chia ô ảnh).
- Viết `src/utils.py`:
  - `iou(a, b)` với box `[x1,y1,x2,y2]`.
  - `match(gt_boxes, pred_boxes)` so khớp tham lam: sắp dự đoán theo conf giảm dần, mỗi dự đoán khớp với GT chưa khớp có IoU lớn nhất ≥ 0.5.
- Viết 3 test tay: hai box trùng khít (IoU = 1), không chạm (IoU = 0), lệch nửa (IoU ≈ 0.33).

**🔍 Thắng – khung báo cáo**
- Đọc kỹ [A/README.md](A/README.md), đặc biệt phần "Khung báo cáo nộp bài".
- Dưới mỗi mục `### ...`, viết gạch đầu dòng những gì sẽ điền và ai cung cấp số liệu.
- Tạo sẵn bảng kết quả rỗng:
  | Cách | Ảnh lỗi / K | Tỷ lệ |
  |---|---|---|
  | Baseline (ngẫu nhiên) | ? / 50 | ? |
  | Proposed (…) | ? / 50 | ? |
  | Chênh lệch | | ? điểm % |

### 📤 Đầu ra
`src/config.py`, `requirements.txt`, `src/utils.py` (+ test), dữ liệu COCO val trên Drive, dàn ý báo cáo trong `A/README.md`.

### ✅ Coi là xong khi
- [ ] `python -c "import ultralytics, pycocotools, sahi"` không lỗi.
- [ ] Test của `utils.py` chạy qua cả 3 ca.
- [ ] Drive có `val2017/` + annotations.
- [ ] Mọi người trả lời được: "Ảnh thế nào thì `verified=true`?"

### ⚠️ Bẫy thường gặp
- Dùng Python 3.14 trên máy → nhiều thư viện chưa hỗ trợ. Dùng 3.11/3.12 hoặc Colab.
- Box COCO là `[x, y, w, h]`, **không phải** `[x1, y1, x2, y2]` → phải đổi `x2 = x + w`, `y2 = y + h`.

---

## M2 · Dữ liệu & dự đoán · hạn H+3h

### 🎯 Mục tiêu
Có **danh sách dev/pool cố định**, **manifest** ghi rõ nguồn và quyền từng ảnh, và **cache kết quả detector** cho cả 1300 ảnh. Sau mốc này không ai phải chạy lại YOLO nữa.

### 📥 Cần có trước
M1 xong: môi trường, dữ liệu val, `config.py`.

### 👤 Việc từng người

**📦 Nhất – chia tập & manifest** (làm **đầu tiên**, Hùng đang chờ)
1. `src/01_prepare_data.py`:
   - **dev**: từ `instances_train2017.json`, lấy các ảnh có ≥ 1 người, `random.Random(16).sample(..., 300)`; tải từng ảnh qua trường `coco_url`.
   - **pool**: lấy 1000 ảnh ngẫu nhiên (seed 16) từ **toàn bộ** val2017, **không lọc theo nhãn** (lọc theo nhãn = nhìn đáp án).
   - Ghi `outputs/splits.csv` → **đẩy lên Drive ngay** để Hùng chạy.
2. Sinh `A/data_manifest.csv`, mỗi ảnh một dòng:
   - `source_name=COCO`, `source_url=https://cocodataset.org`, `source_version=train2017|val2017`, `source_item_id=<coco_id>`.
   - `license_ref` lấy từ trường `license` của ảnh → tra bảng `licenses` trong file JSON (vd `CC-BY-2.0`).
   - `rights_status=allowed`, `approved_use=lab`; `share_allowed=no` nếu giấy phép có **ND**, còn lại `yes`.
   - `checksum=sha256:<hash file>`, `role=dev|pool`, `group_id=img-<coco_id>` (mỗi ảnh COCO là một cảnh độc lập).
3. Chạy `python check.py A` → không còn cảnh báo về manifest.

**🖥️ Hùng – chạy detector & tạo cache**
1. `src/02_run_detector.py` đọc `outputs/splits.csv`:
   - **Chạy thường**: `model.predict(path, conf=0.05, classes=[0], imgsz=640)` → lưu `preds_plain.json`.
   - **Chạy SAHI**: `get_sliced_prediction(..., slice_height=320, slice_width=320, overlap_height_ratio=0.2, overlap_width_ratio=0.2)`, confidence 0.05 → lưu `preds_sahi.json`.
2. Đúng **định dạng chung** ở đầu file (tọa độ pixel ảnh gốc, chỉ person).
3. **Gỡ nghẽn**: chạy dev trước, đẩy cache dev lên Drive cho Lộc, rồi mới chạy pool.
4. Ghi lại: thời gian chạy, GPU, phiên bản ultralytics (cho mục "Cài đặt và chạy lại").

**👑 Lộc – hàm chấm lỗi & hàm điểm**
1. `is_failure(gt_people, preds) -> bool`: lọc GT người nhỏ (cao < 32, `iscrowd=0`), lọc dự đoán conf ≥ 0.30, dùng `match()`; còn người nhỏ chưa khớp → `True`.
2. Hàm điểm (**không được dùng GT**):
   - `score_p1(preds_plain)`: đếm box cao < 32 có 0.05 ≤ conf < 0.30.
   - `score_p2(preds_plain, preds_sahi)`: đếm box SAHI cao < 32, conf ≥ 0.30, mà IoU < 0.5 với mọi box thường conf ≥ 0.30.
3. Test bằng dữ liệu giả (vài box tự đặt) trong lúc chờ cache.

**🔍 Thắng – script kiểm chứng**
1. `src/04_verify.py`: đọc `locked_lists.csv` + GT + `preds_plain.json` → gọi `is_failure()` → ghi `A/evidence/selected.csv` với `reference=A/README.md#doi-chung-va-ket-qua`.
2. Tự đảm bảo: một ảnh nằm ở cả hai danh sách có cùng `verified`.
3. Test với một `locked_lists.csv` giả 4 dòng.

### 📤 Đầu ra
`outputs/splits.csv`, `A/data_manifest.csv` (1300 dòng), `outputs/preds_plain.json`, `outputs/preds_sahi.json`, `is_failure()` + `score_p1/p2()`, `04_verify.py`.

### ✅ Coi là xong khi
- [ ] `splits.csv` có đúng 300 dev + 1000 pool, không trùng id.
- [ ] `python check.py A` không cảnh báo phần manifest.
- [ ] Hai file cache có đủ 1300 key.
- [ ] Lộc chạy `is_failure()` trên 5 ảnh dev và **mở ảnh ra xem**, kết quả hợp lý.

### ⚠️ Bẫy thường gặp
- Pool bị lọc "chỉ ảnh có người" → vi phạm quy tắc "không nhìn nhãn". Pool phải lấy ngẫu nhiên từ toàn bộ val2017.
- SAHI trả tọa độ theo ảnh gốc, nhưng nếu tự resize ảnh trước khi chạy thì phải đổi về lại.
- Mỗi người tự đặt `sample_id` một kiểu → bảng không nối được. Luôn dùng `img-<coco_id>`.

---

## M3 · Chốt phương pháp trên DEV · hạn H+4.5h

### 🎯 Mục tiêu
Thử các ý tưởng **chỉ trên dev** (được xem đáp án), chọn ra **một** cách tốt nhất làm proposed. Đây là "vòng luyện tập" — làm thoải mái, nhưng tuyệt đối **không** đụng vào nhãn pool.

### 📥 Cần có trước
Cache dev của Hùng, `is_failure()` và hàm điểm của Lộc.

### 👤 Việc từng người

**👑 Lộc – thí nghiệm**
1. Tính tỷ lệ ảnh lỗi thật trên dev (vd 45/300 = 15%) — đây là mức mà "bốc ngẫu nhiên" sẽ đạt trung bình.
2. Với mỗi cách P1, P2, (P3), P1+P2: xếp hạng 300 ảnh dev theo điểm, lấy top K = 10/20/50, đếm số ảnh lỗi.
3. Ghi `outputs/dev_results.csv`, ví dụ:
   ```csv
   method,k,hits,precision
   random,50,8,0.16
   P1,50,21,0.42
   P2,50,26,0.52
   P1+P2,50,28,0.56
   ```
4. Chọn proposed = cách có precision@50 cao nhất trên dev (nếu sát nhau, chọn cách đơn giản hơn). Nhắn nhóm kết quả + lý do.

**🖥️ Hùng – hỗ trợ**
- (Tùy chọn, nếu Lộc muốn thử P3) tính embedding CLIP cho dev + pool → `outputs/clip.npy`.
- Hỗ trợ Lộc chạy nếu máy Lộc chậm.

**📦 Nhất – điền protocol**
Điền đầy đủ [A/submission.json](A/submission.json):
```json
"group_id": "NHOM313",
"protocol": {
  "pool": "coco-val2017-1000-seed16",
  "evaluation_unit": "image",
  "baseline": { "name": "Chọn ngẫu nhiên", "seed": 16 },
  "proposed": { "name": "<tên cách Lộc chốt>", "seed": null },
  "split_rule": "dev = 300 ảnh train2017, pool = 1000 ảnh val2017; hai tập khác nguồn nên không trùng ảnh/cảnh.",
  "verification_rule": "Sau khi khóa danh sách, đối chiếu nhãn COCO với dự đoán YOLOv8n (ultralytics x.y.z), conf 0,30, IoU 0,50.",
  "k": 50,
  "target_failure": "Ảnh có ít nhất một người (iscrowd=0) cao dưới 32 px mà detector bỏ sót."
}
```
Giữ `status` = `draft` đến M6. Viết nháp mục báo cáo "Dữ liệu và quyền sử dụng".

**🔍 Thắng – review chéo**
- Đọc `utils.py` và `is_failure()` của Lộc, soát: đổi `xywh → xyxy` đúng chưa? bỏ `iscrowd` chưa? lọc conf ≥ 0.30 chưa?
- Tự chọn 5 ảnh dev, **vẽ box ra xem bằng mắt**, đối chiếu với kết quả `is_failure()`.

### 📤 Đầu ra
`outputs/dev_results.csv`, tên proposed đã chốt, `submission.json` đủ trường, review đã xong.

### ✅ Coi là xong khi
- [ ] Cả nhóm đồng ý tên proposed (nhắn "OK" trong nhóm).
- [ ] `submission.json` không còn trường trống (trừ `status`).
- [ ] Thắng xác nhận 5/5 ảnh dev kiểm tay khớp với `is_failure()`.

### ⚠️ Bẫy thường gặp
- "Thử nhanh trên pool xem sao" → **cấm**. Kết quả sẽ không còn giá trị.
- Tinh chỉnh quá nhiều trên dev (thử 20 ngưỡng khác nhau) → dễ "học thuộc" dev. Giữ ≤ 4–5 biến thể.
- Tỷ lệ lỗi trên dev < 5% → báo Lộc ngay; có thể tăng pool lên 2000 ảnh (quyết **trước** M4, ghi vào [PLAN.md](PLAN.md) mục 5).

---

## M4 · Khóa danh sách → Kiểm chứng · hạn H+5.5h

### 🎯 Mục tiêu
Chạy "thi thật" trên pool: tạo 2 danh sách, **khóa bằng commit git**, rồi mới mở đáp án để chấm. Commit khóa là **bằng chứng** nhóm không gian lận.

### 📥 Cần có trước
M3 xong: proposed đã chốt, cache pool có đủ.

### 👤 Việc từng người (theo **đúng thứ tự**)

**① Lộc – tạo & khóa danh sách**
1. `src/03_score_and_select.py`:
   - Baseline: `random.Random(16).sample(pool_ids, 50)`.
   - Proposed: chấm điểm 1000 ảnh pool bằng cách đã chốt, lấy top 50 (hòa điểm → ưu tiên `coco_id` nhỏ hơn để tất định).
   - Kèm các ứng viên phụ (P1, P2…) cho bảng phụ, mỗi cách 100 ảnh để vẽ đường cong theo K.
2. Ghi `outputs/locked_lists.csv` (**không có cột verified**), copy vào `A/evidence/locked_lists.csv` để đưa lên git.
3. Commit + push:
   ```bash
   git add A/evidence/locked_lists.csv
   git commit -m "KHOA DANH SACH: baseline + proposed tren pool (chua xem nhan)"
   git push
   ```
4. Nhắn nhóm mã commit (vd `a1b2c3d`). Từ giờ **không ai sửa file này**.

**② Thắng – kiểm chứng** (chỉ sau khi có commit ①)
1. Chạy `04_verify.py` → `A/evidence/selected.csv` (100 dòng: 50 baseline + 50 proposed).
2. Chạy `python check.py A` → in ra `baseline: a/50`, `proposed: b/50`, không cảnh báo.
3. Báo nhóm con số chính.

**Song song – Hùng**
- Bắt đầu `notebooks/demo.ipynb`: lấy ~10 ảnh, chạy lại toàn bộ chuỗi (detector → điểm → is_failure) trong < 2 phút.

**Song song – Nhất**
- Mở ~10 ảnh trong danh sách proposed, xem bằng mắt: có ca GT sai không (người trong poster, tượng được gán nhãn người; người thật không có nhãn)? Ghi chú `sample_id` + mô tả → gửi Lộc.

### 📤 Đầu ra
Commit "KHOA DANH SACH", `A/evidence/locked_lists.csv`, `A/evidence/selected.csv`, con số chính `a/50` vs `b/50`.

### ✅ Coi là xong khi
- [ ] Trên GitHub thấy commit khóa có **thời điểm sớm hơn** commit chứa `selected.csv`.
- [ ] `selected.csv` có rank 1..50 cho mỗi method, mọi `sample_id` có trong manifest với `role=pool`.
- [ ] `python check.py A` không cảnh báo.

### ⚠️ Bẫy thường gặp
- Verify xong thấy kết quả xấu → muốn đổi phương pháp rồi chạy lại. **Không được.** Kết quả xấu vẫn nộp, giải thích trong phân tích lỗi. (Muốn thử thêm thì ghi là "thử nghiệm sau khóa", tách riêng.)
- Quên copy `locked_lists.csv` vào thư mục được git theo dõi (`outputs/` bị gitignore).

---

## M5 · Kết quả & minh họa · hạn H+6.5h

### 🎯 Mục tiêu
Biến con số thành **câu chuyện**: kết quả chính, so sánh các ý tưởng, hình ảnh minh họa, và **ít nhất một ca sai** được giải thích.

### 📥 Cần có trước
`selected.csv` từ M4.

### 👤 Việc từng người

**🔍 Thắng – bảng & biểu đồ** (`src/05_report.py`)
- Bảng chính (ghi đủ tử/mẫu):
  | Cách | Ảnh lỗi / K | Tỷ lệ |
  |---|---|---|
  | Baseline | 9/50 | 18% |
  | Proposed | 27/50 | 54% |
  | **Chênh lệch** | | **+36 điểm %** |
  *(số minh họa)*
- Bảng phụ: P1, P2, P1+P2 trên pool (ghi rõ là "thử thách bổ sung").
- Đường cong: trục x = K (10, 20, 50, 100), trục y = tỷ lệ ảnh lỗi, mỗi cách một đường → `A/evidence/figures/curve_k.png`.
- Nếu baseline = 0/50 → chỉ báo chênh lệch, **không** báo "gấp bao nhiêu lần".

**👑 Lộc – phân tích lỗi & nghiên cứu**
- Chọn ≥ 1 ảnh proposed chọn **sai** (`verified=false`), giải thích: vì sao điểm cao? (vd: đám đông xa không được gán nhãn từng người, tượng/poster, bóng người)
- Chọn ≥ 1 ảnh baseline/proposed bỏ lỡ (nếu có) và nêu giới hạn.
- Viết mục "Vấn đề và nghiên cứu": phạm vi, giả thuyết, ≥ 1 tài liệu (COCO, SAHI), lý do chọn cách.
- Viết mục "Phân tích lỗi và bước tiếp theo".

**📦 Nhất – ảnh minh họa**
- Vẽ ≥ 3 ảnh vào `A/evidence/figures/`: GT xanh lá, dự đoán đỏ, người nhỏ bị sót khoanh vàng.
- Gồm: 1 ca proposed đúng, 1 ca proposed sai, 1 ca tùy chọn.
- **Chỉ dùng ảnh `share_allowed=yes`**; dưới mỗi ảnh ghi: tác giả Flickr + giấy phép + link.

**🖥️ Hùng – demo**
- Hoàn thiện `demo.ipynb`: một ô bấm chạy là ra kết quả cho ~10 ảnh trong < 2 phút.
- Viết mục "Cài đặt và chạy lại": phiên bản Python/thư viện, thứ tự chạy `01 → 05`, lệnh demo.

### 📤 Đầu ra
Bảng chính + phụ, `curve_k.png`, ≥ 3 ảnh minh họa, nháp 4 mục báo cáo, demo chạy được.

### ✅ Coi là xong khi
- [ ] Mọi tỷ lệ trong bảng có tử số / mẫu số.
- [ ] Có ≥ 3 ảnh, mỗi ảnh ghi nguồn + giấy phép.
- [ ] Có ≥ 1 ca sai được giải thích cụ thể bằng `sample_id`.
- [ ] Demo chạy lại được trên máy người khác.

### ⚠️ Bẫy thường gặp
- Chỉ khoe ca đúng → mất điểm phần phân tích lỗi.
- Dùng ảnh ND/không rõ quyền làm minh họa.
- Số trong báo cáo lệch với số `check.py` in ra.

---

## M6 · Nộp bài · hạn H+7.5h

### 🎯 Mục tiêu
Bài nộp **đúng định dạng, đầy đủ, chạy lại được, người chấm mở được**.

### 📥 Cần có trước
Mọi đầu ra của M5.

### 👤 Việc từng người

**🔍 Thắng – ráp báo cáo**
- Gộp 6 mục vào cuối [A/README.md](A/README.md), thay hết các đoạn `[...]`.
- Mục "Demo và đóng góp": bảng 4 thành viên + việc đã làm + bước đã demo.
- Đối chiếu **từng con số** trong báo cáo với output `check.py A` và `05_report.py`.

**📦 Nhất – chốt định dạng**
- `submission.json`: `group_id=NHOM313`, `status=completed` (hoặc `partial` nếu thiếu, kèm giải thích).
- Chạy `python check.py A` lần cuối → phải ra "Không phát hiện lỗi định dạng ✔".
- Kiểm CSV lưu UTF-8, tên file/cột giữ nguyên như mẫu.

**🖥️ Hùng – kiểm chạy lại**
- Clone repo vào thư mục mới (hoặc Colab mới), làm theo mục "Cài đặt và chạy lại" → demo phải chạy.
- Mở repo ở chế độ ẩn danh / nhờ người ngoài nhóm → xác nhận người chấm xem được.

**👑 Lộc – duyệt & nộp**
- Merge mọi nhánh vào `main`, đọc lại toàn bộ báo cáo lần cuối.
- Tập dượt demo 3 phút: chạy demo + giải thích 1 ca sai.
- **Gửi link repo** theo kênh Lab Coach quy định.

**👥 Cả nhóm**
- Review chéo báo cáo 15 phút (mỗi người đọc phần của người khác).

### 📤 Đầu ra
Repo `main` hoàn chỉnh trên GitHub, link đã gửi.

### ✅ Checklist cuối (đánh hết mới gửi)
- [ ] `A/submission.json` đủ trường, `status=completed`.
- [ ] `A/data_manifest.csv` có mọi ảnh dùng trong evidence.
- [ ] `A/evidence/selected.csv` 100 dòng; `locked_lists.csv` có commit khóa trước.
- [ ] `python check.py A` sạch.
- [ ] Báo cáo đủ 6 mục, ≥ 1 tài liệu, ≥ 3 ảnh, ≥ 1 ca sai, bảng đóng góp.
- [ ] `requirements.txt` + lệnh chạy lại + demo chạy được từ repo sạch.
- [ ] Người chấm mở được repo.

---

## Phụ thuộc & cách gỡ nghẽn

| Ai chờ ai | Chờ gì | Mốc | Cách gỡ nếu chậm |
|---|---|---|---|
| Hùng chờ Nhất | `splits.csv` | M2 | Nhất đẩy `splits.csv` trước, manifest làm sau |
| Lộc chờ Hùng | Cache dự đoán dev | M2→M3 | Hùng chạy & đẩy cache dev trước pool |
| Thắng chờ Lộc | Commit khóa danh sách | M4 | **Không gỡ – bắt buộc chờ** |
| Nhất chờ Thắng | `selected.csv` để chọn ảnh minh họa | M5 | Chuẩn bị code vẽ trên ảnh dev trước |
| Lộc chờ cả nhóm | Mọi phần báo cáo | M6 | Mỗi người push phần mình **trước H+7h** |

**Trễ mốc thì sao?** Người trễ báo trưởng nhóm (Lộc) ngay khi thấy không kịp. Ưu tiên cắt theo thứ tự: P3 (CLIP) → đường cong theo K → bảng phụ. **Không bao giờ cắt**: khóa danh sách trước khi verify, ca sai, quyền dữ liệu.
