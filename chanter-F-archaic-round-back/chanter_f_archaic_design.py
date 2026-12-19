#!/usr/bin/env python3
"""Scale the tested layout using reported pitch deviations and the uncalibrated bore model."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ACOUSTICS = HERE.parent / "acoustics" / "d_chanter"
sys.path.insert(0, str(ACOUSTICS))
import bore as B  # noqa: E402
import data  # noqa: E402
import pitch_feedback  # noqa: E402
import solver  # noqa: E402

OUTPUT = HERE / "design.json"
BASELINE = HERE.parent / "chanter-F-sharp-archaic-round-back" / "design.json"
TESTED_CAD = BASELINE.parent / "tested-reference.FCStd"
FEEDBACK = BASELINE.parent / "playing-feedback.json"
R_BOTTOM_MM, R_TOP_MM = 12.0, 8.0     # circular front radius at z=0 and z=pipe_len (round-back minor)
TONIC_ID = "f"                         # nominal F fingering, reported to sound F-sharp
REED_CHANGE_PITCH_RAISE_CENTS = 75.0
REED_CHANGE_AXIAL_SCALE = 2 ** (-REED_CHANGE_PITCH_RAISE_CENTS / 1200)


def update_chimneys(g):
    length = g["bore"]["length_m"]
    for h in g["holes"]:
        wall = (R_BOTTOM_MM + (R_TOP_MM - R_BOTTOM_MM) * h["z_from_bell_m"] / length) / 1e3
        h["chimney_m"] = wall - B.profile_diameter(g["bore"]["profile"], h["z_from_bell_m"]) / 2


def solve():
    reference = solver.load_json(ACOUSTICS / "reference.json")
    baseline = solver.load_json(BASELINE)
    if len(baseline["holes"]) != 8 or [h["index"] for h in baseline["holes"]] != list(range(8)):
        raise B.ModelError("F-sharp reference must have eight ordered holes")
    feedback_bytes = FEEDBACK.read_bytes()
    baseline_hash = hashlib.sha256(BASELINE.read_bytes()).hexdigest()
    fit = pitch_feedback.fit(
        data.loads(feedback_bytes.decode()), [n["id"] for n in baseline["notes"]],
        baseline_hash, hashlib.sha256(TESTED_CAD.read_bytes()).hexdigest())
    g = B.geometry_from_reference(reference, "round")
    B.scale_length(g, baseline["pipe_len_mm"] / 1000)
    g["holes"] = [{
        "index": h["index"], "z_from_bell_m": h["pos"] * baseline["pipe_len_mm"] / 1000,
        "diameter_m": h["diameter_mm"] / 1000, "chimney_m": h["chimney_mm"] / 1000,
    } for h in baseline["holes"]]
    update_chimneys(g)
    fingering = {n["id"]: n["open_holes"] for n in baseline["notes"]}
    old_targets = {n["id"]: n["model_hz"] for n in baseline["notes"]}
    modes = B.played_modes(B.Bore(g), fingering, old_targets)
    baseline_hz = {note: result["frequency_hz"] for note, result in modes.items()}
    desired_shifts = {}
    for note in fingering:
        response = fit["response_per_modeled_cent"][note]
        if response <= 1e-9:
            raise B.ModelError(f"{note}: feedback indicates a non-positive pitch response; target cannot be solved")
        desired_shifts[note] = -fit["deviation_cents"][note] / response
    targets = {note: frequency * 2 ** (desired_shifts[note] / 1200)
               for note, frequency in baseline_hz.items()}

    def tonic_error(length):
        if length <= 0:
            raise B.ModelError("tonic solver attempted a non-positive bore length")
        B.scale_length(g, length)
        update_chimneys(g)
        mode = B.played_modes(B.Bore(g), {TONIC_ID: fingering[TONIC_ID]},
                              {TONIC_ID: targets[TONIC_ID]})
        return B.cents(mode[TONIC_ID]["frequency_hz"], targets[TONIC_ID])

    step = 0.01 if desired_shifts[TONIC_ID] < 0 else -0.01
    length, error = B._secant(tonic_error, g["bore"]["length_m"], step, 0.02)
    if length <= 0 or abs(error) > 0.1:
        raise B.ModelError(f"unable to solve the bore for the tonic: {error:+.3f} cents")

    # Keep the saved fractional positions exactly; they drive the CAD hole centres.
    unadjusted_length_mm = round(length * 1e3, 2)
    B.scale_length(g, unadjusted_length_mm / 1e3)
    update_chimneys(g)
    unadjusted_modes = B.played_modes(B.Bore(g), fingering, targets)
    length_mm = round(unadjusted_length_mm * REED_CHANGE_AXIAL_SCALE, 2)
    B.scale_length(g, length_mm / unadjusted_length_mm)
    update_chimneys(g)
    modes = B.played_modes(B.Bore(g), fingering, targets)
    zs = sorted(h["z_from_bell_m"] for h in g["holes"])
    if min(b - a for a, b in zip(zs, zs[1:])) < 0.008:
        raise B.ModelError("holes closer than 8 mm")

    holes = []
    for h, source in zip(g["holes"], baseline["holes"]):
        z_mm = h["z_from_bell_m"] * 1e3
        holes.append({
            "index": h["index"], "note": source["note"], "note_id": source["note_id"],
            "reference_hole_index": source["reference_hole_index"],
            "z_mm": round(z_mm, 2), "pos": source["pos"],
            "diameter_mm": round(h["diameter_m"] * 1e3, 3), "angle_deg": source["angle_deg"],
            "chimney_mm": round(h["chimney_m"] * 1e3, 3),
        })
    notes = []
    for source in baseline["notes"]:
        note = source["id"]
        f = modes[note]["frequency_hz"]
        shift = B.cents(f, baseline_hz[note])
        reed_adjustment_shift = B.cents(f, unadjusted_modes[note]["frequency_hz"])
        if abs(reed_adjustment_shift - REED_CHANGE_PITCH_RAISE_CENTS) > 0.2:
            raise B.ModelError(
                f"{note}: axial adjustment is {reed_adjustment_shift:+.3f} cents, "
                f"expected {REED_CHANGE_PITCH_RAISE_CENTS:.3f}")
        estimated_error = fit["deviation_cents"][note] + fit["response_per_modeled_cent"][note] * shift
        notes.append({
            "label": source["label"], "id": note, "open_holes": fingering[note],
            "baseline_model_hz": round(baseline_hz[note], 3),
            "fitted_reference_deviation_cents": fit["deviation_cents"][note],
            "fitted_response_per_modeled_cent": fit["response_per_modeled_cent"][note],
            "fitted_response_method": fit["response_method"][note],
            "offset_cents": desired_shifts[note],
            "target_hz": round(targets[note], 3), "model_hz": round(f, 3),
            "error_cents": round(estimated_error, 3),
            "modeled_shift_cents": round(shift, 3),
            "reed_change_unadjusted_model_hz": round(
                unadjusted_modes[note]["frequency_hz"], 3),
            "reed_change_modeled_shift_cents": round(reed_adjustment_shift, 3),
        })
    return {
        "record_type": "chanter_design", "status": "uncalibrated", "model_revision": B.REVISION,
        "reference_configuration_id": reference["id"], "reference_variant": "round",
        "baseline_project": "chanter-F-sharp-archaic-round-back",
        "baseline_design_sha256": baseline_hash,
        "pitch_feedback_sha256": hashlib.sha256(feedback_bytes).hexdigest(),
        "pitch_feedback_observation_ids": fit["observation_ids"],
        "pitch_feedback_reports_per_note": fit["reports_per_note"],
        "reported_baseline_tonic": "F#",
        "reed_change": "30% more economic reed; empirical absolute pitch unreported",
        "reed_change_pitch_raise_cents": REED_CHANGE_PITCH_RAISE_CENTS,
        "reed_change_axial_scale": REED_CHANGE_AXIAL_SCALE,
        "reed_change_unadjusted_pipe_len_mm": unadjusted_length_mm,
        "assumption": "uniform axial scaling preserves hole-position ratios; empirical reference deviations are combined with uncalibrated modeled changes under comparable reed, horn and playing conditions; uncertainty is unknown",
        "tonic_note_id": TONIC_ID,
        "axial_scale": length_mm / baseline["pipe_len_mm"],
        "fingering": "closed (archaic): all holes closed plays C; each other note opens only its own hole",
        "tonic": "F",
        "pipe_len_mm": length_mm, "pipe_in_d_mm": round(g["bore"]["profile"][0][1] * 1e3, 3),
        "outer_radius_mm": {"bell": R_BOTTOM_MM, "reed": R_TOP_MM},
        "holes": holes, "notes": notes,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--force", action="store_true", help="replace an existing design.json")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args(argv)
    if args.output.exists() and not args.force:
        print(f"ERROR: {args.output} exists; pass --force to replace it", file=sys.stderr)
        return 2
    try:
        record = solve()
    except (B.ModelError, ValueError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"pipe_len {record['pipe_len_mm']:.2f} mm ({record['model_revision']}, UNCALIBRATED)")
    for h in record["holes"]:
        print(f"  hole {h['index']} {h['note']:3s} z {h['z_mm']:7.2f} mm  pos {h['pos']:.6f}  "
              f"d {h['diameter_mm']:.2f}  angle {h['angle_deg']:6.1f}  chimney {h['chimney_mm']:.3f}")
    for n in record["notes"]:
        print(f"  {n['label']:3s} modeled shift {n['modeled_shift_cents']:+.2f} c; "
              f"estimated deviation {n['error_cents']:+.2f} c")
    args.output.write_text(json.dumps(record, indent=2) + "\n")
    print(f"wrote {os.path.relpath(args.output)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
