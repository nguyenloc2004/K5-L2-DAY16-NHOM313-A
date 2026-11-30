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
