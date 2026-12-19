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

    def test_length_solve_preserves_successful_pitch_with_30_percent_profile(self):
        candidate, info = self.acoustic["solve"](
            self.reference["drone"], self.model, self.reference_model)
        self.assertLess(abs(info["error_cents"]), 0.1)
        self.assertLess(abs(info["refinement_cents"]), 0.1)
        playing_model = self.acoustic["playing_model"](self.model)
        successful = dict(candidate, channel_len=832.0515039780024,
                          bore_d=7.838272699654979, bore_end_d=9.580111077356086)
        successful_hz = self.acoustic["fundamental"](successful, playing_model)
        self.assertAlmostEqual(info["f_model_hz"], successful_hz, places=7)
        self.assertAlmostEqual(candidate["bore_d"]/info["profile_mean_mm"], 0.85, places=12)
        self.assertAlmostEqual(candidate["bore_end_d"]/info["profile_mean_mm"], 1.15, places=12)
        self.assertAlmostEqual(info["profile_percent"], 30.0, places=9)
        self.assertGreater(candidate["channel_len"], 0)
        self.assertLess(info["f_model_hz"], info["reed_resonance_hz"])
        scale = self.reference["settings"]["tongue_scale"]
        self.assertAlmostEqual(self.reference["settings"]["free_length"], 24*scale, places=7)
        self.assertAlmostEqual(self.model["P"]["tongue_w"], 8*scale, places=8)
        self.assertAlmostEqual(self.model["P"]["tongue_t"], 0.5, places=8)
        self.assertAlmostEqual(self.model["P"]["tongue_len"], 38*scale, places=8)
        self.assertAlmostEqual(self.reference["settings"]["actual_tip_gap"], 0.8, places=9)

    def test_mistuned_candidate_is_rejected(self):
        candidate = dict(self.candidate, channel_len=self.candidate["channel_len"]*1.01)
        with self.assertRaisesRegex(ValueError, "Pitch match"):
            self.acoustic["verify"](
                self.reference["drone"], candidate, self.model, self.reference_model)

    def test_hardware_observations_are_specific_to_geometry_and_reed(self):
        lookup = self.acoustic["hardware_observation"]
        model = self.acoustic["playing_model"](self.model)
        current = lookup(self.candidate, model)
        self.assertIsNotNone(current)
        self.assertEqual(current["source"], "this drone with the reed F plays very well")
        self.assertIsNone(current["reported_pitch"])
        self.assertIsNone(lookup(dict(self.candidate, bore_d=self.candidate["bore_d"]+0.01), model))
        successful = dict(self.candidate, channel_len=832.0515039780024,
                          bore_d=7.838272699654979, bore_end_d=9.580111077356086)
        observation = lookup(successful, model)
        self.assertEqual(observation["reported_pitch"], "F")
        previous = dict(successful, channel_len=776.1479052208875)
        self.assertEqual(lookup(previous, model)["reported_pitch"], "F#")
        self.assertIsNone(lookup(dict(successful, channel_len=successful["channel_len"]+1), model))
        other_reed = dict(model, P=dict(model["P"], tongue_t=0.4))
        self.assertIsNone(lookup(successful, other_reed))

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
