# Day 16 · Đề A · Tìm thêm ảnh có người nhỏ bị bỏ sót

Tìm thêm ảnh chứa người nhỏ mà mô hình đã bỏ sót. So sánh cách tìm của nhóm với chọn ngẫu nhiên. Đây là bài làm theo nhóm.

## Nộp bài theo 4 bước

1. Sao chép cả thư mục mẫu của đề A. Giữ nguyên tên tệp và tiêu đề cột CSV.
2. Mở `submission.json`. Điền mã nhóm vào `group_id` và cấu hình thử nghiệm vào mục `protocol`. Giữ nguyên `schema` và `track`. Đổi `status` thành `completed` nếu đã hoàn thành, hoặc `partial` nếu nộp phần đã làm. Với bài chạy lỗi, ghi bước lỗi, log và hướng sửa trong báo cáo.
3. Điền `data_manifest.csv` và các bảng trong `evidence/` rồi lưu CSV dạng UTF-8. Hoàn thành phần **Khung báo cáo nộp bài** bên dưới.
4. Chuẩn bị một link repo hoặc notebook mà người chấm có quyền xem. Đặt README, JSON và CSV cùng bài nộp. Nếu dùng notebook, đính kèm hoặc liên kết tới các tệp minh chứng từ notebook. Xem thông báo của Lab Coach về kênh nộp, thời hạn và ai cần gửi link.

## Cách làm và ghi kết quả

- Trong `protocol.target_failure`, định nghĩa người nhỏ và thế nào là một ca bỏ sót. Nếu dùng mô hình phát hiện, ghi phiên bản, ngưỡng tin cậy và ngưỡng IoU (độ chồng giữa hai khung bao) dùng để xác minh.
- Chọn cùng `K` ảnh từ cùng kho ứng viên cho hai cách. Dùng chọn ngẫu nhiên làm đối chứng. Tách tập dùng để phát triển phương pháp khỏi kho ứng viên. Nếu giả lập kho chưa gán nhãn, chỉ mở nhãn sau khi đã chốt danh sách.
- Điền `evidence/selected.csv`. Đặt `method=baseline` cho chọn ngẫu nhiên và `method=proposed` cho cách của nhóm. Đánh `rank` từ 1 đến `K` riêng cho mỗi cách. `verified=true` khi ảnh có lỗi mục tiêu đã xác minh, `false` khi đã kiểm và ảnh không có lỗi đó.
- Báo tỷ lệ ảnh có lỗi mục tiêu cho từng cách và mức chênh theo điểm phần trăm. Nếu đối chứng bằng 0, chỉ báo chênh lệch. Minh họa ít nhất **3 ảnh** đúng hoặc sai bằng tư liệu được phép chia sẻ.

## Các cột dễ nhầm

| Trường | Cách điền |
| --- | --- |
| `group_id` | Trong `submission.json` là mã **nhóm học viên**. Trong `data_manifest.csv` là mã **cảnh, chuyến, phiên thu hoặc người tham gia** dùng để gom mẫu liên quan. Dùng `unknown` khi chưa xác định. |
| `sample_id`, `source_item_id` | `sample_id` là mã nhóm đặt để nối manifest với các bảng minh chứng. `source_item_id` là mã mẫu tại nguồn. |
| `role` | `train` = huấn luyện, `dev` = phát triển, `pool` = kho ứng viên hoặc nguồn đang phân tích, `test` = kiểm tra độc lập, `excluded` = loại khỏi thử nghiệm. Mẫu trong danh sách đã chọn phải thuộc `pool`. Tách các nhóm mẫu liên quan khi chúng thuộc những tập cần độc lập. |
| Quyền sử dụng | Ghi nguồn, URL, giấy phép hoặc điều khoản dùng, mục đích dùng, ngày và người kiểm quyền. `rights_status` dùng `allowed`, `review` hoặc `blocked`. `share_allowed` dùng `yes`, `no` hoặc `review`. Đưa mẫu chưa rõ quyền dùng vào `excluded`. Chỉ chia sẻ tư liệu gốc khi có quyền chia sẻ. |
| `seed`, `reference` | `seed` là số nguyên để có thể lặp lại lựa chọn ngẫu nhiên. Dùng `null` cho cách chạy tất định. `reference` ghi vị trí bằng chứng đã kiểm trong báo cáo hoặc tệp được phép chia sẻ. Các cờ trong CSV dùng `true` hoặc `false`. |

## Ví dụ điền mẫu

Các ID, số liệu và nguồn dưới đây là dữ liệu giả lập. Khi nộp, thay bằng dữ liệu của nhóm.

`submission.json`

```json
{
  "schema": "day16-codex-v1",
  "group_id": "NHOM-DEMO",
  "track": "A",
  "status": "completed",
  "protocol": {
    "pool": "kho-demo-v1",
    "evaluation_unit": "image",
    "baseline": {
      "name": "Lấy mẫu ngẫu nhiên",
      "seed": 16
    },
    "proposed": {
      "name": "Tìm ảnh tương tự",
      "seed": null
    },
    "split_rule": "Tách tập dev khỏi kho ứng viên theo cảnh.",
    "verification_rule": "Đối chiếu nhãn gốc và dự đoán sau khi khóa danh sách. Ngưỡng tin cậy 0,30 và IoU 0,50.",
    "k": 2,
    "target_failure": "Ảnh có ít nhất một người cao dưới 32 px mà detector bỏ sót."
  }
}
```

`data_manifest.csv` minh họa một dòng. Thêm một dòng cho mỗi mẫu dùng trong các bảng minh chứng.

```csv
sample_id,source_name,source_url,source_version,source_item_id,access_date,license_ref,rights_status,approved_use,rights_checked_on,rights_checked_by,share_allowed,transformations,checksum,role,group_id
img-01,DuLieuDemo,https://example.org/day16-demo,v1,goc-01,2026-11-29,Giay-phep-demo,allowed,lab,2026-11-29,Nguoi-kiem-demo,no,none,,pool,scene-01
```

`evidence/selected.csv`

```csv
method,rank,sample_id,verified,reference
baseline,1,img-02,false,README.md
baseline,2,img-03,false,README.md
proposed,1,img-01,true,README.md
proposed,2,img-02,false,README.md
```

Kết quả ví dụ: đối chứng 0/2, cách của nhóm 1/2, chênh lệch **+50 điểm phần trăm**.

## Khung báo cáo nộp bài

Khung nháp M1 của NHOM313; các ô `?` và nội dung chờ sẽ được thay bằng kết quả thực tế trước khi nộp. Phân công theo [PHAN_CONG.md](../PHAN_CONG.md), thông số theo [PLAN.md](../PLAN.md).

### Vấn đề và nghiên cứu

**Người cung cấp: Hữu Lộc.**

- Phạm vi: tìm ảnh có người nhỏ bị YOLOv8n bỏ sót, so sánh với chọn ngẫu nhiên.
- Cần bổ sung: giả thuyết, phương pháp proposed chốt trên dev và lý do chọn.
- Cần bổ sung: ít nhất một tài liệu kỹ thuật đáng tin cậy đã đọc (COCO/SAHI; CLIP nếu dùng P3).

### Dữ liệu và quyền sử dụng

Nhóm chọn COCO 2017 vì có nhãn khung bao lớp `person` để kiểm chứng ca người nhỏ bị bỏ sót. Tập `dev` gồm 300 ảnh có nhãn người từ `train2017`, dùng để thử và chọn phương pháp. Kho `pool` gồm 1.000 ảnh từ `val2017`, lấy mẫu từ metadata ảnh đủ điều kiện sử dụng với seed 16. Nhãn đối tượng của `pool` được dùng ở bước kiểm chứng sau khi khóa danh sách. Tập `dev` được chọn có chủ đích để có người trong ảnh, nên tỷ lệ ảnh lỗi trên tập này có thể khác tỷ lệ trên kho `pool`. [Nguồn tải COCO 2017](https://github.com/cocodataset/cocodataset.github.io/blob/master/dataset/download.htm)

Nhãn COCO dùng giấy phép CC BY 4.0. Quyền ảnh được đối chiếu theo trường `license` của từng ảnh trong metadata COCO và ghi cùng link nguồn và SHA-256 trong [manifest](data_manifest.csv). Ảnh chưa xác định được quyền dùng được loại khỏi danh sách chạy. Ảnh có điều khoản ND được đặt `share_allowed=no`. Với ảnh minh họa, nhóm kiểm tra lại trang nguồn để xác nhận quyền công bố bản có vẽ khung và ghi tác giả, giấy phép, link nguồn. [Điều khoản COCO](https://github.com/cocodataset/cocodataset.github.io/blob/master/dataset/termsofuse.htm)

Detector theo protocol là Ultralytics YOLOv8n (`yolov8n.pt`), giấy phép AGPL-3.0. [Giấy phép YOLOv8](https://github.com/ultralytics/yolov8/blob/main/LICENSE)

### Cài đặt và chạy lại

**Người cung cấp: Hùng Nguyễn.**

- Cần bổ sung: phiên bản Python/thư viện, phần cứng, cách lấy dữ liệu/cache và cài `requirements.txt`.
- Cần bổ sung: lệnh chạy các bước `01 → 05`, cấu hình thực tế và cách chạy notebook demo.
- Theo kế hoạch: YOLOv8n, ảnh đầu vào 640, chỉ lớp person; lưu dự đoán từ conf 0.05. Demo khoảng 10 ảnh trong dưới 2 phút; thời gian đo thực tế: ?

### Đối chứng và kết quả

**Người tổng hợp: Minh Thắng; Lộc cung cấp danh sách khóa và tên proposed, Hùng cung cấp cache, Nhất cung cấp GT và manifest.**

- So sánh trên cùng pool, cùng K = 50 và cùng quy tắc kiểm chứng; đơn vị đếm là ảnh. Baseline chọn ngẫu nhiên với seed 16; proposed: ? (chốt trên dev).
- Ảnh lỗi có ít nhất một người trong GT cao < 32 px, `iscrowd=0`, không được dự đoán person khớp với conf ≥ 0.30 và IoU ≥ 0.50. So khớp tham lam một-một trên tọa độ ảnh gốc.
- Chỉ kiểm chứng pool sau commit khóa danh sách. Mã commit/thời điểm khóa: ?; bằng chứng: `evidence/locked_lists.csv` và `evidence/selected.csv`.

Bảng dưới chưa có số liệu thực nghiệm:

| Cách | Ảnh lỗi / K | Tỷ lệ |
| --- | --- | --- |
| Baseline (ngẫu nhiên) | ?/50 | ?% |
| Proposed (?) | ?/50 | ?% |
| Chênh lệch (proposed − baseline) | — | ? điểm % |

- Chênh lệch = `(b/50 − a/50) × 100` điểm phần trăm. Nếu baseline bằng 0, chỉ báo chênh lệch, không báo số lần tăng.
- Cần bổ sung ở M5: bảng phụ các phương pháp đã thử (ghi rõ thử thách bổ sung) và đường cong K = 10/20/50/100 từ danh sách đã khóa đủ mẫu.
- Cần đối chiếu mọi con số với `check.py A` và `05_report.py`; không thay đổi danh sách hay số liệu chính theo kết quả xem ảnh bằng mắt.

### Phân tích lỗi và bước tiếp theo

**Người cung cấp: Hữu Lộc; Văn Nhất cung cấp ghi chú kiểm tay và ảnh minh họa.**

- Cần bổ sung ít nhất một ca proposed chọn sai: `sample_id`, kết quả kiểm chứng, lý do điểm cao và nguyên nhân sai.
- Cần bổ sung: giới hạn của phương pháp/nhãn GT, cách xử lý hoặc kiểm chứng tiếp; ghi chú GT đáng ngờ được phân tích riêng, không sửa số liệu chính.
- Cần bổ sung ít nhất 3 ảnh minh họa được phép chia sẻ (có ca đúng và ca sai), kèm nguồn; GT xanh, dự đoán đỏ, người nhỏ bị sót khoanh vàng.

### Demo và đóng góp

**Người tổng hợp: Minh Thắng; Hùng Nguyễn cung cấp demo, Hữu Lộc cung cấp phần giải thích ca sai; cả nhóm xác nhận đóng góp thực tế.**

- Cần bổ sung: link/lệnh chạy `notebooks/demo.ipynb`, các bước đã demo, số ảnh và thời gian chạy thực tế.
- Cần bổ sung: `sample_id` của ca sai được giải thích khi demo; đường dẫn minh chứng thử thách bổ sung nếu có.

Bảng phân công dưới đây sẽ được cập nhật bằng công việc thực tế ở M6:

| Thành viên | Nhiệm vụ theo phân công | Kết quả thực tế |
| --- | --- | --- |
| Minh Thắng | Script kiểm chứng, bảng/biểu đồ, Đối chứng và kết quả, Demo và đóng góp; ráp báo cáo | Chờ cập nhật M6 |
| Hùng Nguyễn | Môi trường, cấu hình, detector/cache, notebook demo; Cài đặt và chạy lại | Chờ cập nhật M6 |
| Hữu Lộc | Phương pháp, utils, khóa danh sách, nghiên cứu/phân tích lỗi; điều phối, duyệt và nộp bài | Chờ cập nhật M6 |
| Văn Nhất | Dữ liệu, manifest, protocol, quyền sử dụng và ảnh minh họa | Chờ cập nhật M6 |
