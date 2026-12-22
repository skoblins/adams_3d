import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import capture
import data


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model, cls.configurations, observations = data.load_dataset()
        cls.report = observations[0]

    def test_custom_note_round_trip_preserves_unknown_tuning(self):
        report = data.loads(json.dumps(self.report))
        custom = next(n for n in report["notes"] if n["id"] == "b-h-between")
        self.assertEqual(custom["label"], "B/H-between")
        self.assertEqual(custom["intent"], "preserve_intentional_custom_interval")
        self.assertIsNone(custom["frequency"]["value"])
        self.assertIsNone(custom["hole_open"])
        self.assertEqual(report["raw_note_sequence"][6], "B/H")
        data.validate_record(report)

    def test_closed_fingering_pitch_trends_and_variants(self):
        trend = next(r for r in data.load_dataset()[2] if r.get("fingering_system") == "closed")
        data.validate_observations([self.report, trend], self.configurations)
        reading = {"pressure_category": "high", "frequency":
                   {"value": 290.0, "unit": "Hz", "uncertainty": 1.0, "evidence": "measured"},
                   "pressure": {"value": None, "unit": "Pa", "uncertainty": None, "evidence": "unknown"}}
        for mutate, message in (
            (lambda r: r["notes"][1]["hole_open"].__setitem__(5, True), "at most one hole"),
            (lambda r: r.update(variants=["reed"]), "variants"),
            (lambda r: r["notes"][0]["readings"].append(dict(reading, pressure_category=None)), "pressure category"),
            (lambda r: r["drones"].append(dict(r["drones"][0])), "Drone IDs"),
        ):
            with self.subTest(message=message):
                report = copy.deepcopy(trend)
                report["notes"][0]["readings"] = [reading]
                mutate(report)
                with self.assertRaisesRegex(ValueError, message):
                    data.validate_observations([self.report, report], self.configurations)

    def test_categories_cannot_become_physical_measurements(self):
        for change in (
            {"pressure_category": "easy"},
            {"airflow_category": 1},
            {"pressure": {"value": 1000, "unit": "Pa", "uncertainty": None, "evidence": "unknown"}},
            {"airflow": {"value": 1, "unit": "L/min", "uncertainty": None, "evidence": "assumed"}},
        ):
            with self.subTest(change=change):
                report = copy.deepcopy(self.report)
                report.update(change)
                with self.assertRaises(ValueError):
                    data.validate_record(report)

    def test_partial_comparative_report_is_configuration_linked(self):
        report = copy.deepcopy(self.report)
        report.update(id="report-002", parent_observation_id=self.report["id"], notes=[])
        report["relative_to"] = {
            "observation_id": self.report["id"],
            "matched_conditions": "same fingering and reed setup; timed air-volume comparison",
            "airflow_ratio": {"value": 0.7, "unit": "ratio", "uncertainty": 0.05, "evidence": "reported_numeric"},
            "loudness_delta": {"value": None, "unit": "dB", "uncertainty": None, "evidence": "unknown"},
            "note_cents": {},
        }
        data.validate_observations([self.report, report], self.configurations)
        report["configuration_id"] = "missing"
        with self.assertRaisesRegex(ValueError, "Unknown configuration"):
            data.validate_observations([self.report, report], self.configurations)

    def test_reduced_flow_configuration_captures_aperture_area(self):
        configuration = self.configurations["d-chanter-reduced-flow-001"]
        air_window = configuration["components"]["reed"]["geometry"]["air_window"]
        self.assertAlmostEqual(air_window["area_ratio"], 0.7, places=8)
        changed = copy.deepcopy(configuration)
        changed["components"]["reed"]["geometry"]["air_window"]["area_ratio"] = 0.8
        with self.assertRaisesRegex(ValueError, "aperture ratio"):
            data.validate_record(changed)

    def test_relative_tuning_requires_existing_note(self):
        report = copy.deepcopy(self.report)
        report["id"] = "report-002"
        reading = {"value": None, "unit": "cents", "uncertainty": None, "evidence": "unknown"}
        report["relative_to"] = {
            "observation_id": self.report["id"], "matched_conditions": "matched",
            "airflow_ratio": {**reading, "unit": "ratio"},
            "loudness_delta": {**reading, "unit": "dB"},
            "note_cents": {"invented-note": reading},
        }
        with self.assertRaisesRegex(ValueError, "unknown baseline note"):
            data.validate_observations([self.report, report], self.configurations)

    def test_nonfinite_duplicate_keys_and_temperature_are_rejected(self):
        for text in ('{"x":NaN}', '{"x":1,"x":2}', '{"x":Infinity}'):
            with self.assertRaises(ValueError):
                data.loads(text)
        report = copy.deepcopy(self.report)
        report["setup"]["temperature"] = 20
        with self.assertRaises(ValueError):
            data.validate_record(report)
        report = copy.deepcopy(self.report)
        report["pressure"]["value"] = float("inf")
        with self.assertRaises(ValueError):
            data.validate_record(report)

    def test_false_is_not_schema_version_one(self):
        report = copy.deepcopy(self.report)
        report["schema_version"] = True
        with self.assertRaises(ValueError):
            data.validate_record(report)

    def test_chimney_and_axis_distance_cannot_be_confused(self):
        record = copy.deepcopy(next(iter(self.configurations.values())))
        hole = record["components"]["round"]["geometry"]["holes"][0]
        hole["chimney_m"] = hole["axis_to_surface_m"]
        with self.assertRaisesRegex(ValueError, "exclude the bore radius"):
            data.validate_record(record)

    def test_prediction_validation_rejects_false_convergence(self):
        record = data.loads((data.HERE / "demo_results.json").read_text())[0]
        data.validate_record(record)
        mode = record["results"]["coupled_linearized_modes"][0]
        mode["normalized_residual"] = 2 * record["inputs"]["root_tolerance_dimensionless"]
        with self.assertRaisesRegex(ValueError, "residual tolerance"):
            data.validate_record(record)
        mode["normalized_residual"] = 0
        mode["maximum_outlet_complex_ka"] = record["inputs"]["maximum_radiation_ka"] + 0.1
        with self.assertRaisesRegex(ValueError, "radiation validity"):
            data.validate_record(record)

    def test_immutable_snapshot_and_changed_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            existing = Path(tmp) / "existing.json"
            existing.write_text("unchanged")
            with patch.object(capture, "source_hashes") as source_hashes:
                with self.assertRaises(FileExistsError):
                    capture.capture(existing, "new-id")
                source_hashes.assert_not_called()
            self.assertEqual(existing.read_text(), "unchanged")
        snapshot = next(iter(self.configurations.values()))
        hashes = dict(snapshot["provenance"]["source_sha256"])
        hashes[capture.DOCUMENTS["reed"]] = "0" * 64
        with patch.object(capture, "source_hashes", return_value=hashes), contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertFalse(capture.compare(data.HERE / "reference.json"))
        self.assertIn('"matches": false', output.getvalue())

    def test_append_rejects_duplicates_and_preserves_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for name in ("model.json", "observations.jsonl"):
                (folder / name).write_bytes((data.HERE / name).read_bytes())
            model = data.loads((folder / "model.json").read_text())
            for configuration in model["configurations"]:
                name = configuration["file"]
                (folder / name).write_bytes((data.HERE / name).read_bytes())
            report = copy.deepcopy(self.report)
            report["id"] = "report-002"
            report["parent_observation_id"] = self.report["id"]
            original = (folder / "reference.json").read_bytes()
            count = len(data.load_dataset(folder / "model.json")[2])
            with contextlib.redirect_stdout(io.StringIO()):
                data.append_observation(report, folder / "model.json")
            self.assertEqual(len(data.load_dataset(folder / "model.json")[2]), count + 1)
            with self.assertRaisesRegex(ValueError, "Duplicate observation"):
                data.append_observation(report, folder / "model.json")
            self.assertEqual((folder / "reference.json").read_bytes(), original)
            with (folder / "reference.json").open("a") as stream:
                stream.write(" ")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                data.load_dataset(folder / "model.json")


if __name__ == "__main__":
    unittest.main()
