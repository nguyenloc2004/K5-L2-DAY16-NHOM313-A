"""Cấu hình dùng chung cho toàn bộ pipeline (protocol v1 · Day 16 · Đề A)."""

from pathlib import Path

# Đường dẫn thư mục tương đối theo gốc repo (chạy được cả local lẫn Colab)
ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
OUTPUT_DIR = ROOT_DIR / "outputs"
SUBMISSION_DIR = ROOT_DIR / "A"
FIGURES_DIR = SUBMISSION_DIR / "evidence" / "figures"

# Các hằng số cố định của protocol v1 (PLAN.md mục 0)
PROTOCOL_VERSION = "v1"
SEED = 16
K = 50
K_CURVE = [10, 20, 50, 100]
N_DEV = 300
N_POOL = 1000

# Định nghĩa người nhỏ, ngưỡng hoạt động & detector
SMALL_H = 32            # px: box GT có chiều cao < 32 px và iscrowd=0
CONF_OP = 0.30          # ngưỡng tin cậy dùng khi verify bỏ sót
CONF_LOW = 0.05         # ngưỡng thấp để lưu cache phục vụ P1 (near-miss)
IOU_MATCH = 0.50
PERSON_CLASS_ID = 0     # lớp 'person' trong COCO/YOLO
IMG_SIZE = 640
MODEL = "yolov8n.pt"

# Cấu hình SAHI cho P2
SAHI_SLICE_H = 320
SAHI_SLICE_W = 320
SAHI_OVERLAP = 0.2
