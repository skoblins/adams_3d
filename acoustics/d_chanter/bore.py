#!/usr/bin/env python3
"""Real-frequency bore model for piecewise-conical chanters (d-chanter-model-002).

Input impedance seen by the reed for any bore profile, closed (archaic) fingering,
played-mode identification, a harmonic sum-function pressure-pitch predictor and a
hole-position design solver. SI units, exp(j*omega*t). UNCALIBRATED until fitted to
numeric observations: use results differentially against the reference geometry.

The coupled reed/tract root solver stays in solver.py (model 001, cylinders, low ka).
"""

import argparse
import cmath
import copy
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import solver  # noqa: E402
from solver import IDENTITY, ModelError, Tract, cylinder, multiply  # noqa: E402

REVISION = "d-chanter-model-002"
HERE = Path(__file__).resolve().parent
UNFLANGED_FIT_MAX_KA = 3.5
NOTE_IDS = ("c-first", "d-first", "e", "f", "f-sharp", "g", "a", "b-h-between",
            "c-second", "d-second")
CLOSED_FINGERING = {note: [i - 1] if i else [] for i, note in enumerate(NOTE_IDS)}
DEFAULT_PARAMETERS = {
    "air_density_kg_m3": 1.2,
    "sound_speed_m_s": 343.0,
    "reed_channel_acoustic_length_m": 0.02,
    "reed_equivalent_volume_m3": 0.0,
    "residual_reed_seat_length_m": 0.005,
    "horn_overlap_m": 0.01,
    "viscothermal_loss_factor": 1.0,
    "hole_loss_resistance_pa_s_m3": 1e4,
    "tone_hole_junction_correction_radius_ratio": 0.5,
    "scan_min_hz": 150.0,
    "scan_max_hz": 4000.0,
    "scan_step_hz": 2.0,
    "harmonics": 5,
    "harmonic_weight": 0.3,
}


def radiation_unflanged(frequency_hz, radius_m, rho, sound_speed):
    """Unflanged-pipe radiation impedance, Silva et al. (2009) fit, ka <= 3.5.

    |R| = (1 + 0.2ka - 0.084(ka)^2) / (1 + 0.2ka + 0.416(ka)^2)
    l/a = 0.6133 (1 + 0.044(ka)^2) / (1 + 0.19(ka)^2) - 0.02 sin^2(2ka)
    R = -|R| exp(-2jkl);  Z = Zc (1 + R) / (1 - R)
    """
    k = 2 * math.pi * frequency_hz / sound_speed
    ka = k * radius_m
    if not 0 < ka <= UNFLANGED_FIT_MAX_KA:
        raise ModelError(f"outside unflanged radiation fit validity: ka={ka:.4g}")
    magnitude = (1 + .2*ka - .084*ka**2) / (1 + .2*ka + .416*ka**2)
    end = radius_m * (.6133*(1 + .044*ka**2)/(1 + .19*ka**2) - .02*math.sin(2*ka)**2)
    reflection = -magnitude * cmath.exp(-2j * k * end)
    return rho * sound_speed / (math.pi * radius_m**2) * (1 + reflection) / (1 - reflection)


def wall_loss(frequency_hz, radius_m, factor):
    """Viscothermal boundary-layer attenuation alpha ~ 3e-5 sqrt(f)/a [Np/m]."""
    return factor * 3e-5 * math.sqrt(frequency_hz) / radius_m


def cone(s, length_m, radius_in_m, radius_out_m, rho, sound_speed, zref, loss_per_m=0.0):
    """Spherical-wave truncated cone; [p, Zref*U]_in = T [p, Zref*U]_out.

    p = (A exp(-g (x - x_in)) + B exp(g (x - x_in))) / x, x = distance from the apex,
    U = -S(x)/(rho s) dp/dx and T = M(x_in) M(x_out)^-1 (det M(x) = 0 never occurs).
    Cylinder fallback for negligible taper.
    """
    if abs(radius_out_m - radius_in_m) < 1e-9:
        return cylinder(s, length_m, math.pi*radius_in_m**2, rho, sound_speed, zref, loss_per_m)
    gamma = s / sound_speed + loss_per_m
    x_in = radius_in_m * length_m / (radius_out_m - radius_in_m)
    x_out = x_in + length_m

    def basis(x, radius):
        factor = -math.pi * radius**2 / (rho * s) * zref
        columns = []
        for sign in (-1, 1):
            e = cmath.exp(sign * gamma * (x - x_in))
            columns.append((e / x, factor * (sign * gamma * e / x - e / x**2)))
        return columns[0][0], columns[1][0], columns[0][1], columns[1][1]

    m_in, m_out = basis(x_in, radius_in_m), basis(x_out, radius_out_m)
    det = m_out[0]*m_out[3] - m_out[1]*m_out[2]
    return multiply(m_in, (m_out[3]/det, -m_out[1]/det, -m_out[2]/det, m_out[0]/det))


def profile_diameter(profile, z):
    """Linear interpolation of [[z_from_bell_m, diameter_m], ...] (sorted by z)."""
    if not profile[0][0] - 1e-12 <= z <= profile[-1][0] + 1e-12:
        raise ModelError(f"z={z} outside bore profile")
    for (za, da), (zb, db) in zip(profile, profile[1:]):
        if z <= zb:
            return da + (db - da) * (z - za) / (zb - za)
    return profile[-1][1]


def validate_geometry(geometry):
    bore = geometry["bore"]
    profile = bore["profile"]
    if len(profile) < 2 or profile[0][0] != 0 or not math.isclose(profile[-1][0], bore["length_m"]):
        raise ModelError("bore profile must span z_from_bell 0..length_m")
    if any(b[0] <= a[0] for a, b in zip(profile, profile[1:])) or min(d for _, d in profile) <= 0:
        raise ModelError("bore profile z must increase and diameters be positive")
    holes = geometry["holes"]
    if sorted(h["index"] for h in holes) != list(range(len(holes))):
        raise ModelError("hole indices must be 0..n-1")
    for hole in holes:
        if not 0 < hole["z_from_bell_m"] < bore["length_m"] or min(hole["diameter_m"], hole["chimney_m"]) <= 0:
            raise ModelError(f"invalid hole {hole['index']}")


def geometry_from_reference(reference, variant):
    """Model-002 geometry (explicit bore profile) from a model-001 configuration."""
    source = reference["components"][variant]["geometry"]
    bore = source["bore"]
    reed = reference["components"]["reed"]["geometry"]
    profile = bore.get("profile") or [[0.0, bore["diameter_m"]], [bore["length_m"], bore["diameter_m"]]]
    return {
        "reed_channel_radius_m": reed["inner_channel_radius_m"],
        "bore": {"length_m": bore["length_m"], "profile": profile,
                 "horn_plug_length_m": bore["horn_plug_length_m"],
                 "horn_plug_diameter_m": bore.get("horn_plug_diameter_m", profile[0][1]),
                 "reed_seat_diameter_m": bore["reed_seat_diameter_m"]},
        "holes": [{k: h[k] for k in ("index", "z_from_bell_m", "diameter_m", "chimney_m")}
                  for h in source["holes"]],
        "horn_sections": source["horn_sections"],
    }


class Bore:
    """Input impedance at the reed-channel inlet for one geometry and parameter set."""

    def __init__(self, geometry, parameters=None):
        validate_geometry(geometry)
        self.g = geometry
        self.p = dict(DEFAULT_PARAMETERS, **(parameters or {}))
        self.rho, self.c = self.p["air_density_kg_m3"], self.p["sound_speed_m_s"]
        self.zref = self.rho * self.c / (math.pi * (geometry["bore"]["profile"][-1][1]/2)**2)
        self.horn = Tract.trim_horn(geometry["horn_sections"], self.p["horn_overlap_m"])
        self.bell_radius = math.sqrt(self.horn[-1]["area_m2"] / math.pi)
        self.elements = self._elements()

    def _elements(self):
        g, p = self.g, self.p
        bore = g["bore"]
        out = [("cyl", p["reed_channel_acoustic_length_m"], g["reed_channel_radius_m"]),
               ("cyl", p["residual_reed_seat_length_m"], bore["reed_seat_diameter_m"]/2)]
        cuts = sorted({z for z, _ in bore["profile"]} | {h["z_from_bell_m"] for h in g["holes"]},
                      reverse=True)
        holes = {h["z_from_bell_m"]: h for h in g["holes"]}
        for z0, z1 in zip(cuts, cuts[1:]):
            r0 = profile_diameter(bore["profile"], z0) / 2
            r1 = profile_diameter(bore["profile"], z1) / 2
            out.append(("cone", z0 - z1, r0, r1))
            if z1 in holes:
                out.append(("hole", holes[z1]))
        out.append(("cyl", bore["horn_plug_length_m"], bore["horn_plug_diameter_m"]/2))
        for a, b in zip(self.horn, self.horn[1:]):
            for j in range(4):
                t = (j + .5) / 4
                area = a["area_m2"] + t * (b["area_m2"] - a["area_m2"])
                out.append(("cyl", (b["s_m"] - a["s_m"]) / 4, math.sqrt(area / math.pi)))
        return [e for e in out if e[0] == "hole" or e[1] > 0]

    def _branch(self, s, f, hole, opened):
        radius = hole["diameter_m"] / 2
        area = math.pi * radius**2
        t = cylinder(s, hole["chimney_m"], area, self.rho, self.c, self.zref,
                     wall_loss(f, radius, self.p["viscothermal_loss_factor"]))
        if opened:
            load = radiation_unflanged(f, radius, self.rho, self.c) / self.zref
            numerator, denominator = t[0]*load + t[1], t[2]*load + t[3]
        else:
            numerator, denominator = t[0], t[2]
        correction = (self.p["hole_loss_resistance_pa_s_m3"] +
                      s * self.rho * self.p["tone_hole_junction_correction_radius_ratio"] * radius / area)
        numerator += correction / self.zref * denominator
        return denominator / numerator

    def impedance(self, frequency_hz, open_holes):
        f = frequency_hz
        s = 2j * math.pi * f
        loss = self.p["viscothermal_loss_factor"]
        total = IDENTITY
        for element in self.elements:
            kind = element[0]
            if kind == "cyl":
                _, length, radius = element
                m = cylinder(s, length, math.pi*radius**2, self.rho, self.c, self.zref,
                             wall_loss(f, radius, loss))
            elif kind == "cone":
                _, length, r0, r1 = element
                m = cone(s, length, r0, r1, self.rho, self.c, self.zref,
                         wall_loss(f, (r0 + r1) / 2, loss))
            else:
                hole = element[1]
                m = (1+0j, 0j, self._branch(s, f, hole, hole["index"] in open_holes), 1+0j)
            total = multiply(total, m)
        load = radiation_unflanged(f, self.bell_radius, self.rho, self.c) / self.zref
        z = self.zref * (total[0]*load + total[1]) / (total[2]*load + total[3])
        volume = self.p["reed_equivalent_volume_m3"]
        if volume:
            z = 1 / (1/z + s * volume / (self.rho * self.c**2))
        return z

    def peaks(self, open_holes):
        """Refined |Z| maxima over the scan band: [(frequency_hz, |Z|, Re Z), ...]."""
        lo, hi, step = (self.p[k] for k in ("scan_min_hz", "scan_max_hz", "scan_step_hz"))
        hi = min(hi, UNFLANGED_FIT_MAX_KA * self.c / (2*math.pi*self.bell_radius))
        fs = [lo + i*step for i in range(int((hi - lo) / step) + 1)]
        mags = [abs(self.impedance(f, open_holes)) for f in fs]
        out = []
        for i in range(1, len(fs) - 1):
            if mags[i] > mags[i-1] and mags[i] >= mags[i+1]:
                f = self._golden(lambda x: -abs(self.impedance(x, open_holes)), fs[i-1], fs[i+1])
                z = self.impedance(f, open_holes)
                out.append((f, abs(z), z.real))
        return out

    @staticmethod
    def _golden(func, a, b, tol=1e-4):
        ratio = (math.sqrt(5) - 1) / 2
        c, d = b - ratio*(b - a), a + ratio*(b - a)
        fc, fd = func(c), func(d)
        while b - a > tol:
            if fc < fd:
                b, d, fd = d, c, fc
                c = b - ratio*(b - a)
                fc = func(c)
            else:
                a, c, fc = c, d, fd
                d = a + ratio*(b - a)
                fd = func(d)
        return (a + b) / 2

    def sum_function(self, f, open_holes, weight):
        """Benade sum function: Re Z(f) + sum_n weight^(n-1) Re Z(n f)."""
        total = 0.0
        for n in range(1, self.p["harmonics"] + 1):
            fn = n * f
            if fn * 2*math.pi*self.bell_radius / self.c > UNFLANGED_FIT_MAX_KA:
                break
            total += weight**(n - 1) * self.impedance(fn, open_holes).real
        return total

    def regime(self, open_holes, mode_hz, weight):
        """Playing frequency maximizing the sum function near a bore resonance."""
        return self._golden(lambda f: -self.sum_function(f, open_holes, weight),
                            mode_hz * 2**(-.6/12), mode_hz * 2**(.6/12))


def cents(a, b):
    return 1200 * math.log2(a / b)


def played_modes(bore, fingering=CLOSED_FINGERING, targets=None):
    """Identify the played resonance per note.

    With targets (Hz per note) the nearest |Z| peak wins. Without targets the scale
    is followed upward: each note takes the lowest strong peak (|Z| >= 25 % of that
    fingering's maximum) at least half a semitone above the previous note.
    """
    result = {}
    previous = None
    for note, holes in fingering.items():
        peaks = bore.peaks(set(holes))
        if not peaks:
            raise ModelError(f"no resonance for {note}")
        if targets:
            chosen = min(peaks, key=lambda p: abs(cents(p[0], targets[note])))
        else:
            strong = max(p[1] for p in peaks) * .25
            window = [p for p in peaks if p[1] >= strong and
                      (previous is None or cents(p[0], previous) >= 50)]
            if not window:
                raise ModelError(f"no strong resonance for {note} above the previous note")
            chosen = window[0]
        result[note] = {"frequency_hz": chosen[0], "impedance_magnitude": chosen[1],
                        "open_holes": sorted(holes)}
        previous = chosen[0]
    return result


def pressure_pitch(bore, modes, fingering=CLOSED_FINGERING, weight=None, reed_volume_step_m3=1e-7):
    """Two pressure-pitch indicators per note (hypotheses, compare differentially).

    harmonic_pull_cents (H1): sum-function regime shift from soft (fundamental only)
    to loud (harmonic weight); follows the inharmonicity of the upper resonances.
    reed_compliance_cents (H2): played-mode shift for a small added reed equivalent
    volume. Below the reed resonance more blowing pressure raises the effective reed
    compliance, so pitch falls in proportion to this number; it scales with the
    bore input impedance.
    """
    weight = bore.p["harmonic_weight"] if weight is None else weight
    stiffer = Bore(bore.g, dict(bore.p, reed_equivalent_volume_m3=bore.p["reed_equivalent_volume_m3"]
                                + reed_volume_step_m3))
    out = {}
    for note, mode in modes.items():
        holes = set(fingering[note])
        f1 = mode["frequency_hz"]
        soft = bore.regime(holes, f1, 0.0)
        loud = bore.regime(holes, f1, weight)
        peaks = bore.peaks(holes)
        upper = [p for p in peaks if p[0] > 2.2 * f1]
        shifted = min(stiffer.peaks(holes), key=lambda p: abs(cents(p[0], f1)))[0]
        out[note] = {"soft_hz": soft, "loud_hz": loud, "harmonic_pull_cents": cents(loud, soft),
                     "reed_compliance_cents": cents(shifted, f1),
                     "second_resonance_vs_3f1_cents": cents(upper[0][0], 3 * f1) if upper else None}
    return out


def _secant(error, x0, step, tolerance, limit=14):
    """Root of a monotonic scalar error(x) [cents]; returns (x, error)."""
    e0 = error(x0)
    if abs(e0) <= tolerance:
        return x0, e0
    x1 = x0 + step
    for _ in range(limit):
        e1 = error(x1)
        if abs(e1) <= tolerance or e1 == e0:
            return x1, e1
        x0, e0, x1 = x1, e1, x1 - e1 * (x1 - x0) / (e1 - e0)
    return x1, error(x1)


def scale_length(geometry, length_m):
    """Stretch the bore profile and hole positions to a new bore length."""
    factor = length_m / geometry["bore"]["length_m"]
    geometry["bore"]["length_m"] = length_m
    geometry["bore"]["profile"] = [[z * factor, d] for z, d in geometry["bore"]["profile"]]
    for hole in geometry["holes"]:
        hole["z_from_bell_m"] *= factor


def design(geometry, parameters, targets, hole_ratios, fingering=CLOSED_FINGERING,
           tolerance_cents=0.1, sweeps=20, minimum_spacing_m=0.008, edge_margin_m=0.006):
    """Solve bore length and hole positions so every played mode hits its target.

    The all-closed note sets the bore length (profile and holes stretch with it);
    each single-hole note sets its hole position. Hole diameter = ratio x local bore
    diameter. Sweeps repeat because closed holes and the length load all notes.
    Returns (geometry, report with per-note error in cents).
    """
    g = copy.deepcopy(geometry)
    hole = {h["index"]: h for h in g["holes"]}
    closed = [note for note, holes in fingering.items() if not holes]
    single = {note: holes[0] for note, holes in fingering.items() if len(holes) == 1}

    def place(index, z):
        length = g["bore"]["length_m"]
        if not edge_margin_m <= z <= length - edge_margin_m:
            raise ModelError(f"hole {index} solved outside the bore: z={z*1e3:.1f} mm "
                             f"(bore {length*1e3:.1f} mm)")
        hole[index]["z_from_bell_m"] = z
        hole[index]["diameter_m"] = hole_ratios[index] * profile_diameter(g["bore"]["profile"], z)

    def error(note):
        mode = played_modes(Bore(g, parameters), {note: fingering[note]}, {note: targets[note]})
        return cents(mode[note]["frequency_hz"], targets[note])

    for index, h in hole.items():
        place(index, h["z_from_bell_m"])
    worst = None
    for _ in range(sweeps):
        worst = 0.0
        for note in closed:
            def length_error(length):
                scale_length(g, length)
                for index, h in hole.items():
                    place(index, h["z_from_bell_m"])
                return error(note)
            length0 = g["bore"]["length_m"]
            e0 = length_error(length0)
            worst = max(worst, abs(e0))
            _secant(length_error, length0, .002 if e0 > 0 else -.002, tolerance_cents)
        for note, index in single.items():
            def hole_error(z, note=note, index=index):
                place(index, z)
                return error(note)
            z0 = hole[index]["z_from_bell_m"]
            e0 = hole_error(z0)
            worst = max(worst, abs(e0))
            _secant(hole_error, z0, -.001 if e0 > 0 else .001, tolerance_cents)
        if worst <= tolerance_cents:
            break
    zs = sorted(h["z_from_bell_m"] for h in g["holes"])
    if any(b - a < minimum_spacing_m for a, b in zip(zs, zs[1:])):
        raise ModelError("solved holes closer than the minimum spacing")
    final = played_modes(Bore(g, parameters), fingering, targets)
    report = {note: {"target_hz": targets[note], "frequency_hz": m["frequency_hz"],
                     "error_cents": cents(m["frequency_hz"], targets[note])}
              for note, m in final.items()}
    return g, report


def conical_geometry(reference_geometry, reed_end_d, bell_end_d):
    """Linear taper between the reed end and the bell end; horn plug at the bell diameter."""
    g = copy.deepcopy(reference_geometry)
    length = g["bore"]["length_m"]
    g["bore"]["profile"] = [[0.0, bell_end_d], [length, reed_end_d]]
    g["bore"]["horn_plug_diameter_m"] = bell_end_d
    return g


def hole_ratios(geometry):
    """Hole diameter / local bore diameter per hole index."""
    return {h["index"]: h["diameter_m"] / profile_diameter(geometry["bore"]["profile"],
                                                          h["z_from_bell_m"])
            for h in geometry["holes"]}


def analyse(geometry, parameters=None, targets=None):
    model = Bore(geometry, parameters)
    modes = played_modes(model, targets=targets)
    return modes, pressure_pitch(model, modes)


def print_analysis(modes, shifts, baseline=None):
    for note in NOTE_IDS:
        m, s = modes[note], shifts[note]
        line = (f"  {note:12s} {m['frequency_hz']:8.2f} Hz  H1 {s['harmonic_pull_cents']:+6.2f} c"
                f"  H2 {s['reed_compliance_cents']:+6.2f} c")
        if baseline:
            line += f" (x{s['reed_compliance_cents'] / baseline[note]['reed_compliance_cents']:.2f})"
        print(line)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, default=HERE / "reference.json")
    parser.add_argument("--variant", default="round")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("analyse", help="played modes and pressure-pitch indicators of the reference")
    run = sub.add_parser("design", help="solve bore length and holes of a linear taper so every "
                                        "played mode matches the reference prediction")
    run.add_argument("--reed-d", type=float, required=True, help="bore diameter at the reed end, mm")
    run.add_argument("--bell-d", type=float, required=True, help="bore diameter at the bell end, mm")
    run.add_argument("--output", type=Path, help="write the design record as JSON")
    args = parser.parse_args(argv)
    try:
        reference = solver.load_json(args.reference)
        geometry = geometry_from_reference(reference, args.variant)
        modes, shifts = analyse(geometry)
        print(f"reference {reference['id']} ({args.variant}), {REVISION} UNCALIBRATED")
        print_analysis(modes, shifts)
        if args.command == "design":
            targets = {n: m["frequency_hz"] for n, m in modes.items()}
            ratios = hole_ratios(geometry)
            solved, report = design(conical_geometry(geometry, args.reed_d / 1e3, args.bell_d / 1e3),
                                    None, targets, ratios)
            new_modes, new_shifts = analyse(solved, targets=targets)
            print(f"design reed {args.reed_d} mm -> bell {args.bell_d} mm, "
                  f"bore length {solved['bore']['length_m'] * 1e3:.2f} mm")
            print_analysis(new_modes, new_shifts, shifts)
            record = {
                "record_type": "bore_design", "model_revision": REVISION, "status": "uncalibrated",
                "reference_configuration_id": reference["id"], "variant": args.variant,
                "bore_reed_d_mm": args.reed_d, "bore_bell_d_mm": args.bell_d,
                "pipe_len_mm": round(solved["bore"]["length_m"] * 1e3, 2),
                "holes": [{"index": h["index"], "z_from_bell_mm": round(h["z_from_bell_m"] * 1e3, 2),
                           "diameter_mm": round(h["diameter_m"] * 1e3, 3),
                           "ratio": round(ratios[h["index"]], 4)} for h in solved["holes"]],
                "notes": {n: {"target_hz": round(r["target_hz"], 2), "error_cents": round(r["error_cents"], 3),
                              "harmonic_pull_cents": round(new_shifts[n]["harmonic_pull_cents"], 3),
                              "reed_compliance_cents": round(new_shifts[n]["reed_compliance_cents"], 3),
                              "reference_reed_compliance_cents":
                                  round(shifts[n]["reed_compliance_cents"], 3)}
                          for n, r in report.items()},
            }
            if args.output:
                args.output.write_text(json.dumps(record, indent=2) + "\n")
                print(f"wrote {args.output}")
        return 0
    except (ModelError, OSError, KeyError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
