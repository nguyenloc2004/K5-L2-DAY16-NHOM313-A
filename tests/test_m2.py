"""Test M2 (Lộc): is_failure() + điểm P1/P2 + chọn top-K, trên dữ liệu GIẢ.

Chạy:  python tests/test_m2.py
Dữ liệu giả: tests/fixtures/fake_cache.json — 4 ảnh được thiết kế sẵn:
  img-1: 1 người to (được thấy) + 1 người nhỏ chỉ có box lờ mờ conf 0.12 -> LỖI
  img-2: 1 người nhỏ được thấy rõ conf 0.81                              -> không lỗi
  img-3: chỉ có đám đông iscrowd=1 + 1 con chó nhỏ                        -> không lỗi
  img-4: không có nhãn người; SAHI báo 1 người nhỏ (nhận nhầm)            -> không lỗi
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from scoring import (  # noqa: E402
    combine_rank_average,
    rank_normalize,
    score_all_p1,
    score_all_p2,
    score_p1,
    score_p2,
    select_random,
    select_top_k,
)
from utils import gt_people, is_failure, missed_small_people  # noqa: E402

FAKE = json.loads((ROOT / "tests/fixtures/fake_cache.json").read_text(encoding="utf-8"))
GT, PLAIN, SAHI = FAKE["gt"], FAKE["plain"], FAKE["sahi"]
IDS = ["img-1", "img-2", "img-3", "img-4"]


# ---------- is_failure (dùng GT) ----------

def test_is_failure_tren_4_anh_gia():
    got = {s: is_failure(GT[s], PLAIN[s]) for s in IDS}
    assert got == {"img-1": True, "img-2": False, "img-3": False, "img-4": False}


def test_missed_small_people_tra_dung_box():
    assert missed_small_people(GT["img-1"], PLAIN["img-1"]) == [[100, 100, 110, 120]]


def test_gt_people_bo_iscrowd_va_lop_khac():
    assert gt_people(GT["img-3"]) == []


def test_box_lo_mo_duoi_nguong_khong_cuu_duoc():
    # Box conf 0.12 trùng gần khít người nhỏ ở img-1 nhưng < 0.30 -> vẫn là bỏ sót
    assert is_failure(GT["img-1"], PLAIN["img-1"])
    # Nếu hạ ngưỡng hoạt động xuống 0.10 thì box đó được tính -> hết lỗi
    assert not is_failure(GT["img-1"], PLAIN["img-1"], conf_op=0.10)


def test_nguoi_cao_dung_32px_khong_tinh_la_nho():
    anns = [{"category_id": 1, "bbox": [0, 0, 10, 32], "iscrowd": 0}]
    assert not is_failure(anns, [])  # cao đúng 32 -> không "nhỏ" (< 32)
    anns[0]["bbox"][3] = 31.9
    assert is_failure(anns, [])


# ---------- P1 (không dùng GT) ----------

def test_p1_dem_box_luong_lu():
    assert score_all_p1(PLAIN, IDS) == {"img-1": 1, "img-2": 0, "img-3": 1, "img-4": 0}


def test_p1_bo_qua_box_trung_voi_box_tu_tin():
    preds = [[0, 0, 10, 20, 0.9], [0, 0, 10, 20, 0.1]]  # bản trùng sau NMS
    assert score_p1(preds) == 0


def test_p1_bo_qua_box_to():
    assert score_p1([[0, 0, 10, 50, 0.1]]) == 0


# ---------- P2 (không dùng GT) ----------

def test_p2_dem_nguoi_chi_sahi_thay():
    assert score_all_p2(PLAIN, SAHI, IDS) == {"img-1": 1, "img-2": 0, "img-3": 0, "img-4": 1}


def test_p2_box_luong_lu_cua_lan_thuong_khong_tinh_la_da_thay():
    # img-1: lần thường chỉ có box conf 0.12 ở người nhỏ -> coi như KHÔNG thấy
    assert score_p2(PLAIN["img-1"], SAHI["img-1"]) == 1


# ---------- kết hợp & chọn ----------

def test_rank_normalize_hoa_diem_cung_hang():
    r = rank_normalize({"img-1": 5, "img-2": 0, "img-3": 0, "img-4": 9})
    assert r["img-2"] == r["img-3"]
    assert r["img-4"] == 1.0 and r["img-1"] > r["img-2"]


def test_p1_p2_ket_hop_xep_img1_cao_nhat():
    comb = combine_rank_average(score_all_p1(PLAIN, IDS), score_all_p2(PLAIN, SAHI, IDS))
    assert select_top_k(comb, 1) == ["img-1"]


def test_top_k_pha_hoa_theo_coco_id():
    assert select_top_k({"img-30": 1, "img-4": 1, "img-200": 2}, 3) == ["img-200", "img-4", "img-30"]


def test_random_lap_lai_duoc_va_khong_phu_thuoc_thu_tu():
    ids = [f"img-{i}" for i in range(1000)]
    a = select_random(ids, 50, seed=16)
    b = select_random(list(reversed(ids)), 50, seed=16)
    assert a == b and len(set(a)) == 50


# ---------- tính đúng trên dữ liệu giả: precision ----------

def test_precision_tren_du_lieu_gia():
    fail = {s for s in IDS if is_failure(GT[s], PLAIN[s])}
    top2_p1 = select_top_k(score_all_p1(PLAIN, IDS), 2)
    top2_p2 = select_top_k(score_all_p2(PLAIN, SAHI, IDS), 2)
    # P1 chọn img-1 (đúng) + img-3 (sai: box lờ mờ ở vùng đám đông) -> 1/2
    assert top2_p1 == ["img-1", "img-3"] and len(fail & set(top2_p1)) == 1
    # P2 chọn img-1 (đúng) + img-4 (sai: SAHI nhận nhầm) -> 1/2
    assert top2_p2 == ["img-1", "img-4"] and len(fail & set(top2_p2)) == 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_")]
    for name, fn in tests:
        fn()
        print(f"OK   {name}")
    print(f"\n{len(tests)}/{len(tests)} test qua ✔")
