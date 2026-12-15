import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import pitch_feedback


class PitchFeedbackTest(unittest.TestCase):
    def setUp(self):
        self.feedback = {
            "record_type": "archaic_pitch_feedback",
            "schema_version": 1,
            "reference_design_sha256": "design",
            "tested_cad_sha256": "cad",
            "observations": [
                {"id": "trial-1", "source": "every note 100 cents high",
                 "configuration": {"type": "reference"}, "reed_horn_and_playing_conditions": "unknown",
                 "note_deviation_cents": {"all": 100}, "uncertainty_cents": None}
            ],
        }

    def fit(self, record):
        return pitch_feedback.fit(record, ["c", "f"], "design", "cad")

    def test_whole_scale_report_is_one_trial(self):
        result = self.fit(self.feedback)
        self.assertEqual(result["deviation_cents"], {"c": 100, "f": 100})
        self.assertEqual(result["reports_per_note"], {"c": 1, "f": 1})
        self.assertEqual(result["observation_ids"], ["trial-1"])
        self.assertEqual(result["response_per_modeled_cent"], {"c": 1, "f": 1})
        self.assertEqual(result["response_method"], {"c": "physics-prior", "f": "physics-prior"})

    def test_new_note_feedback_updates_only_that_note(self):
        self.feedback["observations"].append(
            {"id": "trial-2", "source": "F 80 cents high",
             "configuration": {"type": "reference"}, "reed_horn_and_playing_conditions": "unknown",
             "note_deviation_cents": {"f": 80}, "uncertainty_cents": None})
        result = self.fit(self.feedback)
        self.assertEqual(result["deviation_cents"], {"c": 100, "f": 90})
        self.assertEqual(result["reports_per_note"], {"c": 1, "f": 2})

    def test_variant_report_learns_a_note_specific_response(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            design = {
                "baseline_design_sha256": "design",
                "notes": [
                    {"id": "c", "baseline_model_hz": 500, "model_hz": 500 * 2 ** (-25 / 1200)},
                    {"id": "f", "baseline_model_hz": 500, "model_hz": 500 * 2 ** (-50 / 1200)},
                ],
            }
            design_bytes = json.dumps(design).encode()
            cad_bytes = b"saved tested CAD"
            (root / "variant.json").write_bytes(design_bytes)
            (root / "variant.FCStd").write_bytes(cad_bytes)
            configuration = {
                "type": "derived", "design_file": "variant.json",
                "design_sha256": hashlib.sha256(design_bytes).hexdigest(),
                "tested_cad_file": "variant.FCStd",
                "tested_cad_sha256": hashlib.sha256(cad_bytes).hexdigest(),
            }
            self.feedback["observations"].append({
                "id": "trial-2", "source": "variant C 75, F 60 cents high",
                "configuration": configuration, "reed_horn_and_playing_conditions": "same reed and horn",
                "note_deviation_cents": {"c": 75, "f": 60}, "uncertainty_cents": None,
            })
            result = pitch_feedback.fit(self.feedback, ["c", "f"], "design", "cad", root)
            self.assertAlmostEqual(result["deviation_cents"]["f"], 100)
            self.assertAlmostEqual(result["response_per_modeled_cent"]["f"], 0.8)
            self.assertEqual(result["response_method"], {"c": "fitted", "f": "fitted"})
            (root / "variant.FCStd").write_bytes(b"modified")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                pitch_feedback.fit(self.feedback, ["c", "f"], "design", "cad", root)

    def test_rejects_bad_reference_or_invalid_reports(self):
        cases = []
        record = copy.deepcopy(self.feedback)
        record["tested_cad_sha256"] = "different"
        cases.append(record)
        record = copy.deepcopy(self.feedback)
        record["reference_design_sha256"] = "different"
        cases.append(record)
        record = copy.deepcopy(self.feedback)
        record["observations"].append(copy.deepcopy(record["observations"][0]))
        cases.append(record)
        for deviations in ({"invalid": 2}, {"all": 100, "f": 99},
                           {"all": float("nan")}, {"all": True}, {"c": 100}):
            record = copy.deepcopy(self.feedback)
            record["observations"][0]["note_deviation_cents"] = deviations
            cases.append(record)
        for record in cases:
            with self.subTest(record=record), self.assertRaises(ValueError):
                self.fit(record)


if __name__ == "__main__":
    unittest.main()
