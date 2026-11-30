"""Test tay cho src/utils.py.

Chạy:  python tests/test_utils.py      (không cần cài gì)
Hoặc:  pytest tests/
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from utils import box_height, iou, match, xywh_to_xyxy  # noqa: E402


# ---------- 3 ca IoU bắt buộc của M1 ----------

def test_iou_trung_khit():
    # Hai box giống hệt nhau -> IoU = 1
    assert iou([10, 10, 50, 50], [10, 10, 50, 50]) == 1.0


def test_iou_khong_cham():
    # Hai box tách rời -> IoU = 0
    assert iou([0, 0, 10, 10], [20, 20, 30, 30]) == 0.0


def test_iou_lech_nua():
    # Box B dịch sang phải nửa chiều rộng:
    # giao = 5*10 = 50, hợp = 100 + 100 - 50 = 150 -> IoU = 1/3
    assert math.isclose(iou([0, 0, 10, 10], [5, 0, 15, 10]), 1 / 3)


# ---------- ca biên thêm ----------

def test_iou_chi_cham_canh():
    # Chạm cạnh nhưng không có diện tích giao -> 0
    assert iou([0, 0, 10, 10], [10, 0, 20, 10]) == 0.0


def test_iou_box_suy_bien():
    # Box diện tích 0 không làm chia cho 0
    assert iou([5, 5, 5, 5], [5, 5, 5, 5]) == 0.0


def test_xywh_to_xyxy_va_chieu_cao():
    b = xywh_to_xyxy([100, 50, 12, 30])
    assert b == [100, 50, 112, 80]
    assert box_height(b) == 30


# ---------- so khớp tham lam ----------

def test_match_co_mot_nguoi_bi_sot():
    gt = [[0, 0, 10, 30], [100, 100, 110, 120]]
    preds = [[0, 0, 10, 30, 0.9]]  # chỉ thấy người thứ nhất
    assert match(gt, preds) == {0: 0}  # GT 1 không khớp -> bỏ sót


def test_match_moi_du_doan_chi_khop_mot_gt():
    # Hai GT chồng nhau, một dự đoán -> chỉ khớp 1 GT
    gt = [[0, 0, 10, 10], [1, 0, 11, 10]]
    preds = [[0, 0, 10, 10, 0.8]]
    assert len(match(gt, preds)) == 1


def test_match_uu_tien_du_doan_tu_tin_hon():
    # Hai dự đoán cùng trùng 1 GT -> dự đoán conf cao hơn (chỉ số 1) thắng
    gt = [[0, 0, 10, 10]]
    preds = [[0, 0, 10, 10, 0.4], [0, 0, 10, 10, 0.9]]
    assert match(gt, preds) == {0: 1}


def test_match_iou_duoi_nguong_la_bo_sot():
    # IoU = 1/3 < 0.5 -> không khớp
    assert match([[0, 0, 10, 10]], [[5, 0, 15, 10, 0.9]]) == {}


def test_match_khong_co_du_doan():
    assert match([[0, 0, 10, 10]], []) == {}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # in được tiếng Việt trên Windows
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_")]
    for name, fn in tests:
        fn()
        print(f"OK   {name}")
    print(f"\n{len(tests)}/{len(tests)} test qua ✔")
