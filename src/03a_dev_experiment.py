"""M3 (Lộc): thử các cách chọn ảnh trên DEV và chọn ra proposed chính.

Chỉ chạy trên ảnh role=dev (được xem nhãn). KHÔNG chạy trên pool.

Chạy thật (khi đã có dữ liệu của Nhất + cache của Hùng):
    python src/03a_dev_experiment.py \
        --splits outputs/splits.csv \
        --gt data/annotations/instances_train2017.json \
        --plain outputs/preds_plain.json \
        --sahi outputs/preds_sahi.json \
        --out outputs/dev_results.csv

Chạy thử trên dữ liệu giả (không cần gì):
    python src/03a_dev_experiment.py --demo
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from scoring import (  # noqa: E402
    combine_rank_average,
    score_all_p1,
    score_all_p2,
    select_random,
    select_top_k,
)
from utils import is_failure  # noqa: E402

# Lấy hằng số từ config.py của Hùng nếu đã có, không thì dùng protocol v1.
try:
    import config as C  # noqa: E402

    SEED, SMALL_H, CONF_OP, CONF_LOW, IOU = C.SEED, C.SMALL_H, C.CONF_OP, C.CONF_LOW, C.IOU_MATCH
    K = C.K
except (ImportError, AttributeError):
    SEED, SMALL_H, CONF_OP, CONF_LOW, IOU = 16, 32, 0.30, 0.05, 0.50
    K = 50

ROOT = Path(__file__).resolve().parents[1]
# Thứ tự ưu tiên khi hòa: cách đơn giản hơn đứng trước.
METHOD_ORDER = ["P1", "P2", "P1+P2"]


def load_dev_ids(splits_path: Path) -> list[str]:
    with open(splits_path, encoding="utf-8", newline="") as f:
        return [r["sample_id"] for r in csv.DictReader(f) if r["role"] == "dev"]


def load_gt_for(gt_path: Path, ids: list[str]) -> dict[str, list[dict]]:
    """Đọc annotation COCO, chỉ giữ ảnh thuộc ids. Trả về {sample_id: [ann, ...]}."""
    wanted = {int(s.rsplit("-", 1)[1]): s for s in ids}
    data = json.loads(gt_path.read_text(encoding="utf-8"))
    gt: dict[str, list[dict]] = defaultdict(list)
    for a in data["annotations"]:
        s = wanted.get(a["image_id"])
        if s is not None:
            gt[s].append(a)
    return {s: gt.get(s, []) for s in ids}  # ảnh không có annotation -> []


def run(ids, gt, plain, sahi, ks):
    th = dict(small_h=SMALL_H, conf_op=CONF_OP)

    # 1. Đáp án trên dev: ảnh nào thật sự có người nhỏ bị bỏ sót?
    fails = {s for s in ids if is_failure(gt[s], plain.get(s, []), iou_thr=IOU, **th)}
    n, nf = len(ids), len(fails)
    print(f"Dev: {n} ảnh, {nf} ảnh lỗi thật → tỷ lệ nền {nf}/{n} = {nf / n:.1%}")
    if nf / n < 0.05:
        print("⚠️  Tỷ lệ nền < 5%: cân nhắc tăng pool (PLAN.md mục 4) TRƯỚC khi khóa danh sách.")

    # 2. Điểm của từng cách (không dùng GT)
    p1 = score_all_p1(plain, ids, small_h=SMALL_H, conf_low=CONF_LOW, conf_op=CONF_OP, iou_thr=IOU)
    p2 = score_all_p2(plain, sahi, ids, iou_thr=IOU, **th)
    rankings = {
        "random": select_random(ids, max(ks), seed=SEED),
        "P1": select_top_k(p1, max(ks)),
        "P2": select_top_k(p2, max(ks)),
        "P1+P2": select_top_k(combine_rank_average(p1, p2), max(ks)),
    }

    # 3. Đếm số ảnh lỗi trong top-K
    rows = []
    for m, ranked in rankings.items():
        for k in ks:
            hits = len(fails & set(ranked[:k]))
            rows.append({"method": m, "k": k, "hits": hits, "precision": round(hits / k, 4)})
    return rows, nf, n


def print_table(rows, ks):
    by = {(r["method"], r["k"]): r for r in rows}
    methods = list(dict.fromkeys(r["method"] for r in rows))
    print("\n" + "cách".ljust(8) + "".join(f"top-{k}".rjust(16) for k in ks))
    for m in methods:
        cells = "".join(f"{by[m, k]['hits']}/{k} ({by[m, k]['precision']:.0%})".rjust(16) for k in ks)
        print(m.ljust(8) + cells)


def pick_best(rows, k):
    """Proposed = precision@k cao nhất; hòa thì chọn cách đơn giản hơn."""
    cand = [r for r in rows if r["k"] == k and r["method"] in METHOD_ORDER]
    return max(cand, key=lambda r: (r["precision"], -METHOD_ORDER.index(r["method"])))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--splits", type=Path)
    ap.add_argument("--gt", type=Path, help="instances_train2017.json (dev lấy từ train2017)")
    ap.add_argument("--plain", type=Path)
    ap.add_argument("--sahi", type=Path)
    ap.add_argument("--out", type=Path, default=ROOT / "outputs/dev_results.csv")
    ap.add_argument("--ks", type=int, nargs="+", default=[10, 20, 50])
    ap.add_argument("--demo", action="store_true", help="chạy trên tests/fixtures/fake_cache.json")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    if a.demo:
        fake = json.loads((ROOT / "tests/fixtures/fake_cache.json").read_text(encoding="utf-8"))
        ids, gt, plain, sahi = list(fake["gt"]), fake["gt"], fake["plain"], fake["sahi"]
        ks = [1, 2]
        print("== CHẾ ĐỘ DEMO (dữ liệu giả, 4 ảnh) ==")
    else:
        missing = [n for n in ("splits", "gt", "plain", "sahi") if getattr(a, n) is None]
        if missing:
            ap.error("thiếu tham số: " + ", ".join("--" + m for m in missing) + " (hoặc dùng --demo)")
        ids = load_dev_ids(a.splits)
        gt = load_gt_for(a.gt, ids)
        plain = json.loads(a.plain.read_text(encoding="utf-8"))
        sahi = json.loads(a.sahi.read_text(encoding="utf-8"))
        ks = a.ks
        lost = [s for s in ids if s not in plain]
        if lost:
            print(f"⚠️  {len(lost)} ảnh dev không có trong preds_plain.json (coi như không có dự đoán), vd {lost[:3]}")

    rows, _, _ = run(ids, gt, plain, sahi, ks)
    print_table(rows, ks)

    k_main = K if K in ks else max(ks)  # protocol: chọn theo precision@K (K=50)
    best = pick_best(rows, k_main)
    rnd = next(r for r in rows if r["method"] == "random" and r["k"] == k_main)
    diff = (best["precision"] - rnd["precision"]) * 100
    print(f"\n→ Đề xuất chọn proposed = {best['method']} "
          f"({best['hits']}/{k_main} so với random {rnd['hits']}/{k_main}, chênh {diff:+.0f} điểm %)")
    print("  Nhớ: báo cả nhóm, ghi tên vào submission.json, KHÔNG thử lại trên pool.")

    if not a.demo:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        with open(a.out, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["method", "k", "hits", "precision"])
            w.writeheader()
            w.writerows(rows)
        print(f"  Đã ghi {a.out}")


if __name__ == "__main__":
    main()
