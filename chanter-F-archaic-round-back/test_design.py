"""Verify the saved F layout's differential tuning against the tested F-sharp layout."""
import copy
import hashlib
import json
import math
import unittest

import chanter_f_archaic_design as design

B = design.B


def geometry(record):
    reference = design.solver.load_json(design.ACOUSTICS / "reference.json")
    g = B.geometry_from_reference(reference, "round")
    B.scale_length(g, record["pipe_len_mm"] / 1000)
    g["holes"] = [
        {"index": h["index"], "z_from_bell_m": h["pos"] * record["pipe_len_mm"] / 1000,
         "diameter_m": h["diameter_mm"] / 1000, "chimney_m": h["chimney_mm"] / 1000}
        for h in record["holes"]
    ]
    design.update_chimneys(g)
    return g


class DifferentialDesignTest(unittest.TestCase):
    def test_standard_hole_size_for_reported_sharp_note(self):
        record = json.loads(design.OUTPUT.read_text())
        g = geometry(record)
        target = next(n["model_hz"] for n in record["notes"] if n["id"] == "c-second")
        frequencies = {}
        for diameter in (6, 5, 4):
            candidate = copy.deepcopy(g)
            candidate["holes"][6]["diameter_m"] = diameter / 1000
            frequencies[diameter] = B.played_modes(
                B.Bore(candidate), {"c-second": [6]}, {"c-second": target}
            )["c-second"]["frequency_hz"]
        shifts = {d: B.cents(frequencies[d], frequencies[6]) for d in (5, 4)}
        self.assertLess(abs(80 + shifts[5]), abs(80 + shifts[4]))
        self.assertLess(abs(80 + shifts[5]), 20)

    def test_scaled_layout_and_modeled_tonic(self):
        baseline_bytes = design.BASELINE.read_bytes()
        baseline = json.loads(baseline_bytes)
        result = json.loads(design.OUTPUT.read_text())
        self.assertEqual(hashlib.sha256(baseline_bytes).hexdigest(), result["baseline_design_sha256"])
        self.assertEqual(len(result["holes"]), 8)
        self.assertEqual([h["pos"] for h in result["holes"]],
                         [h["pos"] for h in baseline["holes"]])
        self.assertEqual([h["diameter_mm"] for h in result["holes"]],
                         [h["diameter_mm"] for h in baseline["holes"]])
        self.assertEqual([h["angle_deg"] for h in result["holes"]],
                         [h["angle_deg"] for h in baseline["holes"]])
        fingering = {n["id"]: n["open_holes"] for n in baseline["notes"]}
        self.assertEqual([n["open_holes"] for n in result["notes"]], list(fingering.values()))
        baseline_targets = {n["id"]: n["model_hz"] for n in baseline["notes"]}
        targets = {n["id"]: n["target_hz"] for n in result["notes"]}
        before = B.played_modes(B.Bore(geometry(baseline)), fingering, baseline_targets)
        after = B.played_modes(B.Bore(geometry(result)), fingering, targets)
        for note in result["notes"]:
            key = note["id"]
            f0, f1 = before[key]["frequency_hz"], after[key]["frequency_hz"]
            with self.subTest(note=key):
                self.assertEqual(note["fitted_reference_deviation_cents"], 100)
                self.assertEqual(note["fitted_response_per_modeled_cent"], 1)
                self.assertEqual(note["fitted_response_method"], "physics-prior")
                self.assertAlmostEqual(f0, note["baseline_model_hz"], delta=0.001)
                self.assertAlmostEqual(f1, note["model_hz"], delta=0.02)
                shift = 1200 * math.log2(f1 / f0)
                self.assertAlmostEqual(shift, note["modeled_shift_cents"], delta=0.05)
                self.assertAlmostEqual(note["error_cents"], 100 + shift, delta=0.05)
                if key == design.TONIC_ID:
                    self.assertAlmostEqual(shift, -100, delta=0.2)


if __name__ == "__main__":
    unittest.main()
