"""M2: read locked selections, COCO GT and plain YOLO cache; write evidence.

Integration contract to confirm with Loc at M3:
    utils.is_failure(gt_people, preds) -> bool
    gt_people: non-crowd person boxes [x1, y1, x2, y2], original pixels.
    preds: person predictions [x1, y1, x2, y2, confidence], original pixels.
Small-height filtering, confidence filtering and matching belong to utils.

Real pool verification requires --lock-commit before any GT is opened.
Run from the repository root, for example:
    python src/04_verify.py --lock-commit <SHA> \
        --annotations data/annotations/instances_val2017.json
"""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
FIELDS = ["method", "rank", "sample_id", "verified", "reference"]
METHODS = ("baseline", "proposed")
REFERENCE = "A/README.md#doi-chung-va-ket-qua"


def read_csv(path, required):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not set(required).issubset(reader.fieldnames or []):
            raise ValueError(f"{path}: required columns: {', '.join(required)}")
        return list(reader)


def check_lock(locked_path, commit):
    """Check the input matches the tracked lock at a commit in this branch."""
    subprocess.run(
        ["git", "merge-base", "--is-ancestor", commit, "HEAD"],
        cwd=ROOT, check=True, capture_output=True,
    )
    committed = subprocess.run(
        ["git", "show", f"{commit}:A/evidence/locked_lists.csv"],
        cwd=ROOT, check=True, capture_output=True,
    ).stdout
    # Git may check out CRLF on Windows; compare canonical LF content.
    current = Path(locked_path).read_bytes().replace(b"\r\n", b"\n")
    committed = committed.replace(b"\r\n", b"\n")
    if current != committed:
        raise ValueError("Lock input differs from A/evidence/locked_lists.csv at the lock commit")
    return hashlib.sha256(committed).hexdigest()


def load_checker():
    try:
        from utils import is_failure
    except ImportError as exc:
        raise RuntimeError(
            "Missing src/utils.py or is_failure(). Confirm Loc's "
            "is_failure(gt_people, preds) interface before real verification."
        ) from exc
    return is_failure


def verify(locked_path, annotations_path, predictions_path, splits_path,
           manifest_path, output_path, *, checker, k=50):
    """I/O pipeline; caller must check the lock before using real pool GT.

Tests inject a synthetic checker. Production uses Loc's utils.is_failure().
Only baseline/proposed ranks 1..k are written; supplementary lists stay intact.
"""
    if k < 1:
        raise ValueError("k must be positive")
    locked = read_csv(locked_path, ["method", "rank", "sample_id", "score"])
    selected = []
    for method in METHODS:
        candidates = [row for row in locked if row["method"] == method]
        ranks = [int(row["rank"]) for row in candidates]
        ids = [row["sample_id"] for row in candidates]
        if (any(rank < 1 for rank in ranks) or len(set(ranks)) != len(ranks)
                or len(set(ids)) != len(ids)):
            raise ValueError(f"{method}: duplicate sample/rank or invalid rank")
        rows = sorted((row for row in candidates if int(row["rank"]) <= k),
                      key=lambda row: int(row["rank"]))
        if [int(row["rank"]) for row in rows] != list(range(1, k + 1)):
            raise ValueError(f"{method}: need every rank from 1 to {k}")
        selected.extend(rows)

    splits = {}
    for row in read_csv(splits_path, ["sample_id", "coco_id", "file_name", "role"]):
        if row["sample_id"] in splits:
            raise ValueError(f"Duplicate split sample: {row['sample_id']}")
        splits[row["sample_id"]] = row
    manifest = {}
    for row in read_csv(manifest_path, ["sample_id", "role", "rights_status"]):
        if row["sample_id"] in manifest:
            raise ValueError(f"Duplicate manifest sample: {row['sample_id']}")
        manifest[row["sample_id"]] = row

    sample_ids = list(dict.fromkeys(row["sample_id"] for row in selected))
    coco_ids = {}
    for sid in sample_ids:
        if sid not in splits or sid not in manifest:
            raise ValueError(f"{sid}: missing from splits/manifest")
        if splits[sid]["role"] != "pool" or manifest[sid]["role"] != "pool":
            raise ValueError(f"{sid}: selected samples must have role=pool")
        if manifest[sid]["rights_status"] != "allowed":
            raise ValueError(f"{sid}: rights_status must be allowed")
        coco_id = int(splits[sid]["coco_id"])
        if sid != f"img-{coco_id}":
            raise ValueError(f"{sid}: expected img-<coco_id>")
        coco_ids[sid] = coco_id

    with Path(predictions_path).open(encoding="utf-8-sig") as stream:
        predictions = json.load(stream)
    for sid in sample_ids:
        if sid not in predictions:
            raise ValueError(f"{sid}: missing prediction cache entry (use [] for no detections)")
        for pred in predictions[sid]:
            if (len(pred) != 5 or not all(math.isfinite(float(v)) for v in pred)
                    or pred[2] < pred[0] or pred[3] < pred[1]
                    or not 0 <= pred[4] <= 1):
                raise ValueError(f"{sid}: invalid [x1,y1,x2,y2,confidence] prediction")

    with Path(annotations_path).open(encoding="utf-8-sig") as stream:
        coco = json.load(stream)
    person_ids = {cat["id"] for cat in coco["categories"] if cat["name"] == "person"}
    if len(person_ids) != 1:
        raise ValueError("COCO annotations must define exactly one person category")
    images = {image["id"]: image for image in coco["images"]}
    gt_by_image = {coco_id: [] for coco_id in coco_ids.values()}
    for sid, coco_id in coco_ids.items():
        if coco_id not in images:
            raise ValueError(f"{sid}: image missing from COCO GT")
        if images[coco_id]["file_name"] != splits[sid]["file_name"]:
            raise ValueError(f"{sid}: COCO file name differs from splits")
    for ann in coco["annotations"]:
        if (ann["image_id"] not in gt_by_image
                or ann["category_id"] not in person_ids or ann.get("iscrowd", 0) != 0):
            continue
        x, y, width, height = ann["bbox"]
        if (not all(math.isfinite(float(v)) for v in (x, y, width, height))
                or width <= 0 or height <= 0):
            raise ValueError(f"Annotation {ann.get('id')}: invalid COCO bbox")
        gt_by_image[ann["image_id"]].append([x, y, x + width, y + height])

    # Evaluate each image once, even if it occurs in both methods.
    verdicts = {}
    for sid in sample_ids:
        result = checker(gt_by_image[coco_ids[sid]], predictions[sid])
        if result not in (True, False):
            raise ValueError(f"{sid}: is_failure() must return a boolean")
        verdicts[sid] = bool(result)
    evidence = [
        {"method": row["method"], "rank": int(row["rank"]),
         "sample_id": row["sample_id"],
         "verified": "true" if verdicts[row["sample_id"]] else "false",
         "reference": REFERENCE}
        for row in selected
    ]
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with Path(output_path).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(evidence)
    return evidence


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--lock-commit", required=True, help="Lock commit SHA sent by Loc")
    parser.add_argument("--locked", type=Path, default=ROOT / "A/evidence/locked_lists.csv")
    parser.add_argument("--annotations", type=Path, required=True, help="COCO instances_val2017.json")
    parser.add_argument("--predictions", type=Path, default=ROOT / "outputs/preds_plain.json")
    parser.add_argument("--splits", type=Path, default=ROOT / "outputs/splits.csv")
    parser.add_argument("--manifest", type=Path, default=ROOT / "A/data_manifest.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "A/evidence/selected.csv")
    args = parser.parse_args(argv)
    try:
        lock_hash = check_lock(args.locked, args.lock_commit)
        checker = load_checker()
        evidence = verify(args.locked, args.annotations, args.predictions,
                          args.splits, args.manifest, args.output, checker=checker)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError,
            subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Verification stopped: {exc}\n")
    print(f"Lock commit: {args.lock_commit}; sha256 (LF): {lock_hash}")
    for method in METHODS:
        rows = [row for row in evidence if row["method"] == method]
        hits = sum(row["verified"] == "true" for row in rows)
        print(f"{method}: {hits}/{len(rows)} = {hits / len(rows):.1%}")
    print(f"Written: {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
