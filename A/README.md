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

**NHOM313** · Đề A · Repo: https://github.com/nguyenloc2004/K5-L2-DAY16-NguyenHuuLoc-2A202603313 · Protocol chi tiết: [PLAN.md](../PLAN.md) mục 0 · Phân công: [PHAN_CONG.md](../PHAN_CONG.md)

**Tóm tắt:** trên cùng kho 1.000 ảnh COCO val2017 và cùng K = 50, cách của nhóm (P1+P2) tìm được **47/50 (94%)** ảnh có người nhỏ bị YOLOv8n bỏ sót, so với **9/50 (18%)** khi chọn ngẫu nhiên, chênh **+76 điểm phần trăm**. Danh sách được khóa ở commit `e13731b` trước khi mở nhãn pool.

### Vấn đề và nghiên cứu

**Phạm vi.** Detector phổ biến hay bỏ sót người ở xa (nhỏ). Muốn sửa phải thu thêm đúng loại ảnh này để gán nhãn, nhưng gán nhãn tốn kém. Câu hỏi của nhóm: *không nhìn nhãn, có chọn được K ảnh chứa nhiều ca "người nhỏ bị bỏ sót" hơn chọn ngẫu nhiên không?* Detector: Ultralytics YOLOv8n, ảnh đầu vào 640, lớp `person`.

**Giả thuyết.** Ảnh có nhiều dấu hiệu "mô hình lưỡng lự" về người nhỏ, hoặc có người nhỏ chỉ hiện ra khi phóng to ảnh, sẽ có tỷ lệ chứa người nhỏ bị bỏ sót cao hơn đáng kể so với ảnh ngẫu nhiên cùng kho.

**Tài liệu đã đọc** (ghi chú: [docs/research_notes.md](../docs/research_notes.md)):
- Lin et al., *Microsoft COCO: Common Objects in Context*, ECCV 2014 ([arXiv:1405.0312](https://arxiv.org/abs/1405.0312)): COCO coi vật nhỏ là diện tích < 32² px và báo riêng AP cho vật nhỏ — nhóm detector làm kém nhất; nhãn `iscrowd=1` là vùng đám đông gộp một khung.
- Akyon et al., *Slicing Aided Hyper Inference and Fine-tuning for Small Object Detection*, ICIP 2022 ([arXiv:2202.06934](https://arxiv.org/abs/2202.06934)): cắt ảnh thành ô chồng lấn rồi chạy detector trên từng ô giúp phát hiện vật nhỏ mà không cần huấn luyện lại → cơ sở của P2.
- Settles, *Active Learning Literature Survey*, 2009: chọn mẫu mô hình kém chắc chắn nhất (uncertainty sampling) thường hiệu quả hơn ngẫu nhiên → cơ sở của P1.

**Phương pháp (chỉ dùng dự đoán, không dùng nhãn):**
- **P1 · near-miss:** đếm box `person` cao < 32 px có 0,05 ≤ conf < 0,30 và không trùng (IoU < 0,5) box nào đã tự tin (conf ≥ 0,30).
- **P2 · chênh lệch SAHI:** chạy SAHI (ô 320×320, chồng 20%), đếm người cao < 32 px có conf ≥ 0,30 mà lần chạy thường không có box tự tin nào trùng (IoU < 0,5).
- **Proposed = P1+P2:** trung bình hạng chuẩn hóa của P1 và P2 (hai thang điểm khác nhau nên cộng theo hạng), lấy top-K; hòa điểm xếp theo `coco_id` để tất định.

**Lý do chọn P1+P2.** Thử trên **dev** (300 ảnh train2017, tách khỏi pool) theo quy tắc chọn đã định trước (precision@50 cao nhất): P1+P2 40/50, P1 39/50, P2 39/50, ngẫu nhiên 12/50 ([dev_results.csv](evidence/dev_results.csv)). Nhóm chốt P1+P2 trước khi chạy trên pool (commit `b986bd0`).

Định nghĩa của nhóm khác COCO ở một điểm: dùng **chiều cao box < 32 px** thay vì diện tích < 32². Với người (dáng đứng, hẹp ngang) chiều cao phản ánh "ở xa" trực quan hơn; hệ quả là người rất gầy/bị che có diện tích < 32² nhưng cao ≥ 32 px không được tính.

### Dữ liệu và quyền sử dụng

Nhóm chọn COCO 2017 vì có nhãn khung bao lớp `person` để kiểm chứng ca người nhỏ bị bỏ sót. Tập `dev` gồm 300 ảnh có nhãn người từ `train2017`, dùng để thử và chọn phương pháp. Kho `pool` gồm 1.000 ảnh từ `val2017`, lấy mẫu từ metadata ảnh đủ điều kiện sử dụng với seed 16, **không lọc theo nhãn đối tượng**. Hai tập lấy từ hai phần khác nhau của COCO nên không trùng ảnh; mỗi ảnh COCO coi là một cảnh độc lập (`group_id` = mã ảnh). Nhãn đối tượng của `pool` chỉ được dùng ở bước kiểm chứng sau khi khóa danh sách. Tập `dev` được chọn có chủ đích để có người trong ảnh, nên tỷ lệ ảnh lỗi trên dev (79/300 = 26,3%) cao hơn trên pool (128/1.000 = 12,8%). [Nguồn tải COCO 2017](https://github.com/cocodataset/cocodataset.github.io/blob/master/dataset/download.htm)

Nhãn COCO dùng giấy phép CC BY 4.0. Quyền ảnh được đối chiếu theo trường `license` của từng ảnh trong metadata COCO và ghi cùng link nguồn và SHA-256 trong [manifest](data_manifest.csv) (1.300 dòng, tất cả `rights_status=allowed`). Ảnh chưa xác định được quyền dùng được loại khỏi danh sách chạy. Ảnh có điều khoản ND được đặt `share_allowed=no` (vẽ khung bao là tạo bản phái sinh); 670/1.000 ảnh pool có `share_allowed=yes`. Ảnh minh họa chỉ lấy từ nhóm `share_allowed=yes`, kèm link nguồn và giấy phép trong [figures/CREDITS.md](evidence/figures/CREDITS.md). [Điều khoản COCO](https://github.com/cocodataset/cocodataset.github.io/blob/master/dataset/termsofuse.htm)

Detector theo protocol là Ultralytics YOLOv8n (`yolov8n.pt`), giấy phép AGPL-3.0; SAHI giấy phép MIT. [Giấy phép YOLOv8](https://github.com/ultralytics/yolov8/blob/main/LICENSE)

**Giới hạn dữ liệu:** COCO không gán nhãn từng người khi đám đông quá đông (gộp thành `iscrowd=1`) và có ảnh bỏ sót nhãn người ở hậu cảnh — ảnh hưởng tới phần kiểm chứng (xem *Phân tích lỗi*).

### Cài đặt và chạy lại

**Môi trường.** Detector (bước 02) chạy trên Google Colab, GPU Tesla T4, với phiên bản trong [requirements.txt](../requirements.txt): `ultralytics==8.4.222`, `sahi==0.14.1`, `torch==2.14.1+cu130`, `pycocotools==2.0.11`. Các bước 03–05 chỉ dùng thư viện chuẩn Python + `pillow`, `matplotlib` (đã chạy lại trên Windows, Python 3.14, pillow 13.0.0, matplotlib 3.11.2). Hằng số protocol nằm trong [src/config.py](../src/config.py) (seed 16, K = 50, 32 px, conf 0,30 / 0,05, IoU 0,50).

**Thứ tự chạy** (từ gốc repo; dữ liệu COCO đặt trong `data/`, cache trong `output/`):

```bash
pip install -r requirements.txt
python src/01_prepare_data.py --reviewer <ten>                      # splits + manifest (seed 16)
python src/02_run_detector.py --splits output/splits.csv --mode both  # cache YOLOv8n + SAHI (GPU)
python src/03a_dev_experiment.py --splits output/splits.csv \
  --gt data/annotations/instances_train2017.json \
  --plain output/preds_plain.json --sahi output/preds_sahi.json      # M3: chọn proposed trên dev
python src/03_score_and_select.py --proposed P1+P2 --splits output/splits.csv \
  --plain output/preds_plain.json --sahi output/preds_sahi.json      # M4: ghi locked_lists.csv -> commit khóa
python src/04_verify.py --lock-commit e13731bc2fb30573acc122cbd29bfd3fb73752f7 \
  --annotations data/annotations/instances_val2017.json \
  --predictions output/preds_plain.json --splits output/splits.csv   # kiểm chứng -> selected.csv
python src/05_report.py --lock-commit e13731bc2fb30573acc122cbd29bfd3fb73752f7 \
  --annotations data/annotations/instances_val2017.json --plain output/preds_plain.json \
  --sahi output/preds_sahi.json --splits output/splits.csv \
  --cases img-885 img-7511 img-136633 img-163057 img-274460 img-272049  # bảng, đường cong, ảnh
python check.py A                                                   # soát định dạng bài nộp
```

Các bước 03–05 là tất định: chạy lại cho cùng file (đã kiểm `locked_lists.csv` trùng từng byte). Test: `python tests/test_utils.py`, `tests/test_m2.py`, `tests/test_select.py`, `python -m unittest discover -s tests` (test của `04_verify.py`).

**Bước chạy lại khi demo:**
- [notebooks/demo.ipynb](../notebooks/demo.ipynb) (demo chính): chạy **trực tiếp** YOLOv8n + SAHI trên 10 ảnh dev (5 có người nhỏ, 5 không, seed 16), tính P1, P2, P1+P2, kiểm chứng bằng nhãn train2017 và vẽ 3 ảnh điểm cao nhất; thiết kế để chạy dưới 2 phút trên Colab GPU, tự cài thư viện còn thiếu.
- [notebooks/demo_cache.ipynb](../notebooks/demo_cache.ipynb) (dự phòng, không cần GPU): phát lại chuỗi điểm → kiểm chứng → vẽ hình trên 10 ảnh **pool** của hai danh sách đã khóa, đọc từ cache; chạy hết **1,4 giây** trên laptop.

### Đối chứng và kết quả

**Điều kiện so sánh.** Cùng pool 1.000 ảnh, cùng K = 50, cùng quy tắc kiểm chứng; đơn vị đếm là **ảnh**. Baseline: chọn ngẫu nhiên, seed 16. Proposed: P1+P2 (chốt trên dev). Ảnh lỗi = có ít nhất một người trong GT cao < 32 px, `iscrowd=0`, không được dự đoán `person` nào khớp với conf ≥ 0,30 và IoU ≥ 0,50 (so khớp tham lam một-một theo conf giảm dần, trên tọa độ ảnh gốc).

**Khóa trước khi kiểm.** Danh sách ghi vào [locked_lists.csv](evidence/locked_lists.csv) và commit `e13731bc2fb30573acc122cbd29bfd3fb73752f7` (2026-11-30 17:15 +07:00, sha256 `9f6cc68d…`) **trước** khi mở nhãn pool. `04_verify.py` và `05_report.py` từ chối chạy nếu file khóa khác bản ở commit đó. Kết quả: [selected.csv](evidence/selected.csv).

**Kết quả chính (K = 50):**

| Cách | Ảnh lỗi / K | Tỷ lệ |
| --- | --- | --- |
| Baseline (ngẫu nhiên, seed 16) | 9/50 | 18% |
| Proposed (P1+P2) | 47/50 | 94% |
| Chênh lệch (proposed − baseline) | — | **+76 điểm %** |

Tham chiếu: tỷ lệ nền của cả pool là 128/1.000 = 12,8%; baseline 18% nằm trong dao động hợp lý của mẫu ngẫu nhiên 50 ảnh.

**Thử thách bổ sung — các cách đã thử và đường cong theo K** (cùng các danh sách đã khóa, [results_curve.csv](evidence/results_curve.csv)):

| Cách | top-10 | top-20 | top-50 | top-100 |
| --- | --- | --- | --- | --- |
| Baseline | 1/10 | 5/20 | 9/50 | 14/100 |
| P1 | 9/10 | 19/20 | 46/50 | 74/100 |
| P2 | 8/10 | 18/20 | 42/50 | 69/100 |
| **P1+P2 (proposed)** | 9/10 | 18/20 | **47/50** | **80/100** |

![Đường cong theo K](evidence/figures/curve_k.png)

Nhận xét: P1 riêng đã rất mạnh; P2 riêng yếu nhất nhưng bổ sung cho P1 — khi K tăng lên 100, P1+P2 giữ được 80% so với 74% của P1. Cả ba cách vượt xa tỷ lệ nền ở mọi K.

**Ảnh minh họa** (xanh lá = người trong GT, nét đứt xanh lá = vùng đám đông `iscrowd`; đỏ = dự đoán conf ≥ 0,30; **vàng = người nhỏ bị bỏ sót**; cam chấm = box lờ mờ của P1; xanh dương nét đứt = người nhỏ chỉ SAHI thấy). Nguồn và giấy phép: [CREDITS.md](evidence/figures/CREDITS.md).

| Ca | Ảnh | Kết quả |
| --- | --- | --- |
| Proposed đúng | [img-885](evidence/figures/img-885.png) | Proposed hạng 3. Khán giả trên khán đài phía sau sân tennis: 5 người nhỏ bị bỏ sót. |
| Proposed đúng | [img-7511](evidence/figures/img-7511.png) | Proposed hạng 10: 10 người nhỏ bị bỏ sót. |
| Baseline đúng | [img-136633](evidence/figures/img-136633.png) | Baseline hạng 6: 3 người nhỏ bị bỏ sót. |
| Proposed sai | [img-163057](evidence/figures/img-163057.png) | Xem *Phân tích lỗi*. |
| Proposed sai | [img-274460](evidence/figures/img-274460.png) | Xem *Phân tích lỗi*. |
| Proposed sai | [img-272049](evidence/figures/img-272049.png) | Xem *Phân tích lỗi*. |

![img-885](evidence/figures/img-885.png)

### Phân tích lỗi và bước tiếp theo

Proposed chọn sai 3/50 ảnh. Nhóm xem lại từng ảnh bằng mắt; **không sửa số liệu chính** theo kết quả xem lại.

1. **[img-163057](evidence/figures/img-163057.png) (hạng 2, P1 = 25, P2 = 8) — người nhỏ nằm trong vùng `iscrowd`.** Ảnh thả diều đông người: COCO gán nhãn 13 người gần, phần người ở xa được gộp vào **một vùng đám đông `iscrowd=1`** (khung nét đứt). Các box lờ mờ của P1 và box SAHI đều rơi vào người thật trong vùng đó, nhưng theo định nghĩa của nhóm (bỏ `iscrowd`) họ không phải mục tiêu → kết quả "sai". Đây là giới hạn của nhãn, không phải phương pháp nhận nhầm.
2. **[img-274460](evidence/figures/img-274460.png) (hạng 13, P2 = 13) — nhãn GT thiếu người ở hậu cảnh + mảnh vỡ SAHI.** COCO gán 13 người ở tiền cảnh; hàng chục người nhỏ đi dạo trên bờ kè phía sau **không được gán nhãn và cũng không có vùng `iscrowd`**, nên không thể tính là bỏ sót. Ngoài ra một số box "chỉ SAHI thấy" (ví dụ quanh tọa độ y ≈ 290–320) là **mảnh cơ thể của người lớn bị cắt tại biên ô 320 px** — SAHI coi nửa trên của người là một người nhỏ. Đây là lỗi thật của P2.
3. **[img-272049](evidence/figures/img-272049.png) (hạng 50, P1 = 2, P2 = 2) — người thật nhưng ảnh không có nhãn người.** Ảnh xe tải ở bảo tàng; COCO không gán người nào. Phóng to góc trái (x ≈ 15–47, y ≈ 224–248) thấy **3 người thật đứng sau máy móc**, detector thấy họ với conf 0,1–0,6. Proposed chọn đúng loại ảnh nhưng GT thiếu nhãn.

**Giới hạn rút ra.**
- Kiểm chứng dựa vào nhãn COCO, vốn không đầy đủ với người nhỏ ở hậu cảnh và đám đông. Hai ca 1 và 3 cho thấy số 47/50 có thể còn **thấp hơn** thực tế; nhãn thiếu cũng khiến baseline bị đếm thiếu, nên chênh lệch cần được xác nhận bằng gán nhãn lại.
- P2 sinh mảnh vỡ tại biên ô SAHI → điểm P2 bị thổi phồng ở ảnh có người lớn cắt ngang ô.
- Dev và pool đều là COCO; chưa kiểm chứng trên dữ liệu đường phố (ví dụ Mapillary Vistas) — nơi người nhỏ phổ biến hơn.

**Bước tiếp theo.**
- Gán nhãn lại thủ công người nhỏ trong vùng `iscrowd` và hậu cảnh cho 100 ảnh của hai danh sách, tính lại chênh lệch với nhãn đầy đủ.
- Lọc box SAHI chạm biên ô (hoặc dùng hậu xử lý ghép box của SAHI chặt hơn), so sánh P2 trước/sau trên dev.
- Khép vòng: đo xem chạy SAHI "cứu" được bao nhiêu % người nhỏ bị sót trong các ảnh đã tìm.

### Demo và đóng góp

**Demo.** Chạy [notebooks/demo.ipynb](../notebooks/demo.ipynb) trên Colab GPU để cho thấy detector + SAHI chạy lại thật trên 10 ảnh dev. Nếu không có GPU, chạy [notebooks/demo_cache.ipynb](../notebooks/demo_cache.ipynb) từ ô 1 đến ô 5 (10 ảnh pool, 1,4 giây): ô 3 in điểm P1/P2 (không dùng nhãn), ô 4 mở nhãn và đếm người nhỏ bị bỏ sót — trên 10 ảnh demo proposed 4/5, baseline 0/5. **Ca sai được giải thích khi demo: `img-163057`** (nằm trong 10 ảnh demo) — điểm P1 = 25 rất cao vì người ở xa thật sự bị bỏ sót, nhưng họ nằm trong vùng `iscrowd=1` của COCO nên không được tính là mục tiêu.

**Đóng góp** (theo commit trên GitHub):

| Thành viên | MSV | Đóng góp thực tế | Minh chứng |
| --- | --- | --- | --- |
| Nguyễn Hữu Lộc (trưởng nhóm) | 2A202603313 | Kế hoạch, phân công, milestone; `utils.py` (IoU, so khớp, `is_failure`), `scoring.py` (P1, P2, kết hợp hạng), thí nghiệm dev `03a`, chọn & khóa danh sách `03`; `05_report.py`, ảnh minh họa, notebook `demo_cache`, phân tích lỗi, ráp báo cáo; duyệt merge | `src/utils.py`, `src/scoring.py`, `src/03a_dev_experiment.py`, `src/03_score_and_select.py`, `src/05_report.py`, commit khóa `e13731b` |
| Lê Minh Thắng | 2A202603292 | Khung báo cáo; `04_verify.py` kiểm chứng sau khóa (kiểm tra commit khóa, quyền, nhãn) kèm test | `src/04_verify.py`, `tests/test_verify.py` |
| Nguyễn Văn Hùng | 2A202603295 | `config.py`, `requirements.txt` (chốt phiên bản trên Colab T4); `02_run_detector.py`, chạy YOLOv8n + SAHI tạo cache 1.300 ảnh; notebook demo chạy trực tiếp detector | `src/config.py`, `src/02_run_detector.py`, `notebooks/demo.ipynb` |
| Nguyễn Văn Nhất | 2A202603278 | `01_prepare_data.py`: chia dev/pool, manifest 1.300 dòng với giấy phép và SHA-256; điền protocol và mục *Dữ liệu và quyền sử dụng* | `src/01_prepare_data.py`, `A/data_manifest.csv` |

Ghi chú: một phần mã và văn bản được soạn với hỗ trợ của trợ lý AI (Claude Code); nhóm đã chạy, kiểm tra kết quả và chịu trách nhiệm về nội dung.
