"""Test M4 (Lộc): 03_score_and_select.py trên dữ liệu GIẢ, không cần nhãn thật.

Chạy:  python tests/test_select.py
"""

import csv
import importlib.util
import json
import sys
import tempfile
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
spec = importlib.util.spec_from_file_location("select_mod", ROOT / "src/03_score_and_select.py")
sel = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sel)

N_POOL = 120


def make_fake(folder: Path):
    """120 ảnh pool + 5 ảnh dev; vài ảnh pool có box lờ mờ / SAHI để có điểm."""
    pool = [f"img-{i}" for i in range(1, N_POOL + 1)]
    dev = [f"img-{i}" for i in range(9001, 9006)]
    with open(folder / "splits.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sample_id", "coco_id", "file_name", "role"])
        for s in pool:
            w.writerow([s, s[4:], f"{int(s[4:]):012d}.jpg", "pool"])
        for s in dev:
            w.writerow([s, s[4:], f"{int(s[4:]):012d}.jpg", "dev"])
    with open(folder / "manifest.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sample_id", "role", "rights_status"])
        for s in pool:
            w.writerow([s, "pool", "review" if s == "img-7" else "allowed"])  # img-7 chưa rõ quyền
        for s in dev:
            w.writerow([s, "dev", "allowed"])
    plain, sahi = {}, {}
    for i, s in enumerate(pool + dev, 1):
        plain[s] = [[0, 0, 80, 200, 0.9]]
        sahi[s] = [[0, 0, 80, 200, 0.9]]
        if i % 3 == 0:
            plain[s] += [[100, 100, 110, 120, 0.1]] * 1
        if i % 5 == 0:
            sahi[s].append([200, 100, 210, 125, 0.6])
    plain["img-7"].append([300, 100, 310, 120, 0.2])  # điểm cao nhưng bị loại vì quyền
    (folder / "plain.json").write_text(json.dumps(plain), encoding="utf-8")
    (folder / "sahi.json").write_text(json.dumps(sahi), encoding="utf-8")


def run(folder: Path, *extra):
    args = ["--splits", str(folder / "splits.csv"), "--manifest", str(folder / "manifest.csv"),
            "--plain", str(folder / "plain.json"), "--sahi", str(folder / "sahi.json"),
            "--out", str(folder / "locked.csv"), *extra]
    buf = StringIO()
    with redirect_stdout(buf):
        code = sel.main(args)
    return code, buf.getvalue()


def read(folder: Path):
    with open(folder / "locked.csv", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_dinh_dang_khop_04_verify():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        make_fake(d)
        assert run(d, "--proposed", "P1+P2")[0] == 0
        rows = read(d)
        assert list(rows[0].keys()) == ["method", "rank", "sample_id", "score"]
        assert Counter(r["method"] for r in rows) == {m: 100 for m in ("baseline", "proposed", "P1", "P2", "P1+P2")}
        for m in ("baseline", "proposed"):
            ranks = [int(r["rank"]) for r in rows if r["method"] == m]
            ids = [r["sample_id"] for r in rows if r["method"] == m]
            assert ranks == list(range(1, 101)) and len(set(ids)) == 100


def test_chi_chon_anh_pool_co_quyen():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        make_fake(d)
        run(d, "--proposed", "P1")
        ids = {r["sample_id"] for r in read(d)}
        assert "img-7" not in ids                        # rights_status=review
        assert not any(s.startswith("img-900") for s in ids)  # ảnh dev


def test_proposed_trung_voi_danh_sach_phu_da_chon():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        make_fake(d)
        run(d, "--proposed", "P2")
        rows = read(d)
        prop = [r["sample_id"] for r in rows if r["method"] == "proposed"]
        p2 = [r["sample_id"] for r in rows if r["method"] == "P2"]
        assert prop == p2
        top_scores = [float(r["score"]) for r in rows if r["method"] == "proposed"][:5]
        assert all(s > 0 for s in top_scores)


def test_lap_lai_duoc():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        make_fake(d)
        run(d, "--proposed", "P1+P2")
        first = (d / "locked.csv").read_bytes()
        run(d, "--proposed", "P1+P2", "--force")
        assert (d / "locked.csv").read_bytes() == first


def test_khong_ghi_de_file_khoa():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        make_fake(d)
        run(d, "--proposed", "P1")
        try:
            run(d, "--proposed", "P2")
        except SystemExit as e:
            assert e.code == 1
        else:
            raise AssertionError("phải từ chối ghi đè khi không có --force")


def test_khong_co_tham_so_nhan_gt():
    # Bảo đảm script không thể đọc đáp án: không có tham số annotation nào
    src = (ROOT / "src/03_score_and_select.py").read_text(encoding="utf-8")
    options = [ln for ln in src.splitlines() if "add_argument(" in ln]
    assert options and not any("annot" in ln or "gt" in ln.lower().split('"')[1] for ln in options)
    assert "is_failure" not in src and "from utils" not in src


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_")]
    for name, fn in tests:
        fn()
        print(f"OK   {name}")
    print(f"\n{len(tests)}/{len(tests)} test qua ✔")
