"""Build the NHOM313 COCO splits and the corresponding rights manifest."""

import argparse
import csv
import hashlib
import json
import shutil
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from random import Random
from urllib.parse import urlsplit
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
SEED = 16
SPLIT_COLUMNS = ("sample_id", "coco_id", "file_name", "role")
MANIFEST_COLUMNS = (
    "sample_id", "source_name", "source_url", "source_version", "source_item_id",
    "access_date", "license_ref", "rights_status", "approved_use",
    "rights_checked_on", "rights_checked_by", "share_allowed", "transformations",
    "checksum", "role", "group_id",
)
CC_LICENSES = {"by", "by-sa", "by-nc", "by-nc-sa", "by-nd", "by-nc-nd"}


def rights(license_entry):
    if not license_entry:
        return "unknown", "review", "review"
    url = license_entry.get("url") or ""
    parts = urlsplit(url)
    path = parts.path.strip("/").split("/")
    if parts.hostname == "creativecommons.org" and len(path) == 3:
        kind, license_name, version = path
        if kind == "licenses" and license_name in CC_LICENSES and version:
            return url, "allowed", "no" if license_name.endswith("-nd") else "yes"
    if license_entry.get("name") == "No known copyright restrictions":
        return url or license_entry["name"], "allowed", "yes"
    return url or license_entry.get("name", "unknown"), "review", "review"


def select(data, split, count):
    with (data / "annotations" / f"instances_{split}.json").open(encoding="utf-8") as source:
        coco = json.load(source)
    images = coco["images"]
    if split == "train2017":
        person = next(category["id"] for category in coco["categories"] if category["name"] == "person")
        people_ids = {annotation["image_id"] for annotation in coco["annotations"]
                      if annotation["category_id"] == person}
        images = [image for image in images if image["id"] in people_ids]
    licenses = {entry["id"]: entry for entry in coco["licenses"]}
    allowed, excluded = [], []
    for image in sorted(images, key=lambda item: item["id"]):
        metadata = rights(licenses.get(image["license"]))
        (allowed if metadata[1] == "allowed" else excluded).append((image, metadata))
    if len(allowed) < count:
        raise ValueError(f"{split}: need {count} eligible images, found {len(allowed)}")
    return Random(SEED).sample(allowed, count), excluded


def image_path(data, split, image):
    path = data / split / image["file_name"]
    if path.is_file() and path.stat().st_size:
        return path
    if split != "train2017":
        raise FileNotFoundError(f"Missing validation image: {path}")

    # Use the HTTPS endpoint of the COCO bucket for the path in coco_url.
    source = urlsplit(image["coco_url"])
    if source.hostname != "images.cocodataset.org" or source.path != f"/{split}/{path.name}":
        raise ValueError(f"Unexpected COCO image URL for {path.name}")
    temporary = path.with_suffix(".jpg.part")
    url = f"https://s3.amazonaws.com/images.cocodataset.org{source.path}"
    with urlopen(url, timeout=60) as response, temporary.open("wb") as target:
        shutil.copyfileobj(response, target)
    temporary.replace(path)
    return path


def write_csv(path, columns, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".csv.tmp")
    with temporary.open("w", newline="", encoding="utf-8") as target:
        writer = csv.writer(target)
        writer.writerow(columns)
        writer.writerows(rows)
    temporary.replace(path)


def prepare(root, reviewer):
    data = root / "data"
    (data / "train2017").mkdir(parents=True, exist_ok=True)
    checked_on = datetime.now(timezone(timedelta(hours=7))).date().isoformat()
    manifest, splits = [], []

    for split, role, count in (("train2017", "dev", 300), ("val2017", "pool", 1000)):
        selected, excluded = select(data, split, count)
        with ThreadPoolExecutor(max_workers=8) as workers:
            paths = list(workers.map(lambda pair: image_path(data, split, pair[0]), selected))
        hashes = {}
        for (image, _), path in zip(selected, paths):
            sample_id = f"img-{image['id']}"
            splits.append((sample_id, image["id"], path.name, role))
            with path.open("rb") as source:
                hashes[image["id"]] = "sha256:" + hashlib.file_digest(source, "sha256").hexdigest()
        for image, (license_ref, rights_status, share_allowed) in selected + excluded:
            coco_id = image["id"]
            sample_id = f"img-{coco_id}"
            checksum = hashes.get(coco_id, "")
            manifest.append((
                sample_id, "COCO", image.get("flickr_url") or image["coco_url"], split,
                coco_id, checked_on if checksum else "", license_ref, rights_status,
                "lab" if checksum else "", checked_on, reviewer, share_allowed, "none",
                checksum, role if checksum else "excluded", sample_id,
            ))
        print(f"{role}: {len(selected)} selected, {len(excluded)} excluded")

    if len({row[0] for row in manifest}) != len(manifest):
        raise ValueError("Duplicate COCO image ID across the manifest")
    write_csv(root / "outputs" / "splits.csv", SPLIT_COLUMNS, splits)
    write_csv(root / "A" / "data_manifest.csv", MANIFEST_COLUMNS, manifest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reviewer", required=True, help="Name or ID of the reviewer")
    args = parser.parse_args()
    prepare(ROOT, args.reviewer)
