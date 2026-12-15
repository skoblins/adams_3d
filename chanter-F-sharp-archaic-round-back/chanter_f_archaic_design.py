#!/usr/bin/env python3
"""Acoustic layout of chanter-F-sharp-archaic-round-back, written to design.json.

Differential design with the UNCALIBRATED bore model (acoustics/d_chanter/bore.py, model 002):
the targets are the model's predictions for the played round D-chanter reference, shifted where
the new scale differs. Closed (archaic) fingering: all holes closed plays C, every other note
opens only its own hole.

  note  target
  C D E F G     reference prediction of the same note
  G#            reference A - 100 cents
  A#            reference B/H-between - 50 cents
  C' D'         reference prediction of the same note

The F# back hole of the reference is removed. The bore length and every hole position are
solved; hole diameters keep the reference hole/bore ratios and azimuths. Chimney lengths follow
the solved positions (wall radius of the circular taper minus the bore radius; the back hole's
countersink restores the circular wall), so the solve repeats until the layout is stable.

Usage: python3 chanter_f_archaic_design.py [--force]
"""
import argparse
import copy
import json
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ACOUSTICS = HERE.parent / "acoustics" / "d_chanter"
sys.path.insert(0, str(ACOUSTICS))
import bore as B  # noqa: E402
import solver  # noqa: E402

OUTPUT = HERE / "design.json"
VARIANT = "round"
REMOVED_HOLE = 3                      # F# (back) of the reference
R_BOTTOM_MM, R_TOP_MM = 12.0, 8.0     # circular front radius at z=0 and z=pipe_len (round-back minor)
# (note label, id, reference note id, offset in cents)
SCALE = (
    ("C", "c", "c-first", 0.0),
    ("D", "d", "d-first", 0.0),
    ("E", "e", "e", 0.0),
    ("F", "f", "f", 0.0),
    ("G", "g", "g", 0.0),
    ("G#", "g-sharp", "a", -100.0),
    ("A#", "a-sharp", "b-h-between", -50.0),
    ("C'", "c-second", "c-second", 0.0),
    ("D'", "d-second", "d-second", 0.0),
)
LAYOUT_TOLERANCE_M = 1e-5             # stop when no hole or the bore moves more than this


def update_chimneys(g):
    length = g["bore"]["length_m"]
    for h in g["holes"]:
        wall = (R_BOTTOM_MM + (R_TOP_MM - R_BOTTOM_MM) * h["z_from_bell_m"] / length) / 1e3
        h["chimney_m"] = wall - B.profile_diameter(g["bore"]["profile"], h["z_from_bell_m"]) / 2


def solve():
    reference = solver.load_json(ACOUSTICS / "reference.json")
    g0 = B.geometry_from_reference(reference, VARIANT)
    ref_modes = B.played_modes(B.Bore(g0))
    predicted = {n: m["frequency_hz"] for n, m in ref_modes.items()}
    azimuth = {h["index"]: h["azimuth_deg"] for h in reference["components"][VARIANT]["geometry"]["holes"]}

    g = copy.deepcopy(g0)
    kept = [h for h in g["holes"] if h["index"] != REMOVED_HOLE]
    source_index = [h["index"] for h in kept]
    for i, h in enumerate(kept):
        h["index"] = i
    g["holes"] = kept
    ratios = B.hole_ratios(g)
    ids = [s[1] for s in SCALE]
    fingering = {note: ([i - 1] if i else []) for i, note in enumerate(ids)}
    targets = {note: predicted[ref] * 2 ** (offset / 1200) for _l, note, ref, offset in SCALE}

    for _ in range(20):
        update_chimneys(g)
        before = [g["bore"]["length_m"]] + [h["z_from_bell_m"] for h in g["holes"]]
        g, report = B.design(g, None, targets, ratios, fingering=fingering)
        after = [g["bore"]["length_m"]] + [h["z_from_bell_m"] for h in g["holes"]]
        if max(abs(a - b) for a, b in zip(before, after)) < LAYOUT_TOLERANCE_M:
            break
    else:
        raise B.ModelError("layout and chimneys did not converge")
    update_chimneys(g)

    # round to printable precision and report the model at the rounded layout
    length_mm = round(g["bore"]["length_m"] * 1e3, 2)
    B.scale_length(g, length_mm / 1e3)
    for h in g["holes"]:
        h["z_from_bell_m"] = round(h["z_from_bell_m"] * 1e3, 2) / 1e3
    update_chimneys(g)
    modes = B.played_modes(B.Bore(g), fingering, targets)
    zs = sorted(h["z_from_bell_m"] for h in g["holes"])
    if min(b - a for a, b in zip(zs, zs[1:])) < 0.008:
        raise B.ModelError("holes closer than 8 mm")

    holes = []
    for h, (label, note, _ref, _off), src in zip(g["holes"], SCALE[1:], source_index):
        z_mm = h["z_from_bell_m"] * 1e3
        holes.append({
            "index": h["index"], "note": label, "note_id": note, "reference_hole_index": src,
            "z_mm": round(z_mm, 2), "pos": round(z_mm / length_mm, 6),
            "diameter_mm": round(h["diameter_m"] * 1e3, 3), "angle_deg": azimuth[src],
            "chimney_mm": round(h["chimney_m"] * 1e3, 3),
        })
    notes = []
    for label, note, ref, offset in SCALE:
        f = modes[note]["frequency_hz"]
        notes.append({
            "label": label, "id": note, "open_holes": fingering[note],
            "reference_note_id": ref, "offset_cents": offset,
            "target_hz": round(targets[note], 3), "model_hz": round(f, 3),
            "error_cents": round(B.cents(f, targets[note]), 3),
        })
    return {
        "record_type": "chanter_design", "status": "uncalibrated", "model_revision": B.REVISION,
        "reference_configuration_id": reference["id"], "reference_variant": VARIANT,
        "fingering": "closed (archaic): all holes closed plays C; each other note opens only its own hole",
        "tonic": "F",
        "removed_reference_holes": [REMOVED_HOLE],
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
    except B.ModelError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"pipe_len {record['pipe_len_mm']:.2f} mm ({record['model_revision']}, UNCALIBRATED)")
    for h in record["holes"]:
        print(f"  hole {h['index']} {h['note']:3s} z {h['z_mm']:7.2f} mm  pos {h['pos']:.6f}  "
              f"d {h['diameter_mm']:.2f}  angle {h['angle_deg']:6.1f}  chimney {h['chimney_mm']:.3f}")
    for n in record["notes"]:
        print(f"  {n['label']:3s} target {n['target_hz']:8.2f} Hz  model {n['model_hz']:8.2f} Hz  "
              f"{n['error_cents']:+.3f} c")
    args.output.write_text(json.dumps(record, indent=2) + "\n")
    print(f"wrote {os.path.relpath(args.output)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
