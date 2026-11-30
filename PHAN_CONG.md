# Phân công · NHOM313 · Day 16 · Đề A

> Đề: tìm ảnh có **người nhỏ bị detector bỏ sót**, so sánh cách của nhóm với chọn ngẫu nhiên.
> Kế hoạch kỹ thuật & protocol: [PLAN.md](PLAN.md) · Đề gốc: [A/README.md](A/README.md)

## 1. Thành viên & vai trò

| Thành viên | Vai | Sở hữu | Mục báo cáo phụ trách |
|---|---|---|---|
| **Minh Thắng** | Kiểm chứng & báo cáo | `src/04_verify.py`, `src/05_report.py`, `A/evidence/selected.csv`, `A/README.md` | Đối chứng và kết quả · Demo và đóng góp |
| **Hùng Nguyễn** | Detector & hạ tầng | `src/config.py`, `src/02_run_detector.py`, `requirements.txt`, `notebooks/demo.ipynb` | Cài đặt và chạy lại |
| **Hữu Lộc** (trưởng nhóm) | Phương pháp (P1–P3) & điều phối | `src/utils.py`, `src/03_score_and_select.py`, `PLAN.md`, `PHAN_CONG.md` | Vấn đề và nghiên cứu · Phân tích lỗi |
| **Văn Nhất** | Dữ liệu & quyền | `src/01_prepare_data.py`, `A/data_manifest.csv`, `A/submission.json`, `A/evidence/figures/` | Dữ liệu và quyền sử dụng |

> Thắng **không viết proposed** → phần kiểm chứng khách quan hơn.
> Lộc là trưởng nhóm: chốt các quyết định protocol, theo dõi tiến độ, duyệt merge vào `main`, gửi link nộp bài.

## 2. Milestone tổng quan

| Mốc | Tên | Hạn | Cần xong trước | Điều kiện hoàn thành |
|---|---|---|---|---|
| **M1** | Khởi động | H+1h | — | Môi trường chạy được, dữ liệu đã tải, `utils.py` có test |
| **M2** | Dữ liệu & dự đoán | H+3h | M1 | Manifest hợp lệ, có cache dự đoán cho 1300 ảnh |
| **M3** | Chốt phương pháp trên DEV | H+4.5h | M2 | Tên proposed ghi vào `submission.json`, cả nhóm đồng ý |
| **M4** | Khóa danh sách → Kiểm chứng | H+5.5h | M3 | Có commit "khóa danh sách"; `selected.csv` đủ 100 dòng; `check.py A` sạch |
| **M5** | Kết quả & minh họa | H+6.5h | M4 | Bảng kết quả, ≥ 3 ảnh minh họa, ≥ 1 ca sai đã phân tích |
| **M6** | Nộp bài | H+7.5h | M5 | Báo cáo 6 mục, `status=completed`, link repo đã gửi |

```
M1 ──► M2 ──► M3 ──► M4 ──► M5 ──► M6
                      └─ commit "khóa danh sách" TRƯỚC khi verify
```

## 3. Việc của từng người

### 🔍 Minh Thắng · Kiểm chứng & báo cáo
- **M1** – [ ] Đọc kỹ `A/README.md`; dựng dàn ý báo cáo + bảng kết quả rỗng.
- **M2** – [ ] Viết `04_verify.py` (đọc `locked_lists.csv` + nhãn GT → `selected.csv`), chạy thử với dữ liệu giả.
- **M3** – [ ] Review chéo `utils.py` của Lộc; kiểm tay 5 ảnh dev để xác nhận hàm `is_failure()` đúng.
- **M4** – [ ] *Chỉ sau commit khóa*: chạy `04_verify.py` → `A/evidence/selected.csv`; chạy `python check.py A`.
- **M5** – [ ] `05_report.py`: bảng chính (`a/50` vs `b/50`, chênh lệch điểm %), bảng phụ P1–P3, đường cong theo K.
- **M6** – [ ] Ráp báo cáo 6 mục; điền bảng đóng góp; đối chiếu mọi con số với output script.

### 🖥️ Hùng Nguyễn · Detector & hạ tầng
- **M1** – [ ] Tạo Colab/venv Python 3.11; viết `config.py` (seed 16, K = 50, conf 0.30, IoU 0.50, ngưỡng 32 px) và `requirements.txt`.
- **M2** – [ ] `02_run_detector.py`: chạy YOLOv8n conf = 0.05 và SAHI (ô 320×320, chồng 20%) trên dev + pool → `outputs/preds_plain.json`, `outputs/preds_sahi.json`; chia sẻ qua Drive.
- **M3** – [ ] (Tùy chọn) tính embedding CLIP → `outputs/clip.npy` cho P3; hỗ trợ Lộc chạy thí nghiệm.
- **M4** – [ ] Bắt đầu `notebooks/demo.ipynb` chạy lại quy trình trên ~10 ảnh.
- **M5** – [ ] Hoàn thiện demo (< 2 phút); viết mục "Cài đặt và chạy lại".
- **M6** – [ ] Clone repo sạch về chạy thử demo; kiểm người chấm xem được repo.

### 👑 Hữu Lộc · Trưởng nhóm · Phương pháp
- **Xuyên suốt** – [ ] Điều phối: tạo nhóm chat/Drive chung, nhắc mốc, gỡ nghẽn giữa các thành viên, duyệt Pull Request vào `main`, ghi thay đổi protocol vào [PLAN.md](PLAN.md) mục 5.
- **M1** – [ ] Đọc COCO paper (định nghĩa small object) + SAHI paper; viết `utils.py`: `iou()`, `match()` (so khớp tham lam) kèm 3 test tay.
- **M2** – [ ] Hàm `is_failure(image)` dùng GT; hàm điểm P1 (near-miss) và P2 (chênh lệch SAHI), test trên dữ liệu giả.
- **M3** – [ ] Đo precision@K của P1, P2, (P3), P1+P2 **trên dev** → chọn proposed chính, báo cả nhóm.
- **M4** – [ ] `03_score_and_select.py` trên pool → `outputs/locked_lists.csv` → **commit + push "khóa danh sách"**.
- **M5** – [ ] Phân tích ≥ 1 ca proposed chọn sai; viết mục "Vấn đề và nghiên cứu" (giả thuyết, tài liệu, lý do chọn).
- **M6** – [ ] Tập dượt demo + giải thích ca sai (người trình bày); duyệt bản cuối và **gửi link nộp bài** theo hướng dẫn Lab Coach.

### 📦 Văn Nhất · Dữ liệu & quyền
- **M1** – [ ] Tải `val2017.zip` + `annotations_trainval2017.zip` lên Drive chung.
- **M2** – [ ] `01_prepare_data.py`: chọn 300 dev (train2017, tải theo `coco_url`) + 1000 pool (val2017), seed 16; sinh `A/data_manifest.csv` (giấy phép từng ảnh, checksum sha256); chạy `python check.py A`.
- **M3** – [ ] Điền đầy đủ protocol trong `A/submission.json`; viết mục "Dữ liệu và quyền sử dụng".
- **M4** – [ ] Kiểm tay ~10 ảnh trong danh sách, ghi chú lỗi nhãn GT nếu có (đưa cho Lộc).
- **M5** – [ ] Vẽ ≥ 3 ảnh minh họa vào `A/evidence/figures/` (chỉ ảnh `share_allowed=yes`, ghi công tác giả).
- **M6** – [ ] `group_id=NHOM313`, `status=completed`; chạy `check.py A` lần cuối.

### 👥 Cả nhóm
- **M1** – [ ] Thống nhất định nghĩa trong [PLAN.md](PLAN.md) mục 0.
- **M6** – [ ] Review chéo báo cáo 15'; push.

## 4. Phụ thuộc & điểm nghẽn

| Ai chờ ai | Việc bị chờ | Cách gỡ nếu chậm |
|---|---|---|
| Lộc chờ Hùng | Cache dự đoán (M2) | Hùng chia sẻ trước cache của 50 ảnh dev để Lộc phát triển |
| Hùng chờ Nhất | Danh sách dev/pool (M2) | Nhất đẩy danh sách id trước, manifest hoàn thiện sau |
| Thắng chờ Lộc | Commit khóa danh sách (M4) | Không gỡ — **bắt buộc** phải chờ |
| Nhất chờ Thắng | `selected.csv` để chọn ảnh minh họa (M5) | Chọn trước ảnh từ dev để làm mẫu hình |

## 5. Quy ước làm việc

- **Nhánh git:** `thang-report`, `hung-detector`, `loc-method`, `nhat-data` → merge vào `main` qua Pull Request, một người khác review; Lộc duyệt merge cuối.
- **Không commit** `data/`, `outputs/`; cache chia sẻ qua Google Drive.
- **Không ai sửa** `locked_lists.csv` sau commit khóa.
- **Đổi protocol** (ngưỡng, K, định nghĩa) → báo cả nhóm và ghi vào [PLAN.md](PLAN.md) mục 5.
- Xong mỗi milestone: đánh dấu `[x]` trong file này và nhắn nhóm.
