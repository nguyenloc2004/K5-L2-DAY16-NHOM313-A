"""M5: bảng kết quả, đường cong theo K và ảnh minh họa (chạy SAU commit khóa).

Chạy từ gốc repo:
    python src/05_report.py --lock-commit <SHA> \
        --annotations data/annotations/instances_val2017.json

Đầu ra (trong A/evidence/):
    results_curve.csv          method,k,hits,precision cho mọi danh sách đã khóa
    figures/curve_k.png        tỷ lệ ảnh lỗi theo K
    figures/<sample_id>.png    ảnh minh họa (chỉ ảnh share_allowed=yes)
    figures/CREDITS.md         nguồn + giấy phép từng ảnh minh họa
Chú thích màu ảnh minh họa:
    xanh lá  = người trong GT          đỏ    = dự đoán conf >= 0.30
    vàng     = người nhỏ bị bỏ sót     cam   = box lờ mờ của P1 (0.05 <= conf < 0.30)
    xanh dương = người nhỏ chỉ SAHI thấy (P2)
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import config as C  # noqa: E402
from utils import box_height, gt_people, iou, is_failure, missed_small_people  # noqa: E402

EVID = ROOT / "A" / "evidence"
FIG = EVID / "figures"
LIST_ORDER = ["baseline", "proposed", "P1", "P2", "P1+P2"]


def load_verify_module():
    spec = importlib.util.spec_from_file_location("verify", ROOT / "src/04_verify.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def curve(locked, fails, ks):
    lists = defaultdict(list)
    for r in sorted(locked, key=lambda r: int(r["rank"])):
        lists[r["method"]].append(r["sample_id"])
    rows = []
    for m in [m for m in LIST_ORDER if m in lists]:
        for k in ks:
            if k <= len(lists[m]):
                hits = len(fails & set(lists[m][:k]))
                rows.append({"method": m, "k": k, "hits": hits, "precision": round(hits / k, 4)})
    return rows


def plot_curve(rows, base_rate, out):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(6.4, 4))
    style = {"baseline": ("#888888", "o", "-"), "proposed": ("#d62728", "s", "-"),
             "P1": ("#ff7f0e", "^", "--"), "P2": ("#1f77b4", "v", "--"), "P1+P2": ("#2ca02c", "D", ":")}
    for m in LIST_ORDER:
        pts = [(r["k"], r["precision"] * 100) for r in rows if r["method"] == m]
        if not pts or m == "P1+P2":  # P1+P2 trùng proposed -> không vẽ hai lần
            continue
        c, mk, ls = style[m]
        label = "proposed (P1+P2)" if m == "proposed" else m
        ax.plot(*zip(*pts), color=c, marker=mk, linestyle=ls, label=label)
    ax.axhline(base_rate * 100, color="#888888", linewidth=0.8, linestyle=":",
               label=f"tỷ lệ nền pool ({base_rate:.1%})")
    ax.set_xlabel("K (số ảnh được chọn)")
    ax.set_ylabel("% ảnh có người nhỏ bị bỏ sót")
    ax.set_ylim(0, 100)
    ax.set_xticks(sorted({r["k"] for r in rows}))
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    ax.set_title("Tỷ lệ ảnh lỗi trong top-K (pool COCO val2017, 1000 ảnh)")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


def draw_case(img_path, anns, plain, sahi, title, out):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.patches as patches
    import matplotlib.pyplot as plt
    from PIL import Image

    im = Image.open(img_path).convert("RGB")
    fig, ax = plt.subplots(figsize=(im.width / 80, im.height / 80))
    ax.imshow(im)
    ax.axis("off")

    def box(b, color, lw=1.2, ls="-"):
        ax.add_patch(patches.Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1],
                                       fill=False, edgecolor=color, linewidth=lw, linestyle=ls))

    for g in gt_people(anns):
        box(g, "#00e000", 1.0)
    for a in anns:
        if a["category_id"] == 1 and a.get("iscrowd"):
            x, y, w, h = a["bbox"]
            box([x, y, x + w, y + h], "#00e000", 1.0, "--")
    confident = [p for p in plain if p[4] >= C.CONF_OP]
    for p in confident:
        box(p, "#ff2020", 1.0)
    for p in plain:
        if C.CONF_LOW <= p[4] < C.CONF_OP and box_height(p) < C.SMALL_H and \
                all(iou(p[:4], c[:4]) < C.IOU_MATCH for c in confident):
            box(p, "#ff9900", 1.0, ":")
    for s in sahi:
        if s[4] >= C.CONF_OP and box_height(s) < C.SMALL_H and \
                all(iou(s[:4], c[:4]) < C.IOU_MATCH for c in confident):
            box(s, "#1e90ff", 1.0, "--")
    for m in missed_small_people(anns, plain):
        pad = 3
        box([m[0] - pad, m[1] - pad, m[2] + pad, m[3] + pad], "#ffee00", 2.2)
    ax.set_title(title, fontsize=9)
    fig.tight_layout(pad=0.2)
    fig.savefig(out, dpi=110)
    plt.close(fig)


def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lock-commit", required=True)
    ap.add_argument("--annotations", type=Path, required=True)
    ap.add_argument("--locked", type=Path, default=EVID / "locked_lists.csv")
    ap.add_argument("--selected", type=Path, default=EVID / "selected.csv")
    ap.add_argument("--plain", type=Path, default=C.OUTPUT_DIR / "preds_plain.json")
    ap.add_argument("--sahi", type=Path, default=C.OUTPUT_DIR / "preds_sahi.json")
    ap.add_argument("--splits", type=Path, default=C.OUTPUT_DIR / "splits.csv")
    ap.add_argument("--manifest", type=Path, default=ROOT / "A/data_manifest.csv")
    ap.add_argument("--images", type=Path, default=C.DATA_DIR / "val2017")
    ap.add_argument("--cases", nargs="*", default=[],
                    help="sample_id cần vẽ minh họa (mặc định: tự chọn ca đúng/sai)")
    a = ap.parse_args(argv)

    # 0. Chỉ được xem nhãn pool khi file khóa khớp commit khóa
    sha = load_verify_module().check_lock(a.locked, a.lock_commit)
    print(f"Lock {a.lock_commit[:7]} OK (sha256 {sha[:16]}…)")

    splits = {r["sample_id"]: r for r in read_csv(a.splits) if r["role"] == "pool"}
    manifest = {r["sample_id"]: r for r in read_csv(a.manifest)}
    plain = json.loads(a.plain.read_text(encoding="utf-8"))
    sahi = json.loads(a.sahi.read_text(encoding="utf-8"))
    coco = json.loads(a.annotations.read_text(encoding="utf-8"))
    images = {im["id"]: im for im in coco["images"]}
    gt = defaultdict(list)
    for ann in coco["annotations"]:
        gt[ann["image_id"]].append(ann)
    anns = {s: gt[int(r["coco_id"])] for s, r in splits.items()}

    # 1. Đáp án cho toàn pool (sau khóa)
    fails = {s for s in splits if is_failure(anns[s], plain[s])}
    base = len(fails) / len(splits)
    print(f"Tỷ lệ nền pool: {len(fails)}/{len(splits)} = {base:.1%}")

    # 2. Đối chiếu với selected.csv của 04_verify (phải khớp)
    for r in read_csv(a.selected):
        if (r["verified"] == "true") != (r["sample_id"] in fails):
            raise SystemExit(f"Lệch với selected.csv ở {r['sample_id']}")

    # 3. Đường cong theo K
    rows = curve(read_csv(a.locked), fails, C.K_CURVE)
    with open(EVID / "results_curve.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["method", "k", "hits", "precision"], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    FIG.mkdir(parents=True, exist_ok=True)
    plot_curve(rows, base, FIG / "curve_k.png")

    by = {(r["method"], r["k"]): r for r in rows}
    b, p = by["baseline", C.K], by["proposed", C.K]
    print(f"\n| Cách | Ảnh lỗi / {C.K} | Tỷ lệ |\n|---|---|---|")
    print(f"| Baseline (ngẫu nhiên, seed {C.SEED}) | {b['hits']}/{C.K} | {b['precision']:.0%} |")
    print(f"| Proposed (P1+P2) | {p['hits']}/{C.K} | {p['precision']:.0%} |")
    print(f"| Chênh lệch | — | {(p['precision'] - b['precision']) * 100:+.0f} điểm % |")
    print("\nĐường cong theo K:")
    for m in LIST_ORDER:
        print(m.ljust(9), "  ".join(f"@{k}: {by[m, k]['hits']}/{k}" for k in C.K_CURVE if (m, k) in by))

    # 4. Ảnh minh họa
    sel = read_csv(a.selected)
    cases = a.cases or (
        [r["sample_id"] for r in sel if r["method"] == "proposed" and r["verified"] == "true"][:2]
        + [r["sample_id"] for r in sel if r["method"] == "proposed" and r["verified"] == "false"]
    )
    credits = ["# Nguồn ảnh minh họa\n",
               "Ảnh từ COCO 2017 (val2017), nhãn COCO CC BY 4.0. Ảnh gốc thuộc tác giả trên Flickr, "
               "dùng theo giấy phép ghi bên dưới; khung bao do NHOM313 vẽ thêm.\n",
               "| File | Ảnh COCO | Ảnh gốc (Flickr) | Giấy phép |", "|---|---|---|---|"]
    ranks = {(r["method"], r["sample_id"]): r for r in sel}
    for s in cases:
        m = manifest[s]
        if m["share_allowed"] != "yes":
            print(f"Bỏ qua {s}: share_allowed={m['share_allowed']}")
            continue
        im = images[int(splits[s]["coco_id"])]
        tag = []
        for meth in ("proposed", "baseline"):
            if (meth, s) in ranks:
                r = ranks[meth, s]
                tag.append(f"{meth} #{r['rank']} → {'ĐÚNG (có người nhỏ bị sót)' if r['verified'] == 'true' else 'SAI (không có người nhỏ bị sót)'}")
        n_miss = len(missed_small_people(anns[s], plain[s]))
        title = f"{s} · " + " · ".join(tag) + f" · bỏ sót {n_miss}"
        draw_case(a.images / im["file_name"], anns[s], plain[s], sahi[s], title, FIG / f"{s}.png")
        credits.append(f"| [{s}.png]({s}.png) | {im['coco_url']} | {im.get('flickr_url', '')} | {m['license_ref']} |")
        print(f"Đã vẽ figures/{s}.png")
    (FIG / "CREDITS.md").write_text("\n".join(credits) + "\n", encoding="utf-8")
    print(f"\nĐã ghi {EVID / 'results_curve.csv'}, {FIG / 'curve_k.png'}, {FIG / 'CREDITS.md'}")


if __name__ == "__main__":
    main()
