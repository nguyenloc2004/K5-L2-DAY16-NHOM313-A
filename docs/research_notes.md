# Ghi chú đọc tài liệu · M1 · Hữu Lộc

> Dùng cho mục báo cáo **"Vấn đề và nghiên cứu"** (M5). Mỗi tài liệu: ý chính → liên quan gì tới bài → dùng ở đâu.

## 1. Microsoft COCO: Common Objects in Context

- **Trích dẫn:** Lin, T.-Y., Maire, M., Belongie, S., et al. *Microsoft COCO: Common Objects in Context.* ECCV 2014. arXiv:1405.0312.
- **Link:** https://arxiv.org/abs/1405.0312 · định nghĩa đánh giá: https://cocodataset.org/#detection-eval
- **Ý chính cần dùng:**
  - COCO chia vật theo diện tích: **small < 32²** px, **medium 32²–96²**, **large > 96²**. Bộ đánh giá báo riêng AP cho từng nhóm (APs, APm, APl).
  - Vật nhỏ chiếm tỷ lệ lớn trong COCO và là nhóm detector đạt AP **thấp nhất** → hợp lý khi chọn "người nhỏ" làm lỗi mục tiêu.
  - Nhãn có cờ `iscrowd=1` cho đám đông gộp một khung → không phải từng người, nên **loại khỏi** định nghĩa người nhỏ.
- **Khác biệt so với định nghĩa của nhóm (phải nêu trong báo cáo):**
  - Nhóm dùng **chiều cao box < 32 px** thay vì diện tích < 32². Lý do: với người (dáng đứng, hẹp ngang), chiều cao phản ánh "người ở xa" trực quan hơn và giống các bộ dữ liệu người đi bộ. Hệ quả: một số người diện tích < 32² nhưng cao ≥ 32 px (rất gầy/bị che) không được tính, và ngược lại.
  - Box COCO dạng `[x, y, w, h]` → đổi bằng `xywh_to_xyxy()` trong [src/utils.py](../src/utils.py).
- **Dùng ở:** `target_failure`, `verification_rule`, mục "Vấn đề và nghiên cứu".

## 2. SAHI: Slicing Aided Hyper Inference

- **Trích dẫn:** Akyon, F. C., Altinuc, S. O., Temizel, A. *Slicing Aided Hyper Inference and Fine-tuning for Small Object Detection.* IEEE ICIP 2022. arXiv:2202.06934.
- **Link:** https://arxiv.org/abs/2202.06934 · code: https://github.com/obss/sahi
- **Ý chính cần dùng:**
  - Detector thường resize ảnh về kích thước cố định (vd 640) → người vốn nhỏ càng nhỏ đi, mất chi tiết.
  - SAHI **cắt ảnh thành các ô chồng lấn**, chạy detector trên từng ô (vật nhỏ trở nên "to" hơn so với đầu vào), rồi ghép kết quả về tọa độ ảnh gốc và gộp box trùng.
  - Không cần huấn luyện lại; áp dụng được cho detector có sẵn (có hỗ trợ YOLOv8).
- **Liên quan tới bài – cơ sở cho P2:** nếu chạy SAHI thấy một người nhỏ mà lần chạy thường không thấy → nhiều khả năng lần chạy thường đã **bỏ sót**. Đếm số ca như vậy = điểm "khả nghi" của ảnh, **không cần nhãn GT**.
- **Giới hạn cần lường trước:** SAHI cũng sinh thêm dự đoán sai (false positive) ở các ô nhỏ → P2 có thể chọn nhầm ảnh có "bóng người"/tượng. Đây là ứng viên tốt cho phần phân tích ca sai.

## 3. Cơ sở cho P1 (near-miss) – uncertainty sampling

- **Trích dẫn:** Settles, B. *Active Learning Literature Survey.* Computer Sciences Technical Report 1648, University of Wisconsin–Madison, 2009.
- **Link:** https://burrsettles.com/pub/settles.activelearning.pdf
- **Ý chính:** trong active learning, chọn mẫu mà mô hình **kém chắc chắn nhất** để gán nhãn thường hiệu quả hơn chọn ngẫu nhiên (*uncertainty sampling*).
- **Liên quan:** P1 là một dạng uncertainty sampling cho detection: box người nhỏ có conf 0.05–0.30 là vùng mô hình "lưỡng lự" → ứng viên bỏ sót.

## 4. Giả thuyết (nháp cho báo cáo)

> Với YOLOv8n ở ngưỡng 0.30, ảnh chứa nhiều dấu hiệu "lưỡng lự" về người nhỏ (P1) hoặc nhiều người nhỏ chỉ hiện ra khi chia ô (P2) sẽ có tỷ lệ chứa người nhỏ bị bỏ sót **cao hơn đáng kể** so với ảnh chọn ngẫu nhiên từ cùng kho.

## 5. Quyết định kỹ thuật đã cài trong `src/utils.py`

| Quyết định | Lý do |
|---|---|
| So khớp **tham lam theo conf giảm dần**, mỗi GT ↔ tối đa 1 dự đoán | Giống cách đánh giá của COCO; tránh 1 dự đoán "che" cho 2 người đứng sát nhau |
| Khớp khi IoU **≥** 0.5 (bằng ngưỡng vẫn tính khớp) | Theo quy ước phổ biến; ghi rõ trong `verification_rule` |
| Box diện tích 0 → IoU = 0 | Tránh chia cho 0 với nhãn lỗi |
