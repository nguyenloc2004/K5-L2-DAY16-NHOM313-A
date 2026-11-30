"""Synthetic I/O and integration tests; no real COCO/pool GT required.

Run: python -m unittest discover -s tests -v
Includes a call to Loc's real is_failure() on synthetic annotations.
"""

import csv
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
SPEC = importlib.util.spec_from_file_location("verify", ROOT / "src/04_verify.py")
verify = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(verify)


class VerifyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.paths = {key: self.folder / name for key, name in {
            "locked_path": "locked_lists.csv", "annotations_path": "gt.json",
            "predictions_path": "preds_plain.json", "splits_path": "splits.csv",
            "manifest_path": "manifest.csv", "output_path": "selected.csv",
        }.items()}
        self.write_csv("locked_path", ["method", "rank", "sample_id", "score"], [
            ["baseline", 1, "img-1", 0], ["baseline", 2, "img-2", 0],
            ["proposed", 1, "img-1", 3], ["proposed", 2, "img-3", 2],
        ])
        self.write_csv("splits_path", ["sample_id", "coco_id", "file_name", "role"],
                       [[f"img-{i}", i, f"{i:012d}.jpg", "pool"] for i in (1, 2, 3)])
        self.write_csv("manifest_path", ["sample_id", "role", "rights_status"],
                       [[f"img-{i}", "pool", "allowed"] for i in (1, 2, 3)])
        self.coco = {
            "categories": [{"id": 1, "name": "person"}, {"id": 2, "name": "car"}],
            "images": [{"id": i, "file_name": f"{i:012d}.jpg"} for i in (1, 2, 3)],
            "annotations": [
                {"id": 1, "image_id": 1, "category_id": 1, "iscrowd": 0,
                 "bbox": [10, 20, 8, 12]},
                {"id": 2, "image_id": 2, "category_id": 1, "iscrowd": 0,
                 "bbox": [30, 40, 10, 20]},
                # Preserve these annotations; utils must ignore them as targets.
                {"id": 3, "image_id": 3, "category_id": 1, "iscrowd": 1,
                 "bbox": [1, 2, 3, 4]},
                {"id": 4, "image_id": 3, "category_id": 2, "iscrowd": 0,
                 "bbox": [5, 6, 7, 8]},
            ],
        }
        self.predictions = {"img-1": [], "img-2": [[30, 40, 40, 60, 0.9]], "img-3": []}
        self.write_json("annotations_path", self.coco)
        self.write_json("predictions_path", self.predictions)

    def write_csv(self, key, fields, rows):
        with self.paths[key].open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(fields)
            writer.writerows(rows)

    def write_json(self, key, value):
        self.paths[key].write_text(json.dumps(value), encoding="utf-8")

    def run_verify(self, checker):
        return verify.verify(**self.paths, checker=checker, k=2)

    def test_four_rows_and_consistent_overlap(self):
        calls = []

        def synthetic_checker(coco_anns, preds):
            # Explicit fixture answers, NOT a replacement matching algorithm.
            calls.append((coco_anns, preds))
            return {1: True, 2: False, 3: False}[coco_anns[0]["image_id"]]

        rows = self.run_verify(synthetic_checker)
        with self.paths["output_path"].open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            self.assertEqual(reader.fieldnames, verify.FIELDS)
            self.assertEqual(list(reader), [dict(row, rank=str(row["rank"])) for row in rows])
        self.assertEqual([row["verified"] for row in rows], ["true", "false", "true", "false"])
        self.assertEqual(len(calls), 3)  # Four rows, three unique images.
        self.assertEqual(calls[0][0], [self.coco["annotations"][0]])
        self.assertEqual(calls[1][1], self.predictions["img-2"])
        self.assertEqual(calls[2][0], self.coco["annotations"][2:])
        self.assertTrue(all(row["reference"] == verify.REFERENCE for row in rows))

    def test_real_is_failure_integration(self):
        rows = self.run_verify(verify.load_checker())
        self.assertEqual([row["verified"] for row in rows],
                         ["true", "false", "true", "false"])

    def test_missing_predictions_are_not_silent_no_detections(self):
        del self.predictions["img-1"]
        self.write_json("predictions_path", self.predictions)
        with self.assertRaisesRegex(ValueError, "missing prediction cache"):
            self.run_verify(lambda gt, preds: False)
        self.assertFalse(self.paths["output_path"].exists())

    def test_dev_samples_are_rejected(self):
        self.write_csv("manifest_path", ["sample_id", "role", "rights_status"],
                       [["img-1", "dev", "allowed"], ["img-2", "pool", "allowed"],
                        ["img-3", "pool", "allowed"]])
        with self.assertRaisesRegex(ValueError, "role=pool"):
            self.run_verify(lambda gt, preds: False)

    def test_missing_gt_image_is_rejected(self):
        self.coco["images"] = self.coco["images"][1:]
        self.write_json("annotations_path", self.coco)
        with self.assertRaisesRegex(ValueError, "image missing from COCO GT"):
            self.run_verify(lambda gt, preds: False)

    def test_rank_gap_is_rejected(self):
        self.write_csv("locked_path", ["method", "rank", "sample_id", "score"], [
            ["baseline", 1, "img-1", 0], ["baseline", 3, "img-2", 0],
            ["proposed", 1, "img-1", 3], ["proposed", 2, "img-3", 2],
        ])
        with self.assertRaisesRegex(ValueError, "every rank"):
            self.run_verify(lambda gt, preds: False)

    def test_lock_failure_stops_before_loading_checker_or_gt(self):
        with patch.object(verify, "check_lock", side_effect=ValueError("lock mismatch")), \
                patch.object(verify, "load_checker") as load_checker, \
                patch.object(verify, "verify") as pipeline:
            with self.assertRaises(SystemExit) as caught:
                verify.main(["--lock-commit", "fake", "--annotations", "not-read.json"])
            self.assertEqual(caught.exception.code, 1)
            load_checker.assert_not_called()
            pipeline.assert_not_called()


if __name__ == "__main__":
    unittest.main()
