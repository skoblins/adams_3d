"""Focused higher-D acoustic regressions; run with headless freecadcmd."""
import json
import os
import unittest

import FreeCAD as App

HERE = os.path.dirname(os.path.abspath(__file__))


class AcousticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        doc = App.openDocument(os.path.join(HERE, "Burdon.FCStd"))
        try:
            ns = {"__name__": "higher_d_library",
                  "__file__": os.path.join(HERE, "burdon_gen.py")}
            exec(compile(doc.Generator.Text, "higher-D generator", "exec"), ns)
            (cls.acoustic, cls.reference, cls.model,
             cls.reference_model) = ns["model_for"](doc)
            cls.candidate = json.loads(doc.Burdon.BuildParameters)
            cls.a_reference = cls.reference["a_reference_parameters"]
        finally:
            App.closeDocument(doc.Name)

    def test_perfect_fourth_above_a_and_equal_resistance(self):
        candidate, info = self.acoustic["solve"](
            self.reference["drone"], self.model, self.reference_model, self.a_reference)
        self.assertAlmostEqual(info["a_to_d_frequency_ratio"], 4/3, delta=1e-7)
        self.assertAlmostEqual(info["resistance_ratio"], 1.0, delta=1e-8)
        self.assertLess(candidate["channel_len"], self.a_reference["channel_len"])
        self.assertLess(candidate["bore_d"], self.a_reference["bore_d"])
        self.assertEqual(candidate["bore_d"], candidate["bore_end_d"])
        self.assertLess(abs(info["error_cents"]), 0.1)
        self.assertLess(abs(info["refinement_cents"]), 0.1)
        a_hz = self.acoustic["fundamental"](self.a_reference, self.model)
        base_d_hz = self.acoustic["fundamental"](
            self.reference["drone"], self.reference_model)
        self.assertAlmostEqual(info["frequency_ratio_to_base_d"],
                               4/3*a_hz/base_d_hz, delta=1e-7)

    def test_mistuned_candidate_is_rejected(self):
        candidate = dict(self.candidate, channel_len=self.candidate["channel_len"]*1.01)
        with self.assertRaisesRegex(ValueError, "target pitch ratio"):
            self.acoustic["verify"](
                self.reference["drone"], candidate, self.model, self.reference_model,
                self.a_reference)

    def test_invalid_channel_and_uniform_bore_limit(self):
        with self.assertRaisesRegex(ValueError, "Invalid"):
            self.acoustic["resistance"](
                dict(self.candidate, channel_len=0), self.model["P"])
        first = self.acoustic["taper_integral"](100, 8, 8, 4)
        nearby = self.acoustic["taper_integral"](100, 8, 8.000001, 4)
        self.assertAlmostEqual(first, nearby, places=7)


if __name__ == "__main__":
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(AcousticTests))
    if not result.wasSuccessful():
        raise RuntimeError("Higher-D acoustic regressions failed.")
