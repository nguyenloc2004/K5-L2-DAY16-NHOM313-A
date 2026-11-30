"""M4 (Lộc): chấm điểm POOL, chọn danh sách baseline + proposed, ghi file KHÓA.

Script này KHÔNG đọc nhãn GT (không có tham số annotation) -> chạy trên pool
trước khi xem đáp án là hợp lệ. Sau khi chạy: commit + push file khóa, gửi mã
commit cho Thắng chạy 04_verify.py --lock-commit <SHA>.

Chạy (sau khi M3 đã chốt proposed):
    python src/03_score_and_select.py --proposed P1+P2

Đầu ra: A/evidence/locked_lists.csv  (method,rank,sample_id,score)
    baseline  : ngẫu nhiên seed 16, rank 1..N
    proposed  : top-N theo cách đã chốt
    P1, P2, P1+P2 : danh sách phụ (thử thách bổ sung + đường cong theo K)
N = max(K_CURVE) = 100 để vẽ đường cong; 04_verify.py chỉ lấy rank 1..K=50.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from scoring import (  # noqa: E402
    combine_rank_average,
    score_all_p1,
    score_all_p2,
    select_random,
    select_top_k,
)

try:
    import config as C  # noqa: E402

    SEED, K, N_LIST = C.SEED, C.K, max(C.K_CURVE)
    SMALL_H, CONF_OP, CONF_LOW, IOU = C.SMALL_H, C.CONF_OP, C.CONF_LOW, C.IOU_MATCH
except (ImportError, AttributeError):
    SEED, K, N_LIST = 16, 50, 100
    SMALL_H, CONF_OP, CONF_LOW, IOU = 32, 0.30, 0.05, 0.50

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ["method", "rank", "sample_id", "score"]
METHODS = ("P1", "P2", "P1+P2")


def read_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def pool_ids(splits_path: Path, manifest_path: Path) -> list[str]:
    """Ảnh hợp lệ để chọn: role=pool ở cả splits lẫn manifest và rights_status=allowed."""
    man = {r["sample_id"]: r for r in read_csv(manifest_path)}
    ids, dropped = [], []
    for r in read_csv(splits_path):
        if r["role"] != "pool":
            continue
        m = man.get(r["sample_id"])
        if m and m["role"] == "pool" and m["rights_status"] == "allowed":
            ids.append(r["sample_id"])
        else:
            dropped.append(r["sample_id"])
    if dropped:
        print(f"⚠️  Bỏ {len(dropped)} ảnh pool không có trong manifest hoặc chưa rõ quyền, vd {dropped[:3]}")
    return ids


def build_lists(ids, plain, sahi, proposed: str, n: int, seed: int = SEED) -> list[dict]:
    """Tạo mọi danh sách. Không dùng GT."""
    if proposed not in METHODS:
        raise ValueError(f"proposed phải là một trong {METHODS}")
    if n > len(ids):
        raise ValueError(f"Pool chỉ có {len(ids)} ảnh, không đủ chọn {n}")

    p1 = score_all_p1(plain, ids, small_h=SMALL_H, conf_low=CONF_LOW, conf_op=CONF_OP, iou_thr=IOU)
    p2 = score_all_p2(plain, sahi, ids, small_h=SMALL_H, conf_op=CONF_OP, iou_thr=IOU)
    scores = {"P1": p1, "P2": p2, "P1+P2": combine_rank_average(p1, p2)}

    rows = []
    for rank, s in enumerate(select_random(ids, n, seed=seed), 1):
        rows.append({"method": "baseline", "rank": rank, "sample_id": s, "score": 0})
    for method in ("proposed",) + METHODS:
        sc = scores[proposed if method == "proposed" else method]
        for rank, s in enumerate(select_top_k(sc, n), 1):
            rows.append({"method": method, "rank": rank, "sample_id": s, "score": round(sc[s], 6)})
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--proposed", required=True, choices=METHODS, help="cách đã chốt ở M3")
    ap.add_argument("--splits", type=Path, default=ROOT / "outputs/splits.csv")
    ap.add_argument("--manifest", type=Path, default=ROOT / "A/data_manifest.csv")
    ap.add_argument("--plain", type=Path, default=ROOT / "outputs/preds_plain.json")
    ap.add_argument("--sahi", type=Path, default=ROOT / "outputs/preds_sahi.json")
    ap.add_argument("--out", type=Path, default=ROOT / "A/evidence/locked_lists.csv")
    ap.add_argument("--n", type=int, default=N_LIST, help="độ dài mỗi danh sách (>= K)")
    ap.add_argument("--force", action="store_true", help="ghi đè file khóa đã có (CHỈ khi chưa commit khóa)")
    for stream in (sys.stdout, sys.stderr):  # in được tiếng Việt trên Windows
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    a = ap.parse_args(argv)

    if a.out.exists() and not a.force:
        ap.exit(1, f"{a.out} đã tồn tại. Danh sách đã khóa thì KHÔNG được tạo lại.\n"
                   "Nếu chắc chắn chưa commit khóa, chạy lại với --force.\n")
    if a.n < K:
        ap.error(f"--n phải >= K={K}")

    ids = pool_ids(a.splits, a.manifest)
    plain = json.loads(a.plain.read_text(encoding="utf-8"))
    sahi = json.loads(a.sahi.read_text(encoding="utf-8"))
    for name, cache in (("preds_plain.json", plain), ("preds_sahi.json", sahi)):
        miss = [s for s in ids if s not in cache]
        if miss:
            ap.exit(1, f"{name} thiếu {len(miss)} ảnh pool (vd {miss[:3]}). Nhờ Hùng chạy bổ sung.\n")

    rows = build_lists(ids, plain, sahi, a.proposed, a.n)

    a.out.parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    digest = hashlib.sha256(a.out.read_bytes()).hexdigest()

    top = [r for r in rows if r["method"] == "proposed" and r["rank"] <= K]
    n_pos = sum(r["score"] > 0 for r in top)
    print(f"Pool: {len(ids)} ảnh · proposed = {a.proposed} · mỗi danh sách {a.n} ảnh")
    print(f"Top-{K} proposed: {n_pos}/{K} ảnh có điểm > 0")
    if n_pos < K:
        print(f"⚠️  {K - n_pos} ảnh cuối có điểm 0 (xếp theo coco_id) → ghi vào phần giới hạn của báo cáo.")
    print(f"Đã ghi {a.out}  (sha256 {digest[:16]}…)")
    print("\nBƯỚC TIẾP THEO – khóa danh sách (chưa ai được mở nhãn pool):")
    out = a.out.resolve()
    shown = out.relative_to(ROOT).as_posix() if out.is_relative_to(ROOT) else str(out)
    print(f"  git add {shown}")
    print(f'  git commit -m "KHOA DANH SACH: baseline + proposed ({a.proposed}) tren pool, chua xem nhan"')
    print("  git push")
    print("  → gửi mã commit cho Thắng:  python src/04_verify.py --lock-commit <SHA> "
          "--annotations data/annotations/instances_val2017.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
