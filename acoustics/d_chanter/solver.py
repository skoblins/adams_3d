#!/usr/bin/env python3
"""Experimental UNCALIBRATED single-leaf / acoustic-tract linear solver.

SI units; Laplace convention exp(s*t), positive Re(s) means linear growth.
No note mapping, category calibration, temperature predictor or pitch fallback.
Only the --output CLI option persists results (demo has a default output path).
"""

import argparse
import bisect
import cmath
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile


REVISION = "d-chanter-model-001"
HERE = Path(__file__).resolve().parent
MIN_FREQUENCY_HZ = 50.0
LIMITATIONS = [
    "EXPERIMENTAL UNCALIBRATED: modes are linearized hypotheses, not playing pitch.",
    "No nonlinear limit cycle, actual oscillating mean flow, absolute loudness, "
    "note/fingering mapping or quantitative interpretation of qualitative reports.",
    "Fixed explicit air constants; no temperature measurement or predictor.",
    "Single Euler-Bernoulli leaf, rectangular I=w*t^3/12 from actual slices, "
    "tip-load shape, assumed effective pressure area and clamp; no torsion or prestress.",
    "Swept-volume admittance OMITTED: only Bernoulli inflow is coupled. Effective "
    "pressure area is not a measured swept-volume area.",
    "Reservoir mouth pressure is fixed; zero mean bore pressure; quasi-static "
    "Bernoulli flow ignores mean pressure drop in bore and inlet channel.",
    "Contact/closure and finite-amplitude excursions beyond the equilibrium gap "
    "are outside validity; no beating-reed/contact dynamics.",
    "Horn represented by piecewise area-equivalent cylinders along captured "
    "centreline; bend scattering and higher transverse modes are omitted.",
    "Horn overlap trims initial horn centreline, retaining FULL narrow horn plug; "
    "ignored socket annulus/cavity and insertion junction details are not assembled CAD.",
    "Open outlets use unflanged low-ka polynomial radiation, analytically continued "
    "to complex frequency. Independent outlets: no mutual radiation/interference.",
    "Tone holes are shunt cylinders with explicit series junction inertance; "
    "closed branches have rigid caps and finite chimney cavity, no finger compliance.",
    "Frequency-independent phenomenological propagation attenuation and hole "
    "series resistance, not fitted viscothermal or turbulent loss predictions.",
    "Finite-band multi-start Newton search is not a proof all modes were found. "
    "Positive growth is a linear indicator, not proof of sustained oscillation.",
    "Real-frequency scan peaks are coarse bore diagnostics, not refined roots or pitches.",
    "Small-signal radiated power uses explicit inlet pressure excitation, not "
    "reed-generated amplitude; power sums omit outlet phase interference.",
    "Demonstration assumptions are neither measured values nor fits to the reported scale.",
]


class ModelError(ValueError):
    """Invalid input or explicitly outside model validity."""


POSITIVE = (
    "air_density_kg_m3", "sound_speed_m_s", "young_modulus_pa",
    "reed_density_kg_m3", "free_length_m", "effective_pressure_area_m2",
    "opening_m", "window_width_m", "discharge_coefficient",
    "blowing_pressure_pa", "frequency_min_hz", "frequency_max_hz",
    "scan_step_hz", "root_tolerance_dimensionless", "excitation_pressure_pa",
    "maximum_radiation_ka",
)
NONNEGATIVE = (
    "reed_damping_ratio", "residual_reed_seat_length_m",
    "reed_channel_acoustic_length_m", "horn_overlap_m",
    "propagation_loss_per_m", "hole_loss_resistance_pa_s_m3",
    "radiation_end_correction_radius_ratio",
    "tone_hole_junction_correction_radius_ratio",
)
REQUIRED = set(POSITIVE + NONNEGATIVE) | {
    "record_type", "schema_version", "id", "variant", "hole_open",
    "root_max_iterations", "assumptions",
}


def finite_number(value):
    return type(value) in (int, float) and math.isfinite(value)


def validate_input(inputs):
    if not isinstance(inputs, dict):
        raise ModelError("solver input must be an object")
    missing, extra = REQUIRED - inputs.keys(), inputs.keys() - REQUIRED
    if missing or extra:
        raise ModelError(f"input keys: missing={sorted(missing)}, unknown={sorted(extra)}; "
                         "categorical reports are not physical inputs")
    if inputs["record_type"] != "solver_input" or type(inputs["schema_version"]) is not int or inputs["schema_version"] != 1:
        raise ModelError("require record_type=solver_input, schema_version=1")
    if not isinstance(inputs["id"], str) or re.fullmatch(r"[A-Za-z0-9_-]+", inputs["id"]) is None:
        raise ModelError("id must match ^[A-Za-z0-9_-]+$")
    if inputs["variant"] not in ("round", "hex"):
        raise ModelError("variant must be round or hex")
    holes = inputs["hole_open"]
    if not isinstance(holes, list) or len(holes) != 9 or any(type(x) is not bool for x in holes):
        raise ModelError("hole_open must contain nine booleans, indexed bell-to-reed")
    for key in POSITIVE + NONNEGATIVE:
        value = inputs[key]
        if not finite_number(value) or value < 0 or (key in POSITIVE and value == 0):
            raise ModelError(f"{key} must be a finite {'positive' if key in POSITIVE else 'nonnegative'} number")
    n = inputs["root_max_iterations"]
    if type(n) is not int or not 1 <= n <= 200:
        raise ModelError("root_max_iterations must be an integer in 1..200")
    if inputs["residual_reed_seat_length_m"] > .04:
        raise ModelError("residual_reed_seat_length_m must be in 0..0.040")
    if inputs["horn_overlap_m"] > .015:
        raise ModelError("horn_overlap_m must be in 0..0.015")
    if inputs["discharge_coefficient"] > 1:
        raise ModelError("discharge_coefficient must be <=1")
    if inputs["maximum_radiation_ka"] > .5:
        raise ModelError("low-ka radiation guard requires maximum_radiation_ka <=0.5")
    lo, hi = inputs["frequency_min_hz"], inputs["frequency_max_hz"]
    if lo < MIN_FREQUENCY_HZ or hi <= lo:
        raise ModelError("frequency band must start at >=50 Hz and have max>min")
    if inputs["scan_step_hz"] > (hi - lo) / 4:
        raise ModelError("scan_step_hz must provide at least five samples")
    if (hi - lo) / inputs["scan_step_hz"] > 10000:
        raise ModelError("scan exceeds bounded 10001 sample budget")
    if not 1e-12 <= inputs["root_tolerance_dimensionless"] <= 1e-4:
        raise ModelError("root_tolerance_dimensionless must be in 1e-12..1e-4")
    labels = inputs["assumptions"]
    if not isinstance(labels, dict) or any(
            not isinstance(labels.get(k), str) or not labels[k].strip()
            for k in POSITIVE + NONNEGATIVE + ("hole_open", "root_max_iterations")):
        raise ModelError("assumptions must label every physical/numerical scalar and hole_open")


def validate_inputs(record):
    """Public strict input validator for data.py; raises ValueError (ModelError).

    Snapshot-dependent free-length and acoustic ka limits are additionally
    checked when constructing CoupledModel, not inferred by this validator.
    """
    validate_input(record)


def interpolate(profile, z, key):
    positions = [row["z_m"] for row in profile]
    j = max(0, min(len(profile) - 2, bisect.bisect_right(positions, z) - 1))
    a, b = profile[j:j + 2]
    t = (z - a["z_m"]) / (b["z_m"] - a["z_m"])
    return a[key] + t * (b[key] - a[key])


def reed_mechanics(profile, free_length_m, modulus_pa, density_kg_m3, cells=800):
    """Midpoint quadrature: C=integral (L-x)^2/EI dx.

    phi(x)=C^-1 integral_0^x (x-u)(L-u)/EI(u) du;
    m_eff=integral rho*A(x)*phi(x)^2 dx. Free part ends at thin tip.
    """
    end = profile[-1]["z_m"]
    if free_length_m > end - profile[0]["z_m"] or free_length_m <= 0:
        raise ModelError("free_length_m must lie within captured leaf and end at thin tip")
    length, dx = free_length_m, free_length_m / cells
    start = end - length
    samples = []
    compliance = 0.0
    for i in range(cells):
        x = (i + .5) * dx
        width = interpolate(profile, start + x, "width_m")
        thickness = interpolate(profile, start + x, "thickness_m")
        area = interpolate(profile, start + x, "area_m2")
        if min(width, thickness, area) <= 0:
            raise ModelError("leaf slice dimensions must be positive")
        inv_ei = 12 / (modulus_pa * width * thickness ** 3)
        compliance += (length - x) ** 2 * inv_ei * dx
        samples.append((x, inv_ei, area))
    # Prefix moments evaluate the static tip-load shape in O(n), not O(n^2).
    moment0 = moment1 = mass = total_mass = 0.0
    for x, inv_ei, area in samples:
        # Half-cell contribution at sample x cancels in x*M0-M1.
        phi = (x * moment0 - moment1) / compliance
        mass += density_kg_m3 * area * phi ** 2 * dx
        total_mass += density_kg_m3 * area * dx
        moment0 += (length - x) * inv_ei * dx
        moment1 += x * (length - x) * inv_ei * dx
    stiffness = 1 / compliance
    return {
        "compliance_m_n": compliance, "stiffness_n_m": stiffness,
        "effective_mass_kg": mass, "free_leaf_mass_kg": total_mass,
        "effective_mass_fraction": mass / total_mass,
        "natural_frequency_hz": math.sqrt(stiffness / mass) / (2 * math.pi),
        "quadrature_cells": cells, "free_root_z_m": start,
    }


IDENTITY = (1 + 0j, 0j, 0j, 1 + 0j)


def multiply(a, b):
    return (a[0]*b[0]+a[1]*b[2], a[0]*b[1]+a[1]*b[3],
            a[2]*b[0]+a[3]*b[2], a[2]*b[1]+a[3]*b[3])


def cylinder(s, length_m, area_m2, rho, sound_speed, zref, loss_per_m=0):
    """[p, Zref*U]_upstream = T [p, Zref*U]_downstream."""
    gamma_l = (s / sound_speed + loss_per_m) * length_m
    ch, sh = cmath.cosh(gamma_l), cmath.sinh(gamma_l)
    ratio = rho * sound_speed / area_m2 / zref
    return ch, ratio * sh, sh / ratio, ch


def radiation(s, radius_m, rho, sound_speed, end_ratio):
    """Unflanged low-ka Z/(rho*c/S) = -(s*a/c)^2/2 + end_ratio*s*a/c."""
    v = s * radius_m / sound_speed
    return rho * sound_speed / (math.pi * radius_m ** 2) * (-v*v/2 + end_ratio*v)


def cpair(value):
    return {"real": value.real, "imag": value.imag}


class Tract:
    def __init__(self, reference, inputs):
        self.inputs = inputs
        self.geometry = reference["components"][inputs["variant"]]["geometry"]
        self.rho = inputs["air_density_kg_m3"]
        self.c = inputs["sound_speed_m_s"]
        bore = self.geometry["bore"]
        self.zref = self.rho * self.c / (math.pi * (bore["diameter_m"] / 2)**2)
        self.elements = []
        self.outlets = []
        self.horn = self.trim_horn(self.geometry["horn_sections"], inputs["horn_overlap_m"])
        self.bell_radius = math.sqrt(self.horn[-1]["area_m2"] / math.pi)
        radii = [self.bell_radius] + [h["diameter_m"]/2 for h in self.geometry["holes"]]
        self.maximum_ka = 2 * math.pi * inputs["frequency_max_hz"] * max(radii) / self.c
        if self.maximum_ka > inputs["maximum_radiation_ka"]:
            raise ModelError(f"outside low-ka radiation validity: max ka={self.maximum_ka:.6g}")
        self.add_tube(inputs["reed_channel_acoustic_length_m"],
                      math.pi * reference["components"]["reed"]["geometry"]["inner_channel_radius_m"]**2)
        self.add_tube(inputs["residual_reed_seat_length_m"],
                      math.pi * (bore["reed_seat_diameter_m"]/2)**2)
        area = math.pi * (bore["diameter_m"]/2)**2
        previous = bore["length_m"]
        holes = self.geometry["holes"]
        if sorted(h["index"] for h in holes) != list(range(9)):
            raise ModelError("reference requires nine unique hole indices")
        for hole in sorted(holes, key=lambda h: h["z_from_bell_m"], reverse=True):
            z = hole["z_from_bell_m"]
            if not 0 <= z <= previous or hole["chimney_m"] <= 0:
                raise ModelError("invalid reference hole position/chimney")
            self.add_tube(previous - z, area)
            self.elements.append(("hole", hole))
            previous = z
        self.add_tube(previous + bore["horn_plug_length_m"], area)
        for a, b in zip(self.horn, self.horn[1:]):
            # Four midpoint cylinders per captured interval reduce staircase error.
            for j in range(4):
                t = (j + .5) / 4
                self.add_tube((b["s_m"] - a["s_m"]) / 4,
                              a["area_m2"] + t * (b["area_m2"] - a["area_m2"]))

    @staticmethod
    def trim_horn(sections, overlap):
        if len(sections) < 2 or sections[0]["s_m"] != 0:
            raise ModelError("horn sections require increasing centreline s starting at zero")
        for a, b in zip(sections, sections[1:]):
            ds = math.dist(a["centre_m"], b["centre_m"])
            if b["s_m"] <= a["s_m"] or min(a["area_m2"], b["area_m2"]) <= 0 or not math.isclose(
                    b["s_m"] - a["s_m"], ds, rel_tol=1e-6, abs_tol=1e-9):
                raise ModelError("horn area/centreline data inconsistent")
        if overlap >= sections[-1]["s_m"]:
            raise ModelError("horn_overlap_m removes entire horn")
        j = max(0, bisect.bisect_right([r["s_m"] for r in sections], overlap) - 1)
        a, b = sections[j:j+2]
        t = (overlap-a["s_m"]) / (b["s_m"]-a["s_m"])
        first = {
            "s_m": overlap, "area_m2": a["area_m2"] + t*(b["area_m2"]-a["area_m2"]),
            "centre_m": [x+t*(y-x) for x, y in zip(a["centre_m"], b["centre_m"])],
        }
        return [first] + sections[j+1:]

    def add_tube(self, length, area):
        if length > 0:
            self.elements.append(("tube", (length, area)))

    def tube(self, s, length, area):
        return cylinder(s, length, area, self.rho, self.c, self.zref,
                        self.inputs["propagation_loss_per_m"])

    def branch(self, s, hole):
        radius = hole["diameter_m"]/2
        area = math.pi * radius**2
        t = self.tube(s, hole["chimney_m"], area)
        opened = self.inputs["hole_open"][hole["index"]]
        if opened:
            load = radiation(s, radius, self.rho, self.c,
                             self.inputs["radiation_end_correction_radius_ratio"]) / self.zref
            numerator, denominator = t[0]*load+t[1], t[2]*load+t[3]
        else:
            load = None
            numerator, denominator = t[0], t[2]  # rigid cap U=0
        correction = (self.inputs["hole_loss_resistance_pa_s_m3"] +
                      s*self.rho*self.inputs["tone_hole_junction_correction_radius_ratio"]*radius/area)
        numerator += correction / self.zref * denominator
        if abs(numerator) < 1e-30:
            raise ModelError("singular tone-hole branch")
        admittance = denominator / numerator  # dimensionless Zref*Y
        if opened:
            # U_out/p_junction, including the series correction before chimney.
            outlet_transfer = 1 / (self.zref * numerator)
        else:
            outlet_transfer = 0j
        return admittance, outlet_transfer, load

    def network(self, s, outlets=False):
        total = IDENTITY
        prefixes = []
        for kind, value in self.elements:
            if kind == "tube":
                matrix = self.tube(s, *value)
            else:
                y, transfer, load = self.branch(s, value)
                if outlets and load is not None:
                    prefixes.append((total, value["index"], transfer, load * self.zref))
                matrix = (1+0j, 0j, y, 1+0j)
            total = multiply(total, matrix)
        load = radiation(s, self.bell_radius, self.rho, self.c,
                         self.inputs["radiation_end_correction_radius_ratio"]) / self.zref
        n, d = total[0]*load+total[1], total[2]*load+total[3]
        return n, d, load, prefixes

    def impedance(self, s):
        n, d, _, _ = self.network(s)
        return self.zref * n / d

    def diagnostics(self, frequency):
        s = 2j * math.pi * frequency
        n, d, load, prefixes = self.network(s, outlets=True)
        z = self.zref * n / d
        pin = self.inputs["excitation_pressure_pa"]  # peak phasor, not RMS
        qin = pin * d/n
        entries = []
        bell_u = pin/(self.zref*n)
        entries.append({"outlet": "bell", "volume_flow_m3_s": cpair(bell_u),
                        "power_w": .5*(load*self.zref).real*abs(bell_u)**2})
        for t, index, transfer, rad in prefixes:
            # det(T)=1: local pressure = d_prefix*p_in-b_prefix*q_in.
            pressure = t[3]*pin-t[1]*qin
            u = transfer*pressure
            entries.append({"outlet": f"hole-{index}", "volume_flow_m3_s": cpair(u),
                            "power_w": .5*rad.real*abs(u)**2})
        power = sum(e["power_w"] for e in entries)
        return {"frequency_hz": frequency, "input_impedance_pa_s_m3": cpair(z),
                "impedance_magnitude_pa_s_m3": abs(z),
                "radiated_power_w": power, "radiated_power_w_per_pa2": power/pin**2,
                "outlets": entries}


def equilibrium(inputs, mechanics):
    pressure = inputs["blowing_pressure_pa"]
    area = inputs["effective_pressure_area_m2"]
    closing = area * pressure * mechanics["compliance_m_n"]
    gap = inputs["opening_m"] - closing
    if gap <= 0:
        raise ModelError("outside validity: contact/closure at quasi-static equilibrium")
    velocity_factor = inputs["discharge_coefficient"] * inputs["window_width_m"] * math.sqrt(
        2 * pressure / inputs["air_density_kg_m3"])
    flow = velocity_factor * gap
    return {
        "closing_displacement_m": closing, "equilibrium_gap_m": gap,
        "closure_pressure_pa": inputs["opening_m"]/(area*mechanics["compliance_m_n"]),
        "quasi_static_flow_m3_s": flow,
        "flow_gap_derivative_m2_s": velocity_factor,
        "flow_pressure_derivative_m3_s_pa": flow/(2*pressure),
    }


class CoupledModel:
    def __init__(self, reference, inputs):
        validate_input(inputs)
        self.inputs = inputs
        self.tract = Tract(reference, inputs)
        self.mechanics = reed_mechanics(
            reference["components"]["reed"]["geometry"]["leaf_profile"],
            inputs["free_length_m"], inputs["young_modulus_pa"], inputs["reed_density_kg_m3"])
        self.equilibrium = equilibrium(inputs, self.mechanics)
        self.omega = 2*math.pi*self.mechanics["natural_frequency_hz"]
        self.scale = 2*math.pi*inputs["frequency_max_hz"]

    def characteristic(self, lam):
        """Dimensionless determinant of tract and reed linear equations.

        y positive closes gap; delta_y=-A*p/(K*D).
        delta_U=[G*A/(K*D)-U0/(2P)]*p. Swept volume omitted.
        F=d*D - Zref*(G*A/K-B*D)*n, where Zin/Zref=n/d.
        Clearing D retains reed dynamics, without evaluating at a reed pole.
        """
        s = lam*self.scale
        n, d, _, _ = self.tract.network(s)
        dynamic = 1 + 2*self.inputs["reed_damping_ratio"]*s/self.omega + (s/self.omega)**2
        gain = (self.equilibrium["flow_gap_derivative_m2_s"] *
                self.inputs["effective_pressure_area_m2"] * self.mechanics["compliance_m_n"])
        pressure_derivative = self.equilibrium["flow_pressure_derivative_m3_s_pa"]
        left = d*dynamic
        right = self.tract.zref*(gain-pressure_derivative*dynamic)*n
        return left-right, max(1.0, abs(left)+abs(right))

    def root(self, seed):
        """Damped complex Newton in dimensionless lambda, with residual acceptance."""
        lam = seed/self.scale
        tol = self.inputs["root_tolerance_dimensionless"]
        last_step = None
        for iteration in range(self.inputs["root_max_iterations"] + 1):
            try:
                value, norm = self.characteristic(lam)
                residual = abs(value)/norm
                if residual <= tol:
                    s = lam*self.scale
                    complex_ka = self.tract.maximum_ka*abs(lam)
                    if complex_ka > self.inputs["maximum_radiation_ka"]:
                        return {"converged": False, "reason": "complex-frequency low-ka guard",
                                "iterations": iteration, "normalized_residual": residual,
                                "maximum_outlet_complex_ka": complex_ka}
                    if abs(lam.real) > .5 or not 0 < lam.imag <= 1.25:
                        return {"converged": False, "reason": "complex root outside search domain",
                                "iterations": iteration, "normalized_residual": residual}
                    return {"converged": True, "iterations": iteration,
                            "normalized_residual": residual, "characteristic": cpair(value),
                            "frequency_hz": s.imag/(2*math.pi), "growth_rate_per_s": s.real,
                            "complex_frequency_s_per_s": cpair(s),
                            "maximum_outlet_complex_ka": complex_ka,
                            "branch_validity": "within complex-frequency low-ka guard",
                            "last_step_dimensionless": last_step}
                if iteration == self.inputs["root_max_iterations"]:
                    break
                h = 1e-6*max(1, abs(lam))
                deriv = (self.characteristic(lam+h)[0]-self.characteristic(lam-h)[0])/(2*h)
                if abs(deriv) < 1e-20:
                    return {"converged": False, "reason": "zero Newton derivative",
                            "iterations": iteration, "normalized_residual": residual}
                step = value/deriv
                if abs(step) > .25:
                    step *= .25/abs(step)
                accepted = False
                for j in range(12):
                    candidate = lam-step/(2**j)
                    if abs(candidate.real) > .5 or not 0 < candidate.imag <= 1.25:
                        continue
                    v, scale = self.characteristic(candidate)
                    if abs(v)/scale < residual:
                        last_step = abs(candidate-lam)
                        lam, accepted = candidate, True
                        break
                if not accepted:
                    return {"converged": False, "reason": "line search failed",
                            "iterations": iteration, "normalized_residual": residual}
            except (OverflowError, ZeroDivisionError, ModelError) as exc:
                return {"converged": False, "reason": f"numerical evaluation failed: {exc}",
                        "iterations": iteration}
        return {"converged": False, "reason": "iteration limit",
                "iterations": self.inputs["root_max_iterations"], "normalized_residual": residual}

    def solve(self):
        lo, hi, step = (self.inputs[k] for k in ("frequency_min_hz", "frequency_max_hz", "scan_step_hz"))
        frequencies = [lo+i*step for i in range(int((hi-lo)/step)+1)]
        if frequencies[-1] < hi:
            frequencies.append(hi)
        samples = [self.tract.diagnostics(f) for f in frequencies]
        peaks = [samples[i] for i in range(1, len(samples)-1)
                 if samples[i]["impedance_magnitude_pa_s_m3"] >
                 max(samples[i-1]["impedance_magnitude_pa_s_m3"],
                     samples[i+1]["impedance_magnitude_pa_s_m3"])]
        # Regular seeds plus scan peaks and the isolated reed frequency.
        seeds = {lo+(hi-lo)*i/24 for i in range(25)}
        seeds.update(p["frequency_hz"] for p in sorted(
            peaks, key=lambda p: p["impedance_magnitude_pa_s_m3"], reverse=True)[:24])
        if lo <= self.omega/(2*math.pi) <= hi:
            seeds.add(self.omega/(2*math.pi))
        attempts, modes = [], []
        for f in sorted(seeds):
            for growth in (0.0, -.015*self.scale, .015*self.scale):
                result = self.root(complex(growth, 2*math.pi*f))
                result["seed_frequency_hz"] = f
                result["seed_growth_rate_per_s"] = growth
                result["attempt_status"] = "converged" if result["converged"] else "failed"
                attempts.append(result)
                if not result["converged"]:
                    continue
                if not lo <= result["frequency_hz"] <= hi:
                    result["accepted_in_band"] = False
                    result["attempt_status"] = "converged_outside_band"
                    continue
                result["accepted_in_band"] = True
                s = complex(result["growth_rate_per_s"], 2*math.pi*result["frequency_hz"])
                if any(abs(s-complex(m["growth_rate_per_s"], 2*math.pi*m["frequency_hz"])) <
                       1e-5*self.scale for m in modes):
                    result["attempt_status"] = "duplicate_mode"
                    continue
                result["attempt_status"] = "accepted_mode"
                mode = dict(result)
                mode["linear_growth_indicator"] = (
                    "growing" if s.real > 1e-6*self.scale else
                    "decaying" if s.real < -1e-6*self.scale else "near-neutral")
                mode["bore_impedance_at_real_frequency_pa_s_m3"] = cpair(
                    self.tract.impedance(2j*math.pi*mode["frequency_hz"]))
                modes.append(mode)
        modes.sort(key=lambda m: m["frequency_hz"])
        return {
            "numerical_status": "converged_modes_found" if modes else "no_converged_in_band_modes",
            "time_convention": "exp(s*t); s=growth_rate_per_s + i*2*pi*frequency_hz",
            "reed": self.mechanics, "equilibrium": self.equilibrium,
            "assembly": {
                "horn_full_centreline_length_m": self.geometry_horn_length(),
                "horn_retained_centreline_length_m": self.geometry_horn_length()-self.inputs["horn_overlap_m"],
                "horn_plug_retained_length_m": self.tract.geometry["bore"]["horn_plug_length_m"],
                "residual_reed_seat_length_m": self.inputs["residual_reed_seat_length_m"],
                "reed_channel_acoustic_length_m": self.inputs["reed_channel_acoustic_length_m"],
            },
            "validity": {"minimum_supported_frequency_hz": MIN_FREQUENCY_HZ,
                         "maximum_outlet_ka_in_band": self.tract.maximum_ka,
                         "swept_volume_admittance": "omitted"},
            "radiation_normalization": {
                "excitation": "inlet pressure peak phasor held fixed at each real scan frequency",
                "excitation_pressure_pa": self.inputs["excitation_pressure_pa"],
                "power_convention": "0.5*Re(Zradiation)*abs(U_peak)^2; independent outlet sum",
            },
            "bore_resonance_scan_peaks": peaks, "bore_scan": samples,
            "coupled_linearized_modes": modes,
            "root_search": {"attempts": attempts, "attempt_count": len(attempts),
                            "converged_attempt_count": sum(a["converged"] for a in attempts),
                            "complete_mode_enumeration": False,
                            "seed_policy": "25 uniform frequencies, up to 24 strongest scan peaks, "
                                           "in-band reed natural frequency; three initial growth rates",
                            "growth_search_bound_per_s": .5*self.scale},
        }

    def geometry_horn_length(self):
        return self.tract.geometry["horn_sections"][-1]["s_m"]


def solve_record(reference, inputs, model_revision=REVISION):
    """Solve in-memory data; caller owns reference provenance/model validation.

    Unlike the CLI, this API does not load a dataset or authenticate snapshot
    bytes against a configuration manifest.
    """
    if reference.get("schema_version") != 1 or not reference.get("id"):
        raise ModelError("reference requires schema_version=1 and id")
    results = CoupledModel(reference, inputs).solve()
    results["reference_component_ids"] = {
        "reed": reference["components"]["reed"]["id"],
        "chanter": reference["components"][inputs["variant"]]["id"],
    }
    return {
        "record_type": "solver_result", "schema_version": 1,
        "id": inputs["id"]+"-result", "configuration_id": reference["id"],
        "model_revision": model_revision, "input_id": inputs["id"], "variant": inputs["variant"],
        "status": "uncalibrated", "inputs": inputs, "results": results,
        "limitations": LIMITATIONS,
    }


def decode_json(text):
    from data import loads
    value = loads(text)
    # Also reject exponent overflow (e.g. 1e999), which JSON parse_constant
    # cannot catch because it is syntactically an ordinary numeric literal.
    def check_finite(child):
        if type(child) in (float, int) and not math.isfinite(child):
            raise ModelError("non-finite JSON number")
        if isinstance(child, dict):
            for item in child.values():
                check_finite(item)
        elif isinstance(child, list):
            for item in child:
                check_finite(item)
    check_finite(value)
    return value


def load_json(path):
    return decode_json(Path(path).read_text(encoding="utf-8"))


def load_cli_reference(model_path, reference_path):
    """Authenticate the selected bytes against the validated model manifest."""
    from data import load_dataset
    model, configurations, _ = load_dataset(model_path)
    content = Path(reference_path).read_bytes()
    selected = decode_json(content.decode("utf-8"))
    if not isinstance(selected, dict):
        raise ModelError("selected reference must be a configuration object")
    configuration_id = selected.get("id")
    entry = next((row for row in model["configurations"] if row["id"] == configuration_id), None)
    if entry is None or configuration_id not in configurations:
        raise ModelError("selected reference configuration is not registered in model manifest")
    if hashlib.sha256(content).hexdigest() != entry["sha256"]:
        raise ModelError(f"selected reference SHA-256 mismatch: {reference_path}")
    # Use the validated configuration with exactly the registered byte hash.
    return model, configurations[configuration_id]


def is_result_payload(value):
    def record(item):
        return (isinstance(item, dict) and item.get("record_type") == "solver_result"
                and type(item.get("schema_version")) is int and item["schema_version"] == 1
                and isinstance(item.get("id"), str)
                and re.fullmatch(r"[A-Za-z0-9_-]+", item["id"]) is not None)
    return record(value) or (isinstance(value, list) and bool(value) and all(record(r) for r in value))


def check_result_destination(path):
    if path.is_symlink():
        raise ModelError(f"refusing symlink result destination: {path}")
    if path.exists():
        try:
            existing = load_json(path)
        except (ValueError, OSError) as exc:
            raise ModelError(f"refusing to overwrite non-result file: {path}: {exc}") from exc
        if not is_result_payload(existing):
            raise ModelError(f"refusing to overwrite non-solver-result file: {path}")


def persist(path, result):
    """Regenerate result records only; replace atomically in the same directory."""
    path = Path(path)
    if not is_result_payload(result):
        raise ModelError("persist requires a solver_result record or nonempty result array")
    check_result_destination(path)
    text = json.dumps(result, indent=2, allow_nan=False) + "\n"
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8",
                                         dir=path.parent, prefix=f".{path.name}.",
                                         suffix=".tmp", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        check_result_destination(path)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, default=HERE/"reference.json")
    parser.add_argument("--model", type=Path, default=HERE/"model.json")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("solve", help="solve one explicit solver_input JSON")
    run.add_argument("--input", type=Path, required=True)
    run.add_argument("--output", type=Path, help="otherwise print result JSON")
    demo = sub.add_parser("demo", help="solve explicit-assumption demo input list")
    demo.add_argument("--inputs", type=Path, default=HERE/"demo_inputs.json")
    demo.add_argument("--output", type=Path, default=HERE/"demo_results.json")
    args = parser.parse_args(argv)
    try:
        model, reference = load_cli_reference(args.model, args.reference)
        if args.command == "solve":
            result = solve_record(reference, load_json(args.input), model_revision=model["id"])
            successful = result["results"]["numerical_status"] == "converged_modes_found"
            if args.output:
                persist(args.output, result)
                print(f"{result['id']}: {result['results']['numerical_status']} -> {args.output}")
            else:
                print(json.dumps(result, indent=2, allow_nan=False))
        else:
            inputs = load_json(args.inputs)
            if not isinstance(inputs, list) or not inputs:
                raise ModelError("demo inputs must be a nonempty list of solver_input records")
            if len(inputs) > 20:
                raise ModelError("demo batch limited to 20 records")
            if len({i["id"] for i in inputs}) != len(inputs):
                raise ModelError("demo input ids must be unique")
            result = [solve_record(reference, i, model_revision=model["id"]) for i in inputs]
            persist(args.output, result)
            successful = all(r["results"]["numerical_status"] == "converged_modes_found" for r in result)
            for r in result:
                print(f"{r['id']}: {r['results']['numerical_status']}; "
                      f"{len(r['results']['coupled_linearized_modes'])} modes")
            print(f"Persisted {len(result)} UNCALIBRATED records to {args.output}")
        if not successful:
            print("ERROR: no converged in-band coupled modes in at least one record; no pitch fallback", file=sys.stderr)
            return 3
        return 0
    except (ModelError, OSError, KeyError, TypeError, ValueError, OverflowError, ZeroDivisionError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
