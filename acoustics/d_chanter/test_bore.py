"""Checks for the piecewise-conical bore model (bore.py); run with unittest discovery."""

import copy
import math
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bore
import solver

FAST = {"scan_max_hz": 1600.0, "scan_step_hz": 4.0}


class BoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reference = solver.load_json(solver.HERE / "reference.json")
        cls.geometry = bore.geometry_from_reference(cls.reference, "round")

    def test_lossless_cone_matches_analytical_impedance(self):
        # Open (p=0) large end: Zin = j (rho c/S1) sin(kL) sin(t1) / sin(kL + t1), tan t1 = k x1.
        rho, c, r1, r2, length, f = 1.2, 343.0, .003, .006, .25, 700.0
        k = 2 * math.pi * f / c
        x1 = r1 * length / (r2 - r1)
        zc = rho * c / (math.pi * r1**2)
        t = bore.cone(2j * math.pi * f, length, r1, r2, rho, c, zc)
        theta = math.atan(k * x1)
        expected = 1j * zc * math.sin(k*length) * math.sin(theta) / math.sin(k*length + theta)
        self.assertAlmostEqual(abs(zc * t[1] / t[3] - expected) / abs(expected), 0, places=9)
        self.assertAlmostEqual(abs(t[0]*t[3] - t[1]*t[2] - 1), 0, places=9)

    def test_cone_cylinder_limit_and_narrowing_direction(self):
        s, zc = 2j * math.pi * 500, 1e7
        nearly = bore.cone(s, .1, .004, .004 * (1 + 1e-6), 1.2, 343, zc)
        exact = solver.cylinder(s, .1, math.pi * .004**2, 1.2, 343, zc)
        for a, b in zip(nearly, exact):
            self.assertAlmostEqual(abs(a - b), 0, places=5)
        forward = bore.cone(s, .1, .0035, .0045, 1.2, 343, zc)
        backward = bore.cone(s, .1, .0045, .0035, 1.2, 343, zc)
        # Reversing the cone swaps the diagonal (reciprocity of the reversed element).
        self.assertAlmostEqual(abs(forward[0] - backward[3]), 0, places=9)

    def test_radiation_fit_low_ka_limit_and_validity(self):
        radius, rho, c = .004, 1.2, 343.0
        f = 50.0
        ka = 2 * math.pi * f * radius / c
        z = bore.radiation_unflanged(f, radius, rho, c) / (rho * c / (math.pi * radius**2))
        self.assertAlmostEqual(z.real / (ka**2 / 4), 1, delta=.02)
        self.assertAlmostEqual(z.imag / ka, .6133, delta=.002)
        with self.assertRaises(solver.ModelError):
            bore.radiation_unflanged(3.6 * c / (2 * math.pi * radius), radius, rho, c)

    def test_closed_fingering_opens_only_the_note_hole(self):
        self.assertEqual(bore.CLOSED_FINGERING["c-first"], [])
        self.assertEqual(bore.CLOSED_FINGERING["d-first"], [0])
        self.assertEqual(bore.CLOSED_FINGERING["d-second"], [8])
        self.assertEqual(len(bore.CLOSED_FINGERING), 10)

    def test_reference_scale_ascends_and_reed_volume_lowers_pitch(self):
        model = bore.Bore(self.geometry, FAST)
        modes = bore.played_modes(model)
        frequencies = [modes[n]["frequency_hz"] for n in bore.NOTE_IDS]
        self.assertTrue(all(b > a for a, b in zip(frequencies, frequencies[1:])))
        shifts = bore.pressure_pitch(model, {"d-first": modes["d-first"]})
        self.assertLess(shifts["d-first"]["reed_compliance_cents"], 0)

    def test_wider_reed_end_lowers_reed_compliance_pull(self):
        def pull(reed_d, bell_d):
            geometry = bore.conical_geometry(self.geometry, reed_d, bell_d)
            model = bore.Bore(geometry, FAST)
            modes = bore.played_modes(model, {"d-first": [0]})
            return bore.pressure_pitch(model, modes, weight=0)["d-first"]["reed_compliance_cents"]
        self.assertLess(abs(pull(.009, .007)), abs(pull(.008, .008)))
        self.assertGreater(abs(pull(.007, .009)), abs(pull(.008, .008)))

    def test_design_recovers_perturbed_reference_hole(self):
        fingering = {n: bore.CLOSED_FINGERING[n] for n in ("c-first", "d-first", "e")}
        model = bore.Bore(self.geometry, FAST)
        targets = {n: m["frequency_hz"] for n, m in bore.played_modes(model, fingering).items()}
        moved = copy.deepcopy(self.geometry)
        moved["holes"][1]["z_from_bell_m"] += .003
        solved, report = bore.design(moved, FAST, targets, bore.hole_ratios(self.geometry), fingering)
        self.assertLess(max(abs(r["error_cents"]) for r in report.values()), .2)
        self.assertAlmostEqual(solved["holes"][1]["z_from_bell_m"], .0546, delta=2e-4)
        self.assertAlmostEqual(solved["bore"]["length_m"], .2, delta=2e-4)


if __name__ == "__main__":
    unittest.main()
