#!/usr/bin/env python3
"""Compare the F v0.0.2 playing report with an unchanged F-sharp CAD snapshot."""

import copy
import hashlib
import json
import math
from pathlib import Path

import bore
import data

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FEEDBACK = HERE / "archaic-f-002-feedback.json"
NOTES = {4: ("G#", 667.624), 5: ("A#", 839.196)}


def load_feedback(path=FEEDBACK):
    record = data.loads(Path(path).read_text())
    if record.get("record_type") != "archaic_qualitative_feedback":
        raise ValueError("Expected archaic qualitative feedback")
    top = record["holes_from_top"]
    if len(top) != 2 or len(set(top)) != 2 or any(type(i) is not int or not 0 <= i < 8 for i in top):
        raise ValueError("Expected two distinct top-indexed holes in 0..7")
    shift = record["proposed_shift_mm"]
    if type(shift) not in (int, float) or not math.isfinite(shift) or shift <= 0:
        raise ValueError("Proposed shift must be positive and finite")
    return record


def verify_cad(record, root=ROOT):
    for snapshot in record["configurations"].values():
        path = (root / snapshot["cad_file"]).resolve()
        if not path.is_relative_to(root.resolve()) or not path.is_file():
            raise ValueError(f"Missing CAD snapshot: {snapshot['cad_file']}")
        if hashlib.sha256(path.read_bytes()).hexdigest() != snapshot["cad_sha256"]:
            raise ValueError(f"CAD snapshot changed: {snapshot['cad_file']}")


def load_reference(record, path=HERE / "reference.json"):
    content = Path(path).read_bytes()
    if hashlib.sha256(content).hexdigest() != record["acoustic_reference_sha256"]:
        raise ValueError("Acoustic reference snapshot changed")
    return data.loads(content.decode())


def geometry(reference, snapshot):
    g = bore.geometry_from_reference(reference, "round")
    length = snapshot["pipe_len_mm"]
    positions, diameters = snapshot["positions"], snapshot["diameters_mm"]
    if len(positions) != 8 or len(diameters) != 8:
        raise ValueError("An archaic chanter must have eight playing holes")
    bore.scale_length(g, length / 1000)
    if any(abs(d - snapshot["bore_d_mm"] / 1000) > 1e-12 for _, d in g["bore"]["profile"]):
        raise ValueError("Saved bore diameter differs from the acoustic reference")

    def chimney(z):
        return (snapshot["r_bottom_mm"] + (snapshot["r_top_mm"] - snapshot["r_bottom_mm"])
                * z / length - snapshot["bore_d_mm"] / 2) / 1000

    g["holes"] = [
        {"index": i, "z_from_bell_m": pos * length / 1000, "diameter_m": diameter / 1000,
         "chimney_m": chimney(pos * length)}
        for i, (pos, diameter) in enumerate(zip(positions, diameters))
    ]
    vent = snapshot["tuning_vent"]
    opened = []
    if vent is not None:
        if vent["state"] != "open":
            raise ValueError("Only an explicitly open tuning vent is supported")
        g["holes"].append({"index": 8, "z_from_bell_m": vent["z_mm"] / 1000,
                           "diameter_m": vent["diameter_mm"] / 1000,
                           "chimney_m": chimney(vent["z_mm"])})
        opened.append(8)
    bore.validate_geometry(g)
    return g, opened


def compare(record, reference):
    indices = [7 - top for top in record["holes_from_top"]]
    if set(indices) != set(NOTES):
        raise ValueError("This analysis expects the reported holes 2 and 3 from the top")
    output = {}
    for key, snapshot in record["configurations"].items():
        baseline, vent = geometry(reference, snapshot)
        candidate = copy.deepcopy(baseline)
        for i in indices:
            hole = candidate["holes"][i]
            hole["z_from_bell_m"] += record["proposed_shift_mm"] / 1000
            z_mm = hole["z_from_bell_m"] * 1000
            hole["chimney_m"] = (snapshot["r_bottom_mm"] + (snapshot["r_top_mm"] - snapshot["r_bottom_mm"])
                                 * z_mm / snapshot["pipe_len_mm"] - snapshot["bore_d_mm"] / 2) / 1000
        bore.validate_geometry(candidate)
        result = {}
        for i in indices:
            label, target = NOTES[i]
            fingering = {label: [i] + vent}
            before = bore.played_modes(bore.Bore(baseline), fingering, {label: target})[label]["frequency_hz"]
            after = bore.played_modes(bore.Bore(candidate), fingering, {label: before})[label]["frequency_hz"]
            result[i] = {
                "label": label,
                "z_mm": baseline["holes"][i]["z_from_bell_m"] * 1000,
                "distance_from_reed_mm": snapshot["pipe_len_mm"] - baseline["holes"][i]["z_from_bell_m"] * 1000,
                "modeled_baseline_hz": before,
                "modeled_shift_cents": bore.cents(after, before),
            }
        output[key] = result
    return output


def main():
    record = load_feedback()
    verify_cad(record)
    reference = load_reference(record)
    print("Historical uncalibrated bore estimates, not current recommendations.")
    print("The proposed shift of top hole 3 was subsequently corrected: see archaic-f-020-feedback.json.")
    comparison = compare(record, reference)
    for configuration, results in comparison.items():
        print(configuration)
        for i, result in results.items():
            print(f"  top {7-i}, CAD {i} ({result['label']}): z={result['z_mm']:.3f} mm, "
                  f"reed distance={result['distance_from_reed_mm']:.3f} mm, "
                  f"2 mm toward reed -> {result['modeled_shift_cents']:+.1f} modeled cents")
    print("F-sharp vs played F baseline:")
    for i in [7 - top for top in record["holes_from_top"]]:
        f, sharp = comparison["f_v0_0_2"][i], comparison["f_sharp_v0_1_0"][i]
        difference = bore.cents(sharp["modeled_baseline_hz"], f["modeled_baseline_hz"])
        print(f"  top {7-i} ({f['label']}): {difference:+.1f} modeled cents; "
              f"F-sharp is {f['distance_from_reed_mm'] - sharp['distance_from_reed_mm']:.3f} mm "
              "closer to the reed")
    print("F-sharp vent remains open; no F-sharp playing result is inferred.")


if __name__ == "__main__":
    main()
