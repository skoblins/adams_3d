"""Focused A prototype acoustic regressions; run with headless freecadcmd."""
import json
import math
import os
import unittest

import FreeCAD as App

HERE = os.path.dirname(os.path.abspath(__file__))


class AcousticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        doc = App.openDocument(os.path.join(HERE, "Burdon.FCStd"))
        try:
            ns = {"__name__": "a_library", "__file__": os.path.join(HERE, "burdon_gen.py")}
            exec(compile(doc.Generator.Text, "A generator", "exec"), ns)
            (cls.acoustic, cls.reference, cls.model,
             cls.reference_model) = ns["model_for"](doc)
            cls.candidate = json.loads(doc.Burdon.BuildParameters)
        finally:
            App.closeDocument(doc.Name)

    def test_solve_raises_tested_pitch_one_semitone_without_changing_bore(self):
        candidate, info = self.acoustic["solve"](
            self.reference["drone"], self.model, self.reference_model)
        self.assertLess(abs(info["error_cents"]), 0.1)
        self.assertLess(abs(info["refinement_cents"]), 0.1)
        tested = dict(candidate, channel_len=657.8923726170013)
        tested_hz = self.acoustic["fundamental"](tested, self.model)
        self.assertAlmostEqual(1200*math.log2(info["a_model_hz"]/tested_hz),
                               100, delta=0.1)
        self.assertLess(candidate["channel_len"], tested["channel_len"])
        self.assertAlmostEqual(candidate["bore_d"], 8.278992585487474, places=9)
        self.assertAlmostEqual(info["frequency_ratio"], 1.5*2**(-1/12), places=7)
        # Closing pressure scales with the gap opened beyond D's equal-pressure 2/3 gap.
        settings = self.reference["settings"]
        self.assertAlmostEqual(info["closing_pressure_ratio"],
                               0.8/(settings["d_actual_tip_gap"]*settings["tongue_scale"]), places=7)
        self.assertEqual(candidate["bore_d"], candidate["bore_end_d"])
        self.assertAlmostEqual(candidate["channel_len"], self.candidate["channel_len"], places=5)
        self.assertLess(info["a_model_hz"], info["reed_resonance_hz"])
        self.assertAlmostEqual(self.reference["settings"]["free_length"], 16.0, places=7)
        self.assertAlmostEqual(self.reference["settings"]["actual_tip_gap"], 0.8, places=9)
        self.assertAlmostEqual(self.model["P"]["tongue_w"], 16/3, places=8)
        self.assertAlmostEqual(self.model["P"]["tongue_t"], 0.4, places=8)
        self.assertAlmostEqual(self.model["P"]["tongue_len"], 76/3, places=8)

    def test_mistuned_candidate_is_rejected(self):
        candidate = dict(self.candidate, channel_len=self.candidate["channel_len"]*1.01)
        with self.assertRaisesRegex(ValueError, "pitch ratio"):
            self.acoustic["verify"](
                self.reference["drone"], candidate, self.model, self.reference_model)

    def test_tapered_candidate_is_rejected(self):
        candidate = dict(self.candidate, bore_end_d=self.candidate["bore_d"]/0.9)
        with self.assertRaisesRegex(ValueError, "profile"):
            self.acoustic["verify"](
                self.reference["drone"], candidate, self.model, self.reference_model)

    def test_compact_plug_is_modeled_at_its_own_setting(self):
        settings = self.reference["settings"]
        fundamental = self.acoustic["fundamental"]
        self.assertAlmostEqual(fundamental(self.reference["drone"], self.reference_model),
                               89.170975, places=5)
        first, last = settings["plug_travel"]
        nominal = fundamental(self.candidate, self.model)
        self.assertLess(fundamental(self.candidate, self.model, plug_position=last), nominal)
        self.assertGreater(fundamental(self.candidate, self.model, plug_position=first), nominal)
        for key in ("plug_position", "plug_cavity_d"):
            with self.subTest(key=key):
                wrong = dict(self.model, **{key: self.reference_model[key]})
                self.assertGreater(abs(fundamental(self.candidate, wrong)-nominal), 0.1)

    def test_invalid_channel_and_uniform_bore_limit(self):
        with self.assertRaisesRegex(ValueError, "Invalid"):
            self.acoustic["resistance"](dict(self.candidate, channel_len=0), self.model["P"])
        first = self.acoustic["taper_integral"](100, 8, 8, 4)
        nearby = self.acoustic["taper_integral"](100, 8, 8.000001, 4)
        self.assertAlmostEqual(first, nearby, places=7)


if __name__ == "__main__":
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(AcousticTests))
    if not result.wasSuccessful():
        raise RuntimeError("A acoustic regressions failed.")
