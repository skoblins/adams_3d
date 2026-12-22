import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import archaic_compare


class ArchaicComparisonTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = archaic_compare.load_feedback()
        cls.reference = archaic_compare.load_reference(cls.record)

    def test_playing_report_and_open_f_sharp_vent_remain_distinct(self):
        self.assertEqual(self.record["holes_from_top"], [2, 3])
        f, f_vent = archaic_compare.geometry(self.reference, self.record["configurations"]["f_v0_0_2"])
        sharp, sharp_vent = archaic_compare.geometry(self.reference, self.record["configurations"]["f_sharp_v0_1_0"])
        self.assertEqual(f_vent, [])
        self.assertEqual(sharp_vent, [8])
        self.assertEqual(sharp["holes"][8]["diameter_m"], 0.001)
        self.assertEqual(f["holes"][6]["diameter_m"], 0.005)
        self.assertEqual(sharp["holes"][6]["diameter_m"], 0.006)

    def test_2mm_hypothesis_preserves_both_baselines(self):
        before = copy.deepcopy(self.record)
        result = archaic_compare.compare(self.record, self.reference)
        self.assertEqual(self.record, before)
        for key in ("f_v0_0_2", "f_sharp_v0_1_0"):
            self.assertEqual(set(result[key]), {4, 5})
            self.assertGreater(result[key][4]["modeled_shift_cents"], 20)
            self.assertLess(result[key][4]["modeled_shift_cents"], 30)
            self.assertGreater(result[key][5]["modeled_shift_cents"], 15)
            self.assertLess(result[key][5]["modeled_shift_cents"], 22)
        self.assertLess(result["f_sharp_v0_1_0"][4]["distance_from_reed_mm"],
                        result["f_v0_0_2"][4]["distance_from_reed_mm"])

    def test_cad_hash_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "reference.FCStd"
            path.write_bytes(b"saved CAD")
            record = {"configurations": {"f": {
                "cad_file": path.name, "cad_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}}}
            archaic_compare.verify_cad(record, root)
            path.write_bytes(b"changed CAD")
            with self.assertRaisesRegex(ValueError, "CAD snapshot changed"):
                archaic_compare.verify_cad(record, root)

    def test_acoustic_reference_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "reference.json"
            path.write_text("{}")
            with self.assertRaisesRegex(ValueError, "Acoustic reference snapshot changed"):
                archaic_compare.load_reference(self.record, path)

    def test_corrected_report_keeps_its_tested_cad(self):
        correction = json.loads((archaic_compare.HERE / "archaic-f-020-feedback.json").read_text())
        self.assertEqual(correction["corrects"], self.record["id"])
        archaic_compare.verify_cad({"configurations": {"tested": {
            "cad_file": correction["tested_cad_file"], "cad_sha256": correction["tested_cad_sha256"]}}})


if __name__ == "__main__":
    unittest.main()
