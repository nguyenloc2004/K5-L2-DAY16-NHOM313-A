"""Hàm tính điểm "khả nghi" cho cách đề xuất (proposed) của đề A.

NGUYÊN TẮC: mọi hàm trong file này **không được dùng nhãn GT**. Chúng chỉ nhìn
dự đoán của detector, nên được phép chạy trên pool trước khi khóa danh sách.

Đầu vào là cache của Hùng (MILESTONES.md · "Định dạng file trung gian"):
    preds_plain.json / preds_sahi.json = {"img-<coco_id>": [[x1, y1, x2, y2, conf], ...]}
Chỉ lớp person, conf >= 0.05, tọa độ pixel ảnh gốc.
"""

from __future__ import annotations

import random
from typing import Mapping, Sequence

from utils import box_height, iou

Pred = Sequence[float]  # [x1, y1, x2, y2, conf]


# ---------------------------------------------------------------------------
# P1 · Near-miss: mô hình "thấy lờ mờ" người nhỏ nhưng không dám báo
# ---------------------------------------------------------------------------

def score_p1(
    preds: Sequence[Pred],
    small_h: float = 32,
    conf_low: float = 0.05,
    conf_op: float = 0.30,
    iou_thr: float = 0.50,
) -> int:
    """Đếm box người nhỏ có conf_low <= conf < conf_op (vùng "lưỡng lự").

    Bỏ qua box lưỡng lự trùng (IoU >= iou_thr) với một box đã tự tin (conf >= conf_op):
    người đó đã được phát hiện rồi, box thấp chỉ là bản trùng sót lại sau NMS.
    """
    confident = [p for p in preds if p[4] >= conf_op]
    n = 0
    for p in preds:
        if conf_low <= p[4] < conf_op and box_height(p) < small_h:
            if all(iou(p[:4], c[:4]) < iou_thr for c in confident):
                n += 1
    return n


# ---------------------------------------------------------------------------
# P2 · Chênh lệch khi phóng to (SAHI): người nhỏ chỉ hiện ra khi chia ô
# ---------------------------------------------------------------------------

def score_p2(
    preds_plain: Sequence[Pred],
    preds_sahi: Sequence[Pred],
    small_h: float = 32,
    conf_op: float = 0.30,
    iou_thr: float = 0.50,
) -> int:
    """Đếm người nhỏ SAHI thấy (conf >= conf_op) mà lần chạy thường KHÔNG thấy.

    "Không thấy" = IoU < iou_thr với mọi box thường có conf >= conf_op.
    """
    plain_ok = [p for p in preds_plain if p[4] >= conf_op]
    n = 0
    for s in preds_sahi:
        if s[4] >= conf_op and box_height(s) < small_h:
            if all(iou(s[:4], p[:4]) < iou_thr for p in plain_ok):
                n += 1
    return n


# ---------------------------------------------------------------------------
# Tính điểm cho cả kho + kết hợp + chọn top-K
# ---------------------------------------------------------------------------

def score_all_p1(cache_plain: Mapping[str, Sequence[Pred]], ids: Sequence[str], **kw) -> dict[str, float]:
    """Điểm P1 cho từng sample_id. Ảnh không có trong cache -> 0 (không có dự đoán)."""
    return {s: score_p1(cache_plain.get(s, []), **kw) for s in ids}


def score_all_p2(
    cache_plain: Mapping[str, Sequence[Pred]],
    cache_sahi: Mapping[str, Sequence[Pred]],
    ids: Sequence[str],
    **kw,
) -> dict[str, float]:
    """Điểm P2 cho từng sample_id."""
    return {s: score_p2(cache_plain.get(s, []), cache_sahi.get(s, []), **kw) for s in ids}


def rank_normalize(scores: Mapping[str, float]) -> dict[str, float]:
    """Đổi điểm thành hạng chuẩn hóa trong [0, 1] (cao = khả nghi hơn).

    Các ảnh bằng điểm nhận cùng hạng trung bình, nên hai thang điểm khác nhau
    (P1 đếm box lưỡng lự, P2 đếm box chênh lệch) có thể cộng được với nhau.
    """
    ids = sorted(scores, key=lambda s: scores[s])
    n = len(ids)
    if n <= 1:
        return {s: 0.0 for s in ids}
    out: dict[str, float] = {}
    i = 0
    while i < n:
        j = i
        while j + 1 < n and scores[ids[j + 1]] == scores[ids[i]]:
            j += 1
        avg_rank = (i + j) / 2  # hạng trung bình của nhóm bằng điểm (0-based)
        for t in range(i, j + 1):
            out[ids[t]] = avg_rank / (n - 1)
        i = j + 1
    return out


def combine_rank_average(*score_dicts: Mapping[str, float]) -> dict[str, float]:
    """P1+P2: trung bình hạng chuẩn hóa của nhiều cách tính điểm."""
    ranks = [rank_normalize(d) for d in score_dicts]
    ids = ranks[0].keys()
    return {s: sum(r[s] for r in ranks) / len(ranks) for s in ids}


def _coco_id(sample_id: str) -> int:
    """'img-397133' -> 397133 (dùng để phá hòa tất định)."""
    return int(sample_id.rsplit("-", 1)[1])


def select_top_k(scores: Mapping[str, float], k: int) -> list[str]:
    """Top-K theo điểm giảm dần; hòa điểm -> coco_id nhỏ hơn đứng trước (tất định)."""
    return sorted(scores, key=lambda s: (-scores[s], _coco_id(s)))[:k]


def select_random(ids: Sequence[str], k: int, seed: int = 16) -> list[str]:
    """Baseline: K ảnh ngẫu nhiên, lặp lại được nhờ seed.

    Sắp xếp ids trước khi bốc để kết quả không phụ thuộc thứ tự đọc file.
    """
    return random.Random(seed).sample(sorted(ids, key=_coco_id), k)
