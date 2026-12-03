"""Focused stdlib numerical checks; run with unittest discovery."""

import copy
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solver


class SolverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reference = solver.load_json(solver.HERE/"reference.json")
        cls.demo = solver.load_json(solver.HERE/"demo_inputs.json")

    def inputs(self, **changes):
        inputs = copy.deepcopy(self.demo[0])
        inputs.update(changes)
        return inputs

    def test_analytical_lossless_cylinder(self):
        rho, c, area, length = 1.2, 343., .00005, .3
        zref = rho*c/area
        frequency = 123.
        phase = 2*math.pi*frequency*length/c
        t = solver.cylinder(2j*math.pi*frequency, length, area, rho, c, zref)
        self.assertAlmostEqual(t[0].real, math.cos(phase), places=12)
        self.assertAlmostEqual(t[1].imag, math.sin(phase), places=12)
        # Pressure-release termination: Z=i Zc tan(kL).
        impedance = zref*t[1]/t[3]
        self.assertAlmostEqual(impedance.imag/zref, math.tan(phase), places=12)
        quarter_wave = c/(4*length)
        t = solver.cylinder(2j*math.pi*quarter_wave, length, area, rho, c, zref)
        self.assertGreater(abs(t[1]/t[3]), 1e12)
        det = t[0]*t[3]-t[1]*t[2]
        self.assertAlmostEqual(det.real, 1, places=12)

    def test_uniform_cantilever_compliance_and_effective_mass(self):
        length, width, thickness, modulus, density = .028, .008, .0007, 2e9, 1270.
        profile = [{"z_m": z, "width_m": width, "thickness_m": thickness,
                    "area_m2": width*thickness} for z in (0., length)]
        r = solver.reed_mechanics(profile, length, modulus, density)
        expected = length**3/(3*modulus*(width*thickness**3/12))
        self.assertAlmostEqual(r["compliance_m_n"]/expected, 1, places=5)
        # Integral of [x^2(3L-x)/(2L^3)]^2 equals 33L/140.
        self.assertAlmostEqual(r["effective_mass_fraction"], 33/140, places=5)

    def test_actual_taper_uses_tip_ending_free_length_and_shape(self):
        profile = self.reference["components"]["reed"]["geometry"]["leaf_profile"]
        full = solver.reed_mechanics(profile, .028, 2e9, 1270.)
        partial = solver.reed_mechanics(profile, .020, 2e9, 1270.)
        self.assertAlmostEqual(partial["free_root_z_m"], .008)
        self.assertLess(full["effective_mass_fraction"], .1)
        self.assertNotAlmostEqual(full["effective_mass_fraction"], .236, places=2)
        self.assertLess(partial["compliance_m_n"], full["compliance_m_n"])
        fine = solver.reed_mechanics(profile, .028, 2e9, 1270., cells=1600)
        self.assertAlmostEqual(full["effective_mass_kg"]/fine["effective_mass_kg"], 1, places=4)

    def test_closed_cavity_and_open_hole_sign_and_bore_effect(self):
        closed = solver.Tract(self.reference, self.inputs(
            hole_open=[False]*9, propagation_loss_per_m=0,
            hole_loss_resistance_pa_s_m3=0))
        opened = solver.Tract(self.reference, self.inputs(
            hole_open=[False, False, False, True, False, False, False, False, False],
            propagation_loss_per_m=0, hole_loss_resistance_pa_s_m3=0))
        h = closed.geometry["holes"][3]
        s = 2j*math.pi*100
        yc = closed.branch(s, h)[0]/closed.zref
        yo = opened.branch(s, h)[0]/opened.zref
        self.assertGreater(yc.imag, 0)  # finite capped cavity compliance
        self.assertLess(yo.imag, 0)     # open chimney inertance
        expected_yc = s*math.pi*(h["diameter_m"]/2)**2*h["chimney_m"]/(closed.rho*closed.c**2)
        self.assertAlmostEqual(yc.imag/expected_yc.imag, 1, places=3)
        self.assertGreater(abs(closed.impedance(s)-opened.impedance(s)), .01*closed.zref)

    def test_overlap_retains_plug_and_uses_centreline(self):
        model = solver.CoupledModel(self.reference, self.inputs())
        self.assertAlmostEqual(model.tract.horn[0]["s_m"], .01)
        self.assertAlmostEqual(model.geometry_horn_length(), .1375406703859599)
        self.assertEqual(model.tract.geometry["bore"]["horn_plug_length_m"], .015)

    def test_closure_is_explicit_failure(self):
        with self.assertRaisesRegex(solver.ModelError, "contact/closure"):
            solver.CoupledModel(self.reference, self.inputs(blowing_pressure_pa=5000.))
        m = solver.CoupledModel(self.reference, self.inputs())
        closure = m.equilibrium["closure_pressure_pa"]
        with self.assertRaisesRegex(solver.ModelError, "contact/closure"):
            solver.equilibrium(self.inputs(blowing_pressure_pa=closure*1.001), m.mechanics)

    def test_equilibrium_and_linearized_flow_sign(self):
        m = solver.CoupledModel(self.reference, self.inputs())
        eq = m.equilibrium
        self.assertGreater(eq["equilibrium_gap_m"], 0)
        p = m.inputs["blowing_pressure_pa"]
        c = m.mechanics["compliance_m_n"]
        area = m.inputs["effective_pressure_area_m2"]
        # Vary pressure difference: derivative dU/dDeltaP=B-G*A*C.
        def flow(delta):
            return (m.inputs["discharge_coefficient"]*m.inputs["window_width_m"] *
                    (m.inputs["opening_m"]-area*c*delta)*math.sqrt(2*delta/m.tract.rho))
        derivative = (flow(p+.01)-flow(p-.01))/.02
        bore_pressure_admittance = eq["flow_gap_derivative_m2_s"]*area*c-eq["flow_pressure_derivative_m3_s_pa"]
        self.assertAlmostEqual(-derivative/bore_pressure_admittance, 1, places=7)

    def test_input_failures_and_no_category_conversion(self):
        cases = [
            {"blowing_pressure_pa": "light"}, {"air_density_kg_m3": float("nan")},
            {"hole_open": [1]*9}, {"hole_open": [False]*8},
            {"free_length_m": .029}, {"residual_reed_seat_length_m": .041},
            {"horn_overlap_m": .016}, {"frequency_min_hz": 10.},
            {"frequency_max_hz": 2000.}, {"root_max_iterations": True},
            {"pressure_category": "light"}, {"temperature_c": 20},
            {"scan_step_hz": .001}, {"assumptions": {}},
            {"id": "../reference"}, {"id": "contains space"}, {"id": "bad\n"},
        ]
        for changes in cases:
            with self.subTest(changes=changes), self.assertRaises(solver.ModelError):
                solver.CoupledModel(self.reference, self.inputs(**changes))
        solver.validate_inputs(self.inputs())
        with self.assertRaises(ValueError):
            solver.validate_inputs(self.inputs(blowing_pressure_pa="light"))

    def test_newton_residual_and_failure_without_fallback(self):
        m = solver.CoupledModel(self.reference, self.inputs())
        result = m.root(2j*math.pi*430.)
        self.assertTrue(result["converged"], result)
        s = complex(result["growth_rate_per_s"], 2*math.pi*result["frequency_hz"])
        raw, norm = m.characteristic(s/m.scale)
        self.assertLessEqual(abs(raw)/norm, m.inputs["root_tolerance_dimensionless"])
        self.assertGreater(abs(s.real), 0)
        bad = solver.CoupledModel(self.reference, self.inputs(root_max_iterations=1))
        failure = bad.root(2j*math.pi*51.234)
        self.assertFalse(failure["converged"])
        self.assertNotIn("frequency_hz", failure)

    def test_radiation_normalization_and_closed_outlets(self):
        t1 = solver.Tract(self.reference, self.inputs(excitation_pressure_pa=1.))
        t2 = solver.Tract(self.reference, self.inputs(excitation_pressure_pa=2.))
        r1, r2 = t1.diagnostics(250), t2.diagnostics(250)
        self.assertGreater(r1["radiated_power_w"], 0)
        self.assertAlmostEqual(r2["radiated_power_w"]/r1["radiated_power_w"], 4)
        self.assertAlmostEqual(r2["radiated_power_w_per_pa2"], r1["radiated_power_w_per_pa2"])
        closed = solver.Tract(self.reference, self.inputs(hole_open=[False]*9))
        self.assertEqual([x["outlet"] for x in closed.diagnostics(250)["outlets"]], ["bell"])

    def test_demo_records_same_fingering_and_explicit_sensitivity(self):
        a, b, c = self.demo
        self.assertEqual(a["hole_open"], b["hole_open"])
        self.assertEqual(a["hole_open"], c["hole_open"])
        differing = {k for k in a if a[k] != b[k]}
        self.assertEqual(differing, {"id", "variant", "assumptions"})
        self.assertEqual({k for k in a if a[k] != c[k]}, {"id", "young_modulus_pa", "assumptions"})
        for inputs in self.demo:
            solver.validate_input(inputs)
            self.assertTrue(all(v.startswith("ASSUMED") for v in inputs["assumptions"].values()))

    def test_cli_nonzero_and_explicit_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"input.json"
            path.write_text(json.dumps(self.inputs(blowing_pressure_pa="light")))
            run = subprocess.run(
                [sys.executable, str(solver.HERE/"solver.py"), "solve", "--input", str(path)],
                capture_output=True, text=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("ERROR:", run.stderr)
        self.assertEqual(run.stdout, "")

    def test_full_coupled_modes_recomputed_residual_and_failure_status(self):
        inputs = self.inputs()
        record = solver.solve_record(self.reference, inputs, model_revision="experimental-model-002")
        self.assertEqual(record["status"], "uncalibrated")
        self.assertEqual(record["model_revision"], "experimental-model-002")
        modes = record["results"]["coupled_linearized_modes"]
        self.assertTrue(modes)
        model = solver.CoupledModel(self.reference, inputs)
        for mode in modes:
            s = complex(mode["growth_rate_per_s"], 2*math.pi*mode["frequency_hz"])
            value, norm = model.characteristic(s/model.scale)
            self.assertLessEqual(abs(value)/norm, inputs["root_tolerance_dimensionless"])
            self.assertLessEqual(mode["maximum_outlet_complex_ka"], inputs["maximum_radiation_ka"])
        with patch.object(solver.CoupledModel, "root", return_value={
                "converged": False, "reason": "deliberately failed test"}):
            failed = solver.solve_record(self.reference, inputs)
        self.assertEqual(failed["results"]["numerical_status"], "no_converged_in_band_modes")
        self.assertEqual(failed["results"]["coupled_linearized_modes"], [])
        self.assertTrue(failed["results"]["bore_scan"])  # diagnostics, NOT substituted modes
        with tempfile.TemporaryDirectory() as tmp:
            input_path, output_path = Path(tmp)/"input.json", Path(tmp)/"result.json"
            input_path.write_text(json.dumps(inputs))
            with patch.object(solver, "solve_record", return_value=failed), \
                    patch("sys.stdout"), patch("sys.stderr") as stderr:
                code = solver.main(["solve", "--input", str(input_path), "--output", str(output_path)])
            self.assertEqual(code, 3)
            self.assertTrue(output_path.exists())
            self.assertTrue(stderr.write.called)

    def test_root_complex_radiation_guard(self):
        model = solver.CoupledModel(self.reference, self.inputs())
        # Synthetic zero determinant outside the analytic approximation's ka domain
        # must NOT be accepted merely because its residual is zero.
        with patch.object(model, "characteristic", return_value=(0j, 1)):
            root = model.root(complex(0, 1.2*model.scale))
        self.assertFalse(root["converged"])
        self.assertIn("low-ka guard", root["reason"])

    def test_strict_shared_json_loader(self):
        for text in ('{"id":"one","id":"two"}', '{"nested":{"x":1,"x":2}}',
                     '{"x":NaN}', '{"x":Infinity}', '{"x":-Infinity}', '{"x":[1e999]}'):
            with self.subTest(text=text), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp)/"input.json"
                path.write_text(text)
                with self.assertRaises(ValueError):
                    solver.load_json(path)
        solver.validate_inputs(self.inputs(id="Valid_123-id"))

    @staticmethod
    def result_fixture():
        return {"record_type": "solver_result", "schema_version": 1, "id": "test-result"}

    def test_persist_refuses_nonresults_without_changing_bytes(self):
        payloads = [
            self.reference, self.inputs(), self.demo, {"record_type": "model"},
            [], [self.result_fixture(), self.inputs()], {"record_type": "solver_result"},
            "not a JSON record",
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"protected.json"
            for payload in payloads:
                with self.subTest(kind=type(payload).__name__):
                    path.write_text(json.dumps(payload))
                    original = path.read_bytes()
                    with self.assertRaisesRegex(ValueError, "refusing"):
                        solver.persist(path, self.result_fixture())
                    self.assertEqual(path.read_bytes(), original)
            path.write_text("{invalid")
            with self.assertRaisesRegex(ValueError, "refusing"):
                solver.persist(path, self.result_fixture())
            self.assertEqual(path.read_text(), "{invalid")
            with self.assertRaises(ValueError):
                solver.persist(Path(tmp)/"new.json", self.inputs())

    def test_persist_atomic_regeneration_and_failure_cleanup(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"result.json"
            first = self.result_fixture()
            solver.persist(path, first)
            real_replace = solver.os.replace
            def replacement(source, destination):
                self.assertEqual(Path(source).parent, path.parent)
                self.assertEqual(Path(destination), path)
                self.assertEqual(solver.load_json(path), first)
                self.assertTrue(Path(source).exists())
                real_replace(source, destination)
            batch = [first, dict(first, id="another-result")]
            with patch.object(solver.os, "replace", side_effect=replacement) as replace:
                solver.persist(path, batch)
            replace.assert_called_once()
            self.assertEqual(solver.load_json(path), batch)
            original = path.read_bytes()
            with patch.object(solver.os, "replace", side_effect=OSError("test write failure")):
                with self.assertRaises(OSError):
                    solver.persist(path, first)
            self.assertEqual(path.read_bytes(), original)
            self.assertEqual(list(Path(tmp).glob(".*.tmp")), [])
            # A result list can intentionally be regenerated as a single result.
            solver.persist(path, first)
            self.assertEqual(solver.load_json(path), first)
            link = Path(tmp)/"symlink.json"
            link.symlink_to(path)
            with self.assertRaisesRegex(ValueError, "symlink"):
                solver.persist(link, first)

    def test_cli_checks_selected_reference_hash_and_registration(self):
        content = (solver.HERE/"reference.json").read_bytes()
        configuration_id = self.reference["id"]
        model = {"id": "model-002", "configurations": [
            {"id": configuration_id, "sha256": hashlib.sha256(content).hexdigest()}]}
        with tempfile.TemporaryDirectory() as tmp:
            reference_path = Path(tmp)/"selected.json"
            model_path = Path(tmp)/"model.json"
            for candidate in (content+b"\n", b'{"id":"unregistered"}'):
                with self.subTest(candidate_length=len(candidate)):
                    reference_path.write_bytes(candidate)
                    with patch("data.load_dataset", return_value=(
                            model, {configuration_id: self.reference}, [])) as load, \
                            patch.object(solver, "solve_record") as solve, \
                            patch("sys.stdout"), patch("sys.stderr") as stderr:
                        code = solver.main(["--model", str(model_path), "--reference",
                                            str(reference_path), "solve", "--input", "unused.json"])
                    self.assertEqual(code, 2)
                    solve.assert_not_called()
                    load.assert_called_once_with(model_path)
                    self.assertTrue(stderr.write.called)

    def test_cli_passes_loaded_revision_and_registered_new_configuration(self):
        # Dataset validation is independently owned by data.py; exercise the
        # solver's selection/hash binding and revision forwarding after it.
        reference = copy.deepcopy(self.reference)
        reference["id"] = "configuration-002"
        content = json.dumps(reference).encode()
        model = {"id": "model-002", "configurations": [
            {"id": reference["id"], "sha256": hashlib.sha256(content).hexdigest()}]}
        with tempfile.TemporaryDirectory() as tmp:
            reference_path, model_path = Path(tmp)/"snapshot.json", Path(tmp)/"model.json"
            input_path, output_path = Path(tmp)/"input.json", Path(tmp)/"output.json"
            reference_path.write_bytes(content)
            input_path.write_text(json.dumps(self.inputs()))
            with patch("data.load_dataset", return_value=(model, {reference["id"]: reference}, [])), \
                    patch("sys.stdout"), patch("sys.stderr"):
                code = solver.main(["--model", str(model_path), "--reference", str(reference_path),
                                    "solve", "--input", str(input_path), "--output", str(output_path)])
            self.assertEqual(code, 0)
            record = solver.load_json(output_path)
            self.assertEqual(record["model_revision"], "model-002")
            self.assertEqual(record["configuration_id"], "configuration-002")

    def test_cli_cannot_overwrite_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"input.json"
            path.write_text(json.dumps(self.inputs()))
            original = path.read_bytes()
            with patch("sys.stdout"), patch("sys.stderr"):
                code = solver.main(["solve", "--input", str(path), "--output", str(path)])
            self.assertEqual(code, 2)
            self.assertEqual(path.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
