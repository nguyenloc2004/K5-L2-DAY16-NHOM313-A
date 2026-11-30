"""Chạy YOLOv8n (thường và SAHI) trên dev/pool để tạo cache dự đoán.

Định dạng đầu ra (outputs/preds_plain.json & outputs/preds_sahi.json):
    {"img-<coco_id>": [[x1, y1, x2, y2, conf], ...], ...}
Chỉ lưu lớp `person` với conf >= CONF_LOW (0.05), tọa độ pixel theo ảnh gốc.
"""

import argparse
import csv
import json
import time
from pathlib import Path
from typing import Callable

import torch
from sahi import AutoDetectionModel
from sahi.predict import get_sliced_prediction
from tqdm import tqdm
from ultralytics import YOLO

try:
    from src.config import (
        CONF_LOW,
        DATA_DIR,
        IMG_SIZE,
        MODEL,
        OUTPUT_DIR,
        PERSON_CLASS_ID,
        SAHI_OVERLAP,
        SAHI_SLICE_H,
        SAHI_SLICE_W,
    )
except ImportError:
    from config import (
        CONF_LOW,
        DATA_DIR,
        IMG_SIZE,
        MODEL,
        OUTPUT_DIR,
        PERSON_CLASS_ID,
        SAHI_OVERLAP,
        SAHI_SLICE_H,
        SAHI_SLICE_W,
    )


def resolve_image_path(role: str, file_name: str) -> Path:
    """Tìm đường dẫn ảnh tương ứng theo role trong splits.csv."""
    if role == "pool":
        candidates = [DATA_DIR / "val2017" / file_name]
    else:
        candidates = [DATA_DIR / "dev" / file_name, DATA_DIR / "train2017" / file_name]

    for path in candidates:
        if path.exists():
            return path
    raise FileNotFoundError(f"Không tìm thấy ảnh {file_name} (role={role}) tại: {candidates}")


def load_json(path: Path) -> dict:
    """Đọc file JSON cache nếu đã tồn tại."""
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def save_json(path: Path, data: dict) -> None:
    """Lưu dict kết quả ra file JSON UTF-8."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def run_detector_loop(
    rows: list[dict],
    out_path: Path,
    predict_fn: Callable[[Path], list[list[float]]],
    desc: str,
    save_every: int,
    overwrite: bool,
) -> None:
    """Chạy detector qua danh sách ảnh, bỏ qua ảnh đã cache và lưu định kỳ."""
    preds = {} if overwrite else load_json(out_path)
    todo = [r for r in rows if r["sample_id"] not in preds]
    t0 = time.time()

    for idx, row in enumerate(tqdm(todo, desc=desc), 1):
        img_path = resolve_image_path(row["role"], row["file_name"])
        preds[row["sample_id"]] = predict_fn(img_path)
        if idx % save_every == 0:
            save_json(out_path, preds)

    save_json(out_path, preds)
    elapsed = time.time() - t0
    print(f"[{desc}] Xong {len(todo)} ảnh mới (tổng {len(preds)} key) trong {elapsed:.1f}s -> {out_path}")


def make_plain_predictor(device: str) -> Callable[[Path], list[list[float]]]:
    """Khởi tạo hàm dự đoán YOLOv8n thường."""
    model = YOLO(MODEL)

    def predict(img_path: Path) -> list[list[float]]:
        res = model.predict(
            str(img_path),
            conf=CONF_LOW,
            classes=[PERSON_CLASS_ID],
            imgsz=IMG_SIZE,
            device=device,
            verbose=False,
        )[0]
        if res.boxes is None or len(res.boxes) == 0:
            return []
        xyxy = res.boxes.xyxy.cpu().tolist()
        confs = res.boxes.conf.cpu().tolist()
        return [
            [float(b[0]), float(b[1]), float(b[2]), float(b[3]), float(c)]
            for b, c in zip(xyxy, confs)
            if float(c) >= CONF_LOW
        ]

    return predict


def make_sahi_predictor(device: str, sahi_model_type: str) -> Callable[[Path], list[list[float]]]:
    """Khởi tạo hàm dự đoán SAHI chia ô 320x320 chồng 20%."""
    sahi_model = AutoDetectionModel.from_pretrained(
        model_type=sahi_model_type,
        model_path=MODEL,
        confidence_threshold=CONF_LOW,
        device=device,
    )

    def predict(img_path: Path) -> list[list[float]]:
        res = get_sliced_prediction(
            str(img_path),
            sahi_model,
            slice_height=SAHI_SLICE_H,
            slice_width=SAHI_SLICE_W,
            overlap_height_ratio=SAHI_OVERLAP,
            overlap_width_ratio=SAHI_OVERLAP,
            verbose=0,
        )
        boxes = []
        for pred in res.object_prediction_list:
            # SAHI trả về toàn bộ lớp COCO nên phải lọc riêng lớp person
            if pred.category.id == PERSON_CLASS_ID and float(pred.score.value) >= CONF_LOW:
                x1, y1, x2, y2 = pred.bbox.to_xyxy()
                boxes.append([float(x1), float(y1), float(x2), float(y2), float(pred.score.value)])
        return boxes

    return predict


def main() -> None:
    parser = argparse.ArgumentParser(description="Tạo cache dự đoán YOLOv8n (thường & SAHI).")
    parser.add_argument("--splits", type=Path, default=OUTPUT_DIR / "splits.csv", help="Đường dẫn file splits.csv")
    parser.add_argument("--role", choices=["dev", "pool", "all"], default="all", help="Lọc tập ảnh cần chạy")
    parser.add_argument("--mode", choices=["plain", "sahi", "both"], default="both", help="Chế độ chạy detector")
    parser.add_argument("--sahi-model-type", default="ultralytics", help="model_type của SAHI (ultralytics hoặc yolov8)")
    parser.add_argument("--overwrite", action="store_true", help="Ghi đè cache cũ thay vì chạy tiếp")
    args = parser.parse_args()

    if not args.splits.exists():
        raise FileNotFoundError(f"Chưa có file splits: {args.splits}")

    with open(args.splits, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if args.role != "all":
        rows = [r for r in rows if r["role"] == args.role]

    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    print(f"Bắt đầu chạy {len(rows)} ảnh | role={args.role} | mode={args.mode} | device={device}")

    if args.mode in ("plain", "both"):
        run_detector_loop(
            rows=rows,
            out_path=OUTPUT_DIR / "preds_plain.json",
            predict_fn=make_plain_predictor(device),
            desc="YOLOv8n plain",
            save_every=100,
            overwrite=args.overwrite,
        )

    if args.mode in ("sahi", "both"):
        run_detector_loop(
            rows=rows,
            out_path=OUTPUT_DIR / "preds_sahi.json",
            predict_fn=make_sahi_predictor(device, args.sahi_model_type),
            desc="YOLOv8n SAHI",
            save_every=50,
            overwrite=args.overwrite,
        )


if __name__ == "__main__":
    main()
