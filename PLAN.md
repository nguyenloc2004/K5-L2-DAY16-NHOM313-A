# Kế hoạch · Day 16 · Đề A: Tìm ảnh có người nhỏ bị detector bỏ sót

> Mục tiêu: chọn ra K ảnh từ một kho chưa xem nhãn sao cho **nhiều ảnh nhất có người nhỏ bị bỏ sót**,
> và chứng minh cách của nhóm tốt hơn chọn ngẫu nhiên bằng số liệu kiểm chứng được.
> Tài liệu nền: [personal_guide.md](personal_guide.md) · Đề gốc: [A/README.md](A/README.md)

---

## 0. Các quyết định đã chốt (protocol v1)

Những điểm này phải **cố định trước khi đụng tới nhãn của pool**. Muốn đổi thì đổi phiên bản protocol và ghi lại lý do.

| Hạng mục | Giá trị |
|---|---|
| Dữ liệu | COCO 2017: ảnh `train2017` (cho dev) + `val2017` (cho pool), nhãn `instances_*.json` |
| `dev` | 300 ảnh ngẫu nhiên từ `train2017` có ≥ 1 người (seed 16). Dùng tự do để nghĩ và tinh chỉnh |
| `pool` | 1000 ảnh ngẫu nhiên từ `val2017` (seed 16), **không lọc theo nhãn** |
| Detector | Ultralytics YOLOv8n (`yolov8n.pt`), kích thước ảnh 640, chỉ lớp `person` |
| Người nhỏ | Box người trong nhãn gốc cao < 32 px, `iscrowd=0` |
| Bỏ sót | Không có dự đoán `person` nào có conf ≥ **0.30** và IoU ≥ **0.50** với box đó (so khớp tham lam, mỗi dự đoán chỉ khớp một box GT) |
| Ảnh lỗi (`verified=true`) | Có ≥ 1 người nhỏ bị bỏ sót |
| K | **50** ảnh mỗi cách (phụ: K = 10, 20, 100 để vẽ đường cong) |
| Baseline | `random.sample(pool, 50)`, `seed=16` |
| Proposed | Chọn **một** trong P1/P2/P3/kết hợp **dựa trên kết quả trên dev** (Giai đoạn 3) |
| Đơn vị | ảnh (`evaluation_unit=image`) |

**Các ứng viên proposed** (không dùng nhãn GT của pool):
- **P1 · Near-miss:** đếm box `person` nhỏ (cao < 32 px) có 0.05 ≤ conf < 0.30.
- **P2 · Chênh lệch khi phóng to:** chạy SAHI (chia ô 320×320, chồng 20%) rồi đếm số người nhỏ conf ≥ 0.30 mà SAHI thấy nhưng lần chạy thường **không** thấy (IoU < 0.5 với mọi dự đoán thường).
- **P3 · Giống ca lỗi đã biết:** embedding CLIP; điểm = cosine lớn nhất tới các ảnh lỗi của dev.
- **P1+P2:** cộng hai điểm sau khi chuẩn hóa theo hạng (rank-average).

**Quyền dữ liệu** (lấy theo trường `license` của từng ảnh trong file nhãn COCO):
- Nhãn COCO: CC BY 4.0. YOLOv8n: AGPL-3.0 (ghi trong báo cáo).
- Ảnh có giấy phép CC BY / BY-SA / BY-NC / BY-NC-SA / "No known copyright restrictions" → `rights_status=allowed`, `share_allowed=yes` (ghi công tác giả khi minh họa).
- Ảnh có giấy phép **ND** (No Derivatives) → `allowed` nhưng `share_allowed=no`, vì vẽ box lên ảnh là tạo tác phẩm phái sinh.
- Ảnh không đọc được giấy phép → `role=excluded`.

---

## 1. Cấu trúc repo

```
lab16/
├── A/                         ← THƯ MỤC NỘP BÀI (giữ nguyên tên file & cột)
│   ├── README.md              ← báo cáo viết ở cuối file
│   ├── submission.json
│   ├── data_manifest.csv      ← sinh bằng script
│   └── evidence/
│       ├── selected.csv       ← sinh bằng script
│       └── figures/           ← ảnh minh họa (chỉ ảnh share_allowed=yes)
├── src/
│   ├── config.py              ← mọi hằng số của protocol v1 (seed, K, ngưỡng…)
│   ├── 01_prepare_data.py     ← tải/chọn dev & pool, sinh data_manifest.csv
│   ├── 02_run_detector.py     ← chạy YOLO (thường + SAHI) → cache dự đoán
│   ├── 03_score_and_select.py ← tính điểm P1/P2/P3, chọn top-K, KHÓA danh sách
│   ├── 04_verify.py           ← CHỈ chạy sau bước 03: so với GT → verified
│   ├── 05_report.py           ← bảng kết quả, đường cong theo K, ảnh minh họa
│   └── utils.py               ← iou, so khớp, đọc COCO
├── notebooks/demo.ipynb       ← demo chạy lại nhanh trên vài ảnh
├── data/                      ← (gitignore) ảnh + nhãn COCO
├── outputs/                   ← (gitignore) cache dự đoán, embedding
├── check.py                   ← soát định dạng bài nộp
├── requirements.txt
├── PLAN.md  ·  personal_guide.md
```

---

## 2. Các giai đoạn

### Giai đoạn 1 · Chuẩn bị (≈ 1h)
- [ ] Tạo môi trường Python 3.11/3.12 (hoặc dùng Colab có GPU), cài `requirements.txt`.
- [ ] Tải `val2017.zip` (~1 GB), `annotations_trainval2017.zip`; ảnh train cho dev tải từng ảnh theo `coco_url` (khỏi tải 18 GB).
- [ ] `01_prepare_data.py`: chọn dev/pool theo seed, sinh `data_manifest.csv` (đủ 16 cột, giấy phép từng ảnh, checksum sha256, `group_id` = id ảnh COCO vì mỗi ảnh là một cảnh độc lập).
- [ ] Chạy `python check.py A` để soát manifest.

**Xong khi:** có 300 ảnh dev + 1000 ảnh pool trên máy, manifest hợp lệ.

### Giai đoạn 2 · Chạy detector (≈ 1h, chủ yếu chờ máy)
- [ ] `02_run_detector.py`: chạy YOLOv8n conf = 0.05 trên dev + pool, lưu `outputs/preds_plain.json`.
- [ ] Chạy SAHI trên dev + pool, lưu `outputs/preds_sahi.json`.
- [ ] (Nếu làm P3) tính embedding CLIP, lưu `outputs/clip.npy`.

**Xong khi:** có cache dự đoán; các bước sau không phải chạy lại mô hình.

### Giai đoạn 3 · Phát triển phương pháp trên DEV (≈ 1.5h)
- [ ] Viết `utils.py` (IoU, so khớp tham lam, hàm `is_failure(image)`), kiểm bằng tay trên 5 ảnh.
- [ ] Tính tỷ lệ ảnh lỗi thật trên dev (biết độ khó của bài).
- [ ] Đo precision@K của P1, P2, P3, P1+P2 trên dev.
- [ ] **Chốt proposed chính** = cách tốt nhất trên dev, ghi vào `submission.json` → `status` vẫn `draft`.

**Xong khi:** `submission.json` có đủ protocol; tên proposed đã chốt.

### Giai đoạn 4 · Chạy trên POOL & khóa danh sách (≈ 30')
- [ ] `03_score_and_select.py`: sinh danh sách baseline + proposed (và các ứng viên phụ) với `verified` để trống.
- [ ] Lưu `outputs/locked_lists.csv` kèm hash sha256 của file + thời điểm → **commit git** ("khóa danh sách") để chứng minh đã chốt trước khi xem nhãn.

### Giai đoạn 5 · Kiểm chứng (≈ 30')
- [ ] `04_verify.py`: đối chiếu GT pool → điền `verified`, ghi `A/evidence/selected.csv`.
- [ ] Mẫu nằm ở cả 2 danh sách phải có cùng kết quả (script tự đảm bảo).
- [ ] Xem bằng mắt ~10 ảnh để bắt lỗi nhãn GT (vd: người trong poster được gán nhãn) → ghi vào phân tích lỗi, **không** sửa số liệu chính.

### Giai đoạn 6 · Kết quả & minh họa (≈ 1h)
- [ ] Bảng chính: baseline `a/50` vs proposed `b/50`, chênh lệch theo **điểm %**.
- [ ] Bảng phụ: P1, P2, P3, P1+P2 trên pool (thử thách bổ sung).
- [ ] Đường cong tỷ lệ ảnh lỗi theo K = 10/20/50/100.
- [ ] ≥ 3 ảnh minh họa (GT xanh, dự đoán đỏ, người nhỏ bị sót khoanh vàng), gồm ít nhất 1 ca proposed chọn **sai**.
- [ ] (Tùy chọn) Khép vòng: SAHI "cứu" được bao nhiêu % người nhỏ bị sót trong các ảnh đã tìm.

### Giai đoạn 7 · Báo cáo, demo, nộp (≈ 1h)
- [ ] Viết 6 mục báo cáo trong `A/README.md`.
- [ ] `notebooks/demo.ipynb`: chạy lại toàn bộ quy trình trên ~10 ảnh trong < 2 phút.
- [ ] `submission.json`: `group_id`, `status=completed`.
- [ ] `python check.py A` sạch cảnh báo; số liệu trong báo cáo khớp số script in ra.
- [ ] Đẩy repo lên GitHub (public hoặc mời người chấm), gửi link theo hướng dẫn Lab Coach.

---

## 3. Phân công & milestone

### Vai

| Thành viên | Vai | Sở hữu | Mục báo cáo |
|---|---|---|---|
| **Minh Thắng** (trưởng nhóm) | Kiểm chứng, báo cáo & điều phối | `04_verify.py`, `05_report.py`, `A/evidence/selected.csv`, `A/README.md` | Đối chứng và kết quả · Demo và đóng góp |
| **Hùng Nguyễn** | Detector & hạ tầng | `config.py`, `02_run_detector.py`, `requirements.txt`, `notebooks/demo.ipynb` | Cài đặt và chạy lại |
| **Hữu Lộc** | Phương pháp (P1–P3) | `utils.py`, `03_score_and_select.py` | Vấn đề và nghiên cứu · Phân tích lỗi |
| **Văn Nhất** | Dữ liệu & quyền | `01_prepare_data.py`, `A/data_manifest.csv`, `A/submission.json`, `A/evidence/figures/` | Dữ liệu và quyền sử dụng |

Thắng **không viết proposed**, nên phần kiểm chứng khách quan hơn.

### Milestone

**M1 · Khởi động** (mốc H+1h)
- [ ] Cả nhóm: đọc mục 0, thống nhất định nghĩa (người nhỏ < 32 px, conf 0.30, IoU 0.50, K = 50).
- [ ] Hùng: tạo Colab/venv Python 3.11, viết `config.py`, `requirements.txt`.
- [ ] Nhất: tải `val2017` + annotations lên Drive chung.
- [ ] Lộc: đọc COCO paper + SAHI; viết `utils.py` (`iou`, `match`) kèm 3 test tay.
- [ ] Thắng: đọc kỹ `A/README.md`, dựng dàn ý báo cáo + bảng kết quả rỗng.

**M2 · Dữ liệu & dự đoán** (mốc H+3h · cần M1)
- [ ] Nhất: chọn 300 dev + 1000 pool (seed 16), sinh `data_manifest.csv` (giấy phép từng ảnh, checksum), chạy `check.py A`.
- [ ] Hùng: chạy YOLO conf = 0.05 + SAHI trên dev & pool → `outputs/preds_*.json`, chia sẻ qua Drive.
- [ ] Lộc: hàm `is_failure()` dùng GT; hàm điểm P1, P2 (test trên dữ liệu giả trước).
- [ ] Thắng: `04_verify.py` chạy được với dữ liệu giả.

**M3 · Chốt phương pháp trên DEV** (mốc H+4.5h · cần M2)
- [ ] Lộc: đo P1, P2, (P3), P1+P2 trên dev → chọn proposed chính.
- [ ] Hùng: (tùy chọn) embedding CLIP cho P3.
- [ ] Nhất: điền đầy đủ `submission.json` protocol; viết mục "Dữ liệu và quyền".
- [ ] Thắng: review chéo `utils.py`, kiểm tay 5 ảnh dev.

**M4 · Khóa danh sách → Kiểm chứng** (mốc H+5.5h · cần M3)
- [ ] Lộc: chạy `03_score_and_select.py` trên pool → `locked_lists.csv` → **commit + push "khóa danh sách"**.
- [ ] Thắng: *chỉ sau commit khóa* chạy `04_verify.py` → `selected.csv`; `check.py A` sạch.
- [ ] Hùng: bắt đầu `demo.ipynb` (~10 ảnh).
- [ ] Nhất: kiểm tay ~10 ảnh trong danh sách, ghi lỗi nhãn GT nếu có.

**M5 · Kết quả & minh họa** (mốc H+6.5h · cần M4)
- [ ] Thắng: bảng chính, bảng phụ P1–P3, đường cong theo K.
- [ ] Lộc: phân tích ≥ 1 ca proposed chọn sai; viết mục "Vấn đề và nghiên cứu".
- [ ] Nhất: ≥ 3 ảnh minh họa (chỉ `share_allowed=yes`, ghi công tác giả).
- [ ] Hùng: demo < 2 phút; viết mục "Cài đặt và chạy lại".

**M6 · Nộp bài** (mốc H+7.5h)
- [ ] Thắng: ráp báo cáo 6 mục, bảng đóng góp, đối chiếu số liệu với output script.
- [ ] Nhất: `group_id=NHOM313`, `status=completed`, `check.py A` lần cuối.
- [ ] Hùng: clone repo mới về chạy thử demo; kiểm quyền xem của người chấm.
- [ ] Lộc: tập dượt demo + giải thích ca sai.
- [ ] Cả nhóm: review chéo 15', push, gửi link theo Lab Coach.

```
M1 ──► M2 ──► M3 ──► M4 ──► M5 ──► M6
                      └─ commit "khóa danh sách" TRƯỚC khi verify
```

### Quy ước git
- Mỗi người một nhánh: `nhat-data`, `hung-detector`, `loc-method`, `thang-report` → merge vào `main` qua Pull Request, một người khác review.
- Không commit `data/`, `outputs/`; cache chia sẻ qua Google Drive.
- Không ai sửa `locked_lists.csv` sau commit khóa.

---

## 4. Rủi ro & cách xử lý

| Rủi ro | Xử lý |
|---|---|
| Tỷ lệ lỗi ở pool quá thấp → số nhỏ, khó so | Kiểm trên dev ở Giai đoạn 3; nếu < 5% thì tăng pool lên 2000 ảnh **trước khi** khóa danh sách |
| Proposed không thắng baseline | Vẫn báo cáo trung thực + phân tích vì sao; bảng phụ P1–P3 cho thấy đã thử những gì |
| Nhãn GT COCO thiếu người nhỏ → "bỏ sót" bị đếm thiếu | Nêu trong phần giới hạn; minh họa 1 ca |
| Máy yếu, SAHI chậm | Chạy Colab GPU; cache kết quả để không phải chạy lại |
| Python 3.14 trên máy chưa hỗ trợ đủ thư viện | Dùng venv Python 3.11/3.12 hoặc Colab |

---

## 5. Nhật ký thay đổi protocol

| Ngày | Phiên bản | Thay đổi | Lý do |
|---|---|---|---|
| 2026-11-30 | v1 | Khởi tạo | — |
