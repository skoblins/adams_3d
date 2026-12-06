"""Focused A prototype acoustic regressions; run with headless freecadcmd."""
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
            ns = {"__name__": "a_library", "__file__": os.path.join(HERE, "burdon_gen.py")}
            exec(compile(doc.Generator.Text, "A generator", "exec"), ns)
            cls.acoustic, cls.reference, cls.model = ns["model_for"](doc)
            cls.candidate = json.loads(doc.Burdon.BuildParameters)
        finally:
            App.closeDocument(doc.Name)

    def test_coupled_solve_matches_fifth_and_resistance(self):
        candidate, info = self.acoustic["solve"](self.reference["drone"], self.model)
        self.assertLess(abs(info["error_cents"]), 0.1)
        self.assertLess(abs(info["resistance_ratio"]-1), 0.001)
        self.assertLess(abs(info["refinement_cents"]), 0.1)
        self.assertAlmostEqual(candidate["channel_len"], self.candidate["channel_len"], places=5)
        self.assertLess(info["a_model_hz"], info["reed_resonance_hz"])
        self.assertAlmostEqual(candidate["bore_d"]/candidate["bore_end_d"], 0.9, places=12)

    def test_mistuned_candidate_is_rejected(self):
        candidate = dict(self.candidate, channel_len=self.candidate["channel_len"]*1.01)
        with self.assertRaisesRegex(ValueError, "pitch ratio"):
            self.acoustic["verify"](self.reference["drone"], candidate, self.model)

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
