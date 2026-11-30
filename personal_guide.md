# Hướng dẫn cá nhân · Lab Day 16 · Đề A

> Tài liệu này tóm tắt và "dịch" lại các README trong thư mục `A/ … E/` thành các bước làm cụ thể.
> Nhóm đã **chốt đề A**; các thư mục B–E đã xoá (bản gốc vẫn còn trong file zip).
> Kế hoạch làm từng bước nằm ở [PLAN.md](PLAN.md).
> Cuối file có **script kiểm tra** để tự soát lỗi trước khi nộp.

---

## Mục lục

1. [Bức tranh tổng thể: lab này bắt mình làm gì?](#1-bức-tranh-tổng-thể)
2. [Cấu trúc thư mục và ý nghĩa từng file](#2-cấu-trúc-thư-mục)
3. [Quy trình chung 8 bước (áp dụng cho mọi đề)](#3-quy-trình-chung-8-bước)
4. Hướng dẫn chi tiết từng đề
   - [Đề A · Tìm ảnh có người nhỏ bị bỏ sót](#đề-a--tìm-ảnh-có-người-nhỏ-bị-bỏ-sót)
5. [Viết báo cáo (Khung báo cáo nộp bài)](#5-viết-báo-cáo)
6. [Script tự kiểm tra trước khi nộp](#6-script-tự-kiểm-tra)
7. [Lỗi hay gặp & checklist cuối](#7-lỗi-hay-gặp--checklist-cuối)

---

## 1. Bức tranh tổng thể

Cả 5 đề đều xoay quanh **một ý tưởng duy nhất**: *làm việc với dữ liệu (data-centric AI) một cách có kiểm chứng*.

Mỗi đề đều có cùng một "khung thí nghiệm":

```
          cùng một KHO DỮ LIỆU (pool)
                 │
     ┌───────────┴───────────┐
 BASELINE (đối chứng)    PROPOSED (cách của nhóm)
 cách đơn giản/ngẫu nhiên  cách thông minh hơn
     │                       │
     └───────────┬───────────┘
          KIỂM CHỨNG (verify) bằng nhãn gốc / bằng mắt
                 │
     SO SÁNH bằng con số có tử số / mẫu số
```

| Đề | Bài toán một câu | Đơn vị đếm | Chỉ số chính |
|---|---|---|---|
| **A** | Tìm thêm ảnh có *người nhỏ* mà detector bỏ sót | ảnh | tỷ lệ ảnh có lỗi, chênh lệch điểm % |
| **B** | Gõ mô tả tình huống hiếm → tìm ảnh/clip đúng | ảnh hoặc clip | precision@K |
| **C** | Chọn K=15–25 ảnh sao cho *đa dạng* nhất | ảnh | số cảnh, số cặp gần trùng, tỷ lệ mẫu khó |
| **D** | Đếm "số cảnh thật" sau khi gộp ảnh gần trùng → biết thiếu gì | cảnh | số cảnh thiếu ở mỗi ô điều kiện |
| **E** | Chuyển nhãn bộ dữ liệu A sang quy tắc bộ dữ liệu B | nhãn (annotation) | tỷ lệ ca biên khớp kỳ vọng |

**Điều người chấm quan tâm nhất** (rút ra từ README):
1. So sánh **công bằng**: cùng kho, cùng K, cùng quy tắc kiểm.
2. Kết quả **có bằng chứng**: mỗi con số đều truy được về dòng CSV.
3. **Quyền dữ liệu** được ghi rõ.
4. Có **phân tích ca sai** – không chỉ khoe kết quả tốt.
5. **Chạy lại được** (seed, phiên bản thư viện, lệnh).

> 💡 Không cần kết quả "đẹp". Proposed thua baseline vẫn được, miễn là đo đúng và giải thích được tại sao.

---

## 2. Cấu trúc thư mục

```
lab16/
├── K5-L2-Day16-Mau-Nop-Bai-A-E-v02.zip   ← bản gốc, giữ lại để khôi phục nếu lỡ sửa hỏng
├── A/  B/  C/  D/  E/                     ← mỗi đề một thư mục mẫu
│   ├── README.md          ← đề bài + KHUNG BÁO CÁO (bạn điền báo cáo vào cuối file này)
│   ├── submission.json    ← cấu hình thí nghiệm (protocol)
│   ├── data_manifest.csv  ← "sổ hộ khẩu" của mọi mẫu dữ liệu dùng trong bài
│   └── evidence/          ← các bảng bằng chứng (khác nhau theo đề)
```

| File | Nó là gì (nói dễ hiểu) |
|---|---|
| `submission.json` | "Tờ khai thí nghiệm": kho nào, baseline là gì, proposed là gì, K bao nhiêu, kiểm bằng cách nào. |
| `data_manifest.csv` | Mỗi mẫu (ảnh/clip) xuất hiện ở bất kỳ bảng evidence nào **phải có 1 dòng ở đây**: lấy từ đâu, giấy phép gì, ai kiểm quyền, thuộc tập nào. |
| `evidence/*.csv` | Kết quả thật: danh sách đã chọn, cặp ảnh đã so, nhãn đã chuyển… |
| `README.md` | Phần cuối "Khung báo cáo nộp bài" là chỗ bạn viết báo cáo. |

### Bảng giải nghĩa các cột của `data_manifest.csv`

| Cột | Điền gì | Ví dụ |
|---|---|---|
| `sample_id` | Mã **nhóm tự đặt**, dùng để nối với evidence | `img-001` |
| `source_name` | Tên bộ dữ liệu | `COCO-2017` |
| `source_url` | Link trang chủ dữ liệu | `https://cocodataset.org` |
| `source_version` | Phiên bản | `val2017` |
| `source_item_id` | Mã gốc ở nguồn (tên file / id) | `000000397133` |
| `access_date` | Ngày tải (YYYY-MM-DD) | `2026-11-30` |
| `license_ref` | Giấy phép | `CC-BY-4.0` |
| `rights_status` | `allowed` / `review` / `blocked` | `allowed` |
| `approved_use` | Mục đích được phép | `lab` |
| `rights_checked_on` | Ngày kiểm quyền | `2026-11-30` |
| `rights_checked_by` | Ai kiểm (tên/mã thành viên) | `TV2` |
| `share_allowed` | Được chia sẻ ảnh gốc trong báo cáo không: `yes`/`no`/`review` | `review` |
| `transformations` | Đã biến đổi gì | `none`, `resize-640`, `frame-every-1s` |
| `checksum` | Hash file (có thể để trống, nhưng nên có) | `sha256:ab12…` |
| `role` | `train`/`dev`/`pool`/`test`/`excluded` | `pool` |
| `group_id` | ⚠️ Ở đây là mã **cảnh / chuyến / video**, KHÔNG phải mã nhóm học viên | `scene-03` |

> ⚠️ Hai chữ `group_id` khác nghĩa:
> - trong `submission.json` → mã **nhóm học viên** (vd `NHOM-07`)
> - trong `data_manifest.csv` → mã **cảnh/video** gom các ảnh liên quan (vd `seq-0005`), hoặc `unknown`.

**Quy tắc quyền dữ liệu:** mẫu nào `rights_status` không phải `allowed` → đặt `role=excluded`. Ảnh nào `share_allowed` khác `yes` → **không** dán ảnh gốc vào báo cáo công khai (dùng ảnh mờ, ảnh crop đã được phép, hoặc chỉ mô tả bằng chữ + tọa độ).

---

## 3. Quy trình chung 8 bước

Áp dụng cho mọi đề. Ước lượng thời gian cho nhóm 3–4 người làm trong 1 ngày.

| # | Việc | Thời gian | Kết quả |
|---|---|---|---|
| 1 | Chọn đề, chia vai | 15' | Biết ai làm gì |
| 2 | Đọc README của đề, viết 1 câu "giả thuyết" | 15' | Giả thuyết |
| 3 | Chọn dữ liệu + kiểm quyền | 45' | Dữ liệu tải về + ghi chú giấy phép |
| 4 | Chia tập: `dev` (để nghĩ/tinh chỉnh phương pháp) tách khỏi `pool` | 20' | Danh sách id theo role |
| 5 | **Điền & khóa `submission.json` TRƯỚC khi chạy** | 15' | Protocol cố định |
| 6 | Chạy baseline + proposed → xuất danh sách | 1–2h | CSV evidence (chưa có cột verified) |
| 7 | Kiểm chứng (verify) → điền `verified` / `near_duplicate`… | 1h | CSV evidence hoàn chỉnh |
| 8 | Tính số liệu, viết báo cáo, chạy script kiểm tra, nộp | 1h | Bài nộp |

### Chia vai gợi ý (4 người)

- **TV1 – Dữ liệu & quyền**: tải dữ liệu, điền `data_manifest.csv`, kiểm giấy phép.
- **TV2 – Baseline + code chung**: notebook, seed, chạy baseline.
- **TV3 – Proposed**: nghiên cứu tài liệu, cài phương pháp của nhóm.
- **TV4 – Kiểm chứng & báo cáo**: verify kết quả (lý tưởng là người **không** viết proposed → khách quan hơn), tính số, viết báo cáo, demo.

### Nguyên tắc "mù" khi kiểm chứng (rất quan trọng)

1. Chạy cả hai phương pháp → chốt danh sách K mẫu mỗi bên → **lưu file, không sửa nữa**.
2. Sau đó mới mở nhãn gốc / xem ảnh để điền `verified`.
3. Nếu một mẫu có mặt ở cả hai danh sách → dùng **cùng một kết quả** verify.

Lý do: nếu nhìn nhãn rồi mới chọn thì "ăn gian", kết quả không còn ý nghĩa.

### Chuẩn bị môi trường (gợi ý)

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
pip install pandas numpy pillow scikit-learn matplotlib tqdm
# Cho đề A:
pip install ultralytics pycocotools sahi     # detector, nhãn COCO, chia ô (P2)
pip install open_clip_torch                  # nếu dùng P3 (CLIP)
pip freeze > requirements.txt                  # ghi phiên bản để báo cáo "Cài đặt và chạy lại"
```

Luôn đặt seed ở đầu notebook:

```python
import random, numpy as np
SEED = 16
random.seed(SEED); np.random.seed(SEED)
```

---

## 4. Hướng dẫn chi tiết từng đề

### Đề A · Tìm ảnh có người nhỏ bị bỏ sót

**Hiểu đề trong 1 câu:** Detector hay bỏ sót người ở xa (nhỏ). Nhóm tìm cách chọn ra K ảnh sao cho **nhiều ảnh nhất** chứa ca bỏ sót đó, rồi so với việc chọn ngẫu nhiên K ảnh.

#### Bộ công cụ gợi ý
- **Dữ liệu:** COCO 2017 (nhãn CC BY 4.0; ảnh là ảnh Flickr với nhiều giấy phép khác nhau → `share_allowed=review` trừ khi bạn kiểm từng ảnh).
  - `dev` = ~200 ảnh lấy từ `train2017` (để nhóm thử/tinh chỉnh ý tưởng).
  - `pool` = ~1000 ảnh ngẫu nhiên từ `val2017` (seed cố định).
- **Detector:** YOLOv8n (`ultralytics`) hoặc Faster R-CNN của `torchvision`. Ghi tên + phiên bản.

#### Định nghĩa (điền vào `target_failure` và `verification_rule`)
- **Người nhỏ**: box người trong nhãn gốc có chiều cao < 32 px (hoặc diện tích < 32×32, giống định nghĩa "small" của COCO). Bỏ qua box `iscrowd=1`.
- **Bỏ sót**: không có dự đoán `person` nào có confidence ≥ 0.30 **và** IoU ≥ 0.50 với box người nhỏ đó.
- **Ảnh có lỗi mục tiêu** (`verified=true`): có ≥ 1 người nhỏ bị bỏ sót.

#### Baseline vs Proposed
- **Baseline:** `random.sample(pool_ids, K)` với `seed=16`.
- **Proposed (gợi ý dễ làm, không dùng nhãn):** chạy detector với ngưỡng rất thấp (0.05). Đếm số box `person` **nhỏ** có confidence nằm giữa 0.05 và 0.30 — tức là "mô hình thấy lờ mờ nhưng không dám báo". Ảnh càng nhiều box kiểu này càng xếp hạng cao. Lấy top-K.
  - Ý tưởng khác: dùng ảnh bỏ sót trong `dev` làm mẫu, tìm ảnh tương tự trong `pool` bằng embedding CLIP.

```python
from ultralytics import YOLO
model = YOLO("yolov8n.pt")

def near_miss_score(path):
    r = model.predict(path, conf=0.05, classes=[0], verbose=False)[0]
    xyxy, conf = r.boxes.xyxy.cpu().numpy(), r.boxes.conf.cpu().numpy()
    h = xyxy[:, 3] - xyxy[:, 1]
    return int(((h < 32) & (conf < 0.30)).sum())

scores = {sid: near_miss_score(paths[sid]) for sid in pool_ids}
proposed = sorted(pool_ids, key=lambda s: -scores[s])[:K]
```

#### Kiểm chứng (chỉ làm SAU khi chốt 2 danh sách)

```python
def iou(a, b):
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0, x2 - x1) * max(0, y2 - y1)
    union = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - inter
    return inter / union if union > 0 else 0

def has_missed_small_person(gt_boxes, pred_boxes, pred_conf):
    preds = [p for p, c in zip(pred_boxes, pred_conf) if c >= 0.30]
    for g in gt_boxes:                    # g = [x1,y1,x2,y2], đã lọc person, iscrowd=0
        if g[3] - g[1] < 32 and all(iou(g, p) < 0.5 for p in preds):
            return True
    return False
```

#### Điền file
`evidence/selected.csv` — 2K dòng:
```csv
method,rank,sample_id,verified,reference
baseline,1,img-0412,false,README.md#doi-chung-va-ket-qua
...
proposed,1,img-0077,true,README.md#doi-chung-va-ket-qua
```

#### Báo kết quả
- Baseline: `a/K`, Proposed: `b/K`, chênh lệch = `(b/K − a/K) × 100` **điểm phần trăm**.
- Nếu baseline = 0 → chỉ báo chênh lệch, không báo "gấp bao nhiêu lần".
- Minh họa **≥ 3 ảnh** (đúng hoặc sai), vẽ box GT (xanh) và box dự đoán (đỏ). Nếu ảnh không được phép chia sẻ → crop/che hoặc mô tả bằng tọa độ.

**K gợi ý:** 20–50.

---

## 5. Viết báo cáo

Viết thẳng vào cuối `README.md` của đề, thay các đoạn `[...]`. Khung + gợi ý nội dung:

### Vấn đề và nghiên cứu
- Phạm vi: "Chúng tôi xét … trên … ảnh của …".
- Giả thuyết: "Cách X sẽ tìm/chọn được nhiều … hơn ngẫu nhiên vì …".
- **≥ 1 tài liệu kỹ thuật đáng tin cậy** (paper, docs chính thức). Gợi ý:
  - A: bài báo COCO (Lin et al., 2014 – định nghĩa small object); tài liệu Ultralytics.
  - A: SAHI – Slicing Aided Hyper Inference (Akyon et al., 2022) cho vật nhỏ.
  - A: CLIP (Radford et al., 2021) nếu dùng tìm ảnh tương tự.
  - A: Active learning / uncertainty sampling (Settles, 2009 – survey).
- Lý do chọn phương pháp (1–2 câu).

### Dữ liệu và quyền sử dụng
Nguồn, giấy phép, số mẫu theo `role`, số cảnh, cách tách `dev` khỏi `pool`, giới hạn (vd: chỉ ảnh ban ngày).

### Cài đặt và chạy lại
```
Python 3.11, torch 2.x, ultralytics 8.x (xem requirements.txt)
1. python prepare_data.py --seed 16
2. Chạy notebook lab16.ipynb từ ô 1 đến ô N
3. Ô "Demo" chạy lại toàn bộ trên 5 ảnh trong ~1 phút
```

### Đối chứng và kết quả
Bảng số liệu **có tử số/mẫu số**, đơn vị đếm, đường dẫn tới `evidence/...csv`.

### Phân tích lỗi và bước tiếp theo
≥ 1 ca sai cụ thể (id mẫu + vì sao sai + sửa thế nào / kiểm tiếp thế nào).

### Demo và đóng góp
| Thành viên | Việc |
|---|---|
| TV1 | Dữ liệu, manifest, kiểm quyền |
| TV2 | … |
Bước đã demo + giải thích 1 ca sai khi demo.

---

## 6. Script tự kiểm tra

Đã lưu sẵn thành [check.py](check.py). Chạy: `python check.py A`.

```python
import csv, json, sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")   # để in tiếng Việt trên terminal Windows
d = Path(sys.argv[1])
warn = []
def rows(name):
    with open(d / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))

sub = json.loads((d / "submission.json").read_text(encoding="utf-8"))
p, track = sub["protocol"], sub["track"]
if not sub["group_id"]: warn.append("submission.group_id đang trống")
if sub["status"] not in ("completed", "partial"): warn.append("status nên là completed hoặc partial")
for key in ("pool", "split_rule", "verification_rule"):
    if not p.get(key): warn.append(f"protocol.{key} đang trống")
if not p["baseline"]["name"] or not p["proposed"]["name"]: warn.append("Thiếu tên baseline/proposed")

man = {r["sample_id"]: r for r in rows("data_manifest.csv")}
for s, r in man.items():
    if r["rights_status"] not in ("allowed", "review", "blocked"): warn.append(f"{s}: rights_status sai")
    if r["share_allowed"] not in ("yes", "no", "review"): warn.append(f"{s}: share_allowed sai")
    if r["role"] not in ("train", "dev", "pool", "test", "excluded"): warn.append(f"{s}: role sai")
    if r["rights_status"] != "allowed" and r["role"] != "excluded": warn.append(f"{s}: chưa rõ quyền nhưng không excluded")
    if not r["group_id"]: warn.append(f"{s}: group_id trống (dùng unknown nếu chưa biết)")

def need(s, where):
    if s not in man: warn.append(f"{where}: {s} không có trong data_manifest.csv")

if track in "ABC":
    sel, k = rows("evidence/selected.csv"), p.get("k")
    by, verdict = defaultdict(list), {}
    for r in sel:
        by[r["method"]].append(r); need(r["sample_id"], "selected")
        if r["sample_id"] in man and man[r["sample_id"]]["role"] != "pool": warn.append(f"{r['sample_id']}: không thuộc pool")
        if r["verified"] not in ("true", "false"): warn.append(f"{r['sample_id']}: verified phải true/false")
        if verdict.setdefault(r["sample_id"], r["verified"]) != r["verified"]:
            warn.append(f"{r['sample_id']}: hai danh sách cho kết quả verify khác nhau")
    for m in ("baseline", "proposed"):
        ranks = sorted(int(r["rank"]) for r in by[m])
        if k and ranks != list(range(1, k + 1)): warn.append(f"{m}: rank chưa đủ 1..{k} (đang có {len(ranks)})")
        n = sum(r["verified"] == "true" for r in by[m])
        print(f"{m}: {n}/{len(by[m])} = {n / max(1, len(by[m])):.1%}")
    if track == "C":
        ids = {m: {r["sample_id"] for r in by[m]} for m in by}
        cnt, dup, seen = defaultdict(int), defaultdict(int), set()
        for r in rows("evidence/pairs.csv"):
            m, a, b = r["method"], r["left_id"], r["right_id"]
            if a not in ids.get(m, ()) or b not in ids.get(m, ()): warn.append(f"pairs: {a},{b} không cùng danh sách {m}")
            key = (m, *sorted((a, b)))
            if key in seen: warn.append(f"pairs: cặp {a},{b} bị ghi 2 lần")
            seen.add(key); cnt[m] += 1; dup[m] += r["near_duplicate"] == "true"
        for m in ("baseline", "proposed"):
            scenes = {r["scene_id"] for r in by[m]} - {"unknown"}
            print(f"{m}: {len(scenes)} cảnh, gần trùng {dup[m]}/{cnt[m]} cặp đã kiểm")

elif track == "D":
    quota = {r["cell_id"]: int(r["target"]) for r in rows("evidence/quota.csv")}
    obs = rows("evidence/observations.csv")
    imgs, scenes = defaultdict(set), defaultdict(set)
    for r in obs:
        need(r["sample_id"], "observations")
        if r["cell_id"] != "unknown" and r["cell_id"] not in quota: warn.append(f"cell {r['cell_id']} chưa có trong quota.csv")
        imgs[r["cell_id"]].add(r["sample_id"])
        if r["scene_id"] != "unknown": scenes[r["cell_id"]].add(r["scene_id"])
    for c, t in quota.items():
        print(f"{c}: {len(imgs[c])} ảnh, {len(scenes[c])} cảnh, mục tiêu {t}, thiếu {max(0, t - len(scenes[c]))}")
    print("unknown:", len(imgs["unknown"]), "mẫu")
    for r in rows("evidence/pairs.csv"):
        need(r["left_id"], "pairs"); need(r["right_id"], "pairs")
        if r["grouped"] == "true" and r["near_duplicate"] == "false": print("Gộp sai:", r["left_id"], r["right_id"])

elif track == "E":
    tol = p.get("tolerance_px") or 0
    targets = {r["target_class"] for r in rows("evidence/mapping.csv") if r["target_class"]}
    if len(targets) < 2: warn.append("mapping.csv cần ít nhất 2 lớp đích")
    ann = defaultdict(dict)
    for r in rows("evidence/annotations.csv"):
        need(r["sample_id"], "annotations"); ann[r["annotation_id"]][r["method"]] = r
        if r["status"] == "converted" and r["ignore"] == "false" and not all(r[c] for c in ("x1", "y1", "x2", "y2")):
            warn.append(f"{r['annotation_id']}/{r['method']}: converted nhưng thiếu tọa độ")
    def same(a, e):
        if (a["status"], a["target_class"], a["ignore"]) != (e["status"], e["target_class"], e["ignore"]): return False
        for c in ("x1", "y1", "x2", "y2"):
            if bool(a[c]) != bool(e[c]) or (a[c] and abs(float(a[c]) - float(e[c])) > tol): return False
        return True
    hit, total = defaultdict(int), 0
    for aid, m in ann.items():
        if not {"baseline", "proposed"} <= m.keys(): warn.append(f"{aid}: thiếu dòng baseline hoặc proposed")
        keys = {(r["sample_id"], r["source_class"], r["width"], r["height"]) for r in m.values()}
        if len(keys) > 1: warn.append(f"{aid}: sample_id/source_class/width/height không đồng nhất")
        if "expected" in m and {"baseline", "proposed"} <= m.keys():
            total += 1
            for meth in ("baseline", "proposed"): hit[meth] += same(m[meth], m["expected"])
    for meth in ("baseline", "proposed"): print(f"{meth}: khớp ca biên {hit[meth]}/{total}")

print("\n".join(["", "CẢNH BÁO:"] + warn) if warn else "\nKhông phát hiện lỗi định dạng ✔")
```

> Script chỉ soát **định dạng và tính nhất quán**, không chấm nội dung. Dùng số in ra để đối chiếu với bảng trong báo cáo.

---

## 7. Lỗi hay gặp & checklist cuối

### Lỗi hay gặp
1. ❌ Đổi tên file hoặc tiêu đề cột CSV → ✅ giữ nguyên y hệt mẫu.
2. ❌ Sửa `schema` / `track` trong JSON → ✅ chỉ điền các ô trống.
3. ❌ Ghi `True`/`TRUE`/`1` → ✅ chỉ `true` / `false` (chữ thường).
4. ❌ Mẫu trong evidence nhưng không có trong manifest → ✅ mỗi `sample_id` dùng ở evidence đều phải có 1 dòng manifest.
5. ❌ Mẫu trong `selected.csv` có `role=dev` → ✅ phải là `pool`.
6. ❌ Dùng ảnh trong `dev` để tinh chỉnh rồi lại đem đánh giá → ✅ `dev` và `pool` tách rời (và tách theo **cảnh**, không chỉ theo ảnh).
7. ❌ Xem nhãn trước khi chốt danh sách → ✅ chốt rồi mới verify.
8. ❌ Báo "tăng 200%" → ✅ báo `a/K` vs `b/K` và chênh lệch **điểm phần trăm**.
9. ❌ Lưu CSV bằng Excel thành ANSI làm hỏng tiếng Việt → ✅ lưu **UTF-8** (pandas: `df.to_csv(path, index=False, encoding="utf-8")`).
10. ❌ Dán ảnh gốc khi `share_allowed=no` → ✅ chỉ dán khi `yes`.
11. ❌ Báo cáo chỉ có kết quả tốt → ✅ phải có ≥ 1 ca sai/giới hạn.

### Checklist trước khi nộp
- [ ] `submission.json`: `group_id` = mã nhóm, `status` = `completed`/`partial`, mọi trường protocol đã điền.
- [ ] `data_manifest.csv`: đủ dòng cho mọi mẫu dùng ở evidence; quyền đã kiểm; mẫu chưa rõ quyền → `excluded`.
- [ ] Các file `evidence/` đầy đủ, đúng giá trị cho phép.
- [ ] Chạy `python check.py <Đề>` không còn cảnh báo (hoặc cảnh báo đã giải thích trong báo cáo).
- [ ] Số trong báo cáo **khớp** số script in ra.
- [ ] Báo cáo đủ 6 mục; có ≥ 1 tài liệu tham khảo; có ca sai; có bảng đóng góp.
- [ ] Có ≥ 3 ảnh minh họa đúng/sai (chỉ dùng ảnh `share_allowed=yes`).
- [ ] Có `requirements.txt` + seed + lệnh chạy lại; có 1 bước demo chạy nhanh.
- [ ] Repo/notebook để **chế độ người chấm xem được**; README, JSON, CSV nằm cùng bài nộp.
- [ ] Xem thông báo Lab Coach về kênh nộp, deadline, ai gửi link.

---
