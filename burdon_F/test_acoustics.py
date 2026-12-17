"""Focused F prototype acoustic regressions; run with headless freecadcmd."""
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
            ns = {"__name__": "f_library", "__file__": os.path.join(HERE, "burdon_gen.py")}
            exec(compile(doc.Generator.Text, "F generator", "exec"), ns)
            (cls.acoustic, cls.reference, cls.model,
             cls.reference_model) = ns["model_for"](doc)
            cls.candidate = json.loads(doc.Burdon.BuildParameters)
        finally:
            App.closeDocument(doc.Name)

    def test_coupled_solve_matches_minor_third_and_resistance(self):
        candidate, info = self.acoustic["solve"](
            self.reference["drone"], self.model, self.reference_model)
        self.assertLess(abs(info["error_cents"]), 0.1)
        self.assertLess(abs(info["resistance_ratio"]-1), 0.001)
        self.assertLess(abs(info["refinement_cents"]), 0.1)
        self.assertAlmostEqual(info["frequency_ratio"], 2**(3/12), places=7)
        # Closing pressure scales with the gap relative to D's equal-pressure gap.
        settings, d_t = self.reference["settings"], self.reference_model["P"]["tongue_t"]
        equal_gap = (settings["d_actual_tip_gap"]
                     *settings["tongue_scale"]**4/(0.5/d_t)**3)
        self.assertAlmostEqual(info["closing_pressure_ratio"], 0.8/equal_gap, places=7)
        self.assertAlmostEqual(candidate["bore_d"]/candidate["bore_end_d"], 0.90/1.10, places=12)
        d_normalized_frequency = (info["reference_model_hz"]
                                  /info["reference_reed_resonance_hz"])
        f_normalized_frequency = info["f_model_hz"]/info["reed_resonance_hz"]
        self.assertAlmostEqual(f_normalized_frequency, d_normalized_frequency, places=7)
        self.assertAlmostEqual(candidate["channel_len"], self.candidate["channel_len"], places=5)
        self.assertLess(info["f_model_hz"], info["reed_resonance_hz"])
        scale = self.reference["settings"]["tongue_scale"]
        self.assertAlmostEqual(self.reference["settings"]["free_length"], 24*scale, places=7)
        self.assertAlmostEqual(self.model["P"]["tongue_w"], 8*scale, places=8)
        self.assertAlmostEqual(self.model["P"]["tongue_t"], 0.5, places=8)
        self.assertAlmostEqual(self.model["P"]["tongue_len"], 38*scale, places=8)
        self.assertAlmostEqual(self.reference["settings"]["actual_tip_gap"], 0.8, places=9)

    def test_mistuned_candidate_is_rejected(self):
        candidate = dict(self.candidate, channel_len=self.candidate["channel_len"]*1.01)
        with self.assertRaisesRegex(ValueError, "pitch ratio"):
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
        raise RuntimeError("F acoustic regressions failed.")
