"""Hàm dùng chung cho đề A: hình học box và so khớp dự đoán với nhãn gốc (GT).

Quy ước trong toàn repo:
- Box luôn ở dạng [x1, y1, x2, y2] theo pixel ảnh gốc (trái, trên, phải, dưới).
- Box COCO gốc là [x, y, w, h] -> phải đổi bằng xywh_to_xyxy() trước khi dùng.
- Dự đoán có dạng [x1, y1, x2, y2, conf].

Chỉ dùng thư viện chuẩn để ai cũng chạy được, không cần GPU.
"""

from __future__ import annotations

from typing import Sequence

Box = Sequence[float]  # [x1, y1, x2, y2]


def xywh_to_xyxy(box: Box) -> list[float]:
    """Đổi box COCO [x, y, w, h] sang [x1, y1, x2, y2]."""
    x, y, w, h = box
    return [x, y, x + w, y + h]


def box_height(box: Box) -> float:
    """Chiều cao box [x1, y1, x2, y2] (px)."""
    return box[3] - box[1]


def iou(a: Box, b: Box) -> float:
    """Độ chồng IoU giữa hai box [x1, y1, x2, y2]. Trả về 0..1."""
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


def match(
    gt_boxes: Sequence[Box],
    pred_boxes: Sequence[Sequence[float]],
    iou_thr: float = 0.5,
) -> dict[int, int]:
    """So khớp tham lam dự đoán với GT, giống cách đánh giá của COCO.

    - Duyệt dự đoán theo conf giảm dần (dự đoán tự tin nhất được chọn trước).
    - Mỗi dự đoán khớp với GT **chưa được khớp** có IoU lớn nhất, nếu IoU >= iou_thr.
    - Mỗi GT khớp tối đa 1 dự đoán và ngược lại.

    gt_boxes:   danh sách [x1, y1, x2, y2]
    pred_boxes: danh sách [x1, y1, x2, y2, conf]
    Trả về: {chỉ_số_gt: chỉ_số_pred} cho các cặp đã khớp.
    GT không có trong kết quả = bị bỏ sót.
    """
    order = sorted(range(len(pred_boxes)), key=lambda i: -pred_boxes[i][4])
    matched: dict[int, int] = {}
    for p in order:
        best_g, best_iou = -1, iou_thr
        for g, gt in enumerate(gt_boxes):
            if g in matched:
                continue
            v = iou(gt, pred_boxes[p][:4])
            if v >= best_iou:
                best_g, best_iou = g, v
        if best_g >= 0:
            matched[best_g] = p
    return matched
