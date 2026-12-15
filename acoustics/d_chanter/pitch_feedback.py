"""Fit note-wise pitch deviations against reported reference and variant instruments."""
import hashlib
import math
from pathlib import Path
import statistics

from data import loads

ROOT = Path(__file__).resolve().parents[2]


def _snapshot(root, file_name, expected_hash):
    if not isinstance(file_name, str) or not isinstance(expected_hash, str):
        raise ValueError("Variant snapshots need a path and SHA-256")
    root = Path(root).resolve()
    path = (root / file_name).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError(f"Variant snapshot is missing or outside the repository: {file_name}")
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != expected_hash:
        raise ValueError(f"Variant snapshot hash mismatch: {file_name}")
    return content


def _shifts(configuration, note_ids, design_sha256, root):
    if not isinstance(configuration, dict):
        raise ValueError("Playing report needs a configuration")
    kind = configuration.get("type")
    if kind == "reference":
        return {note: 0.0 for note in note_ids}
    if kind != "derived":
        raise ValueError("Configuration type must be reference or derived")
    design = loads(_snapshot(root, configuration.get("design_file"),
                             configuration.get("design_sha256")).decode())
    _snapshot(root, configuration.get("tested_cad_file"), configuration.get("tested_cad_sha256"))
    if design.get("baseline_design_sha256") != design_sha256:
        raise ValueError("Variant design is not based on the tested reference")
    notes = design.get("notes")
    if (not isinstance(notes, list) or not all(isinstance(n, dict) for n in notes)
            or [n.get("id") for n in notes] != note_ids):
        raise ValueError("Variant note IDs do not match the reference")
    shifts = {}
    for note in notes:
        before, after = note.get("baseline_model_hz"), note.get("model_hz")
        if any(type(f) not in (int, float) or not math.isfinite(f) or f <= 0 for f in (before, after)):
            raise ValueError(f"{note['id']}: invalid modeled frequency")
        shifts[note["id"]] = 1200 * math.log2(after / before)
    return shifts


def fit(feedback, note_ids, design_sha256, cad_sha256, root=ROOT):
    """Fit per-note intercept and, with distinct geometries, response to modeled shifts."""
    if not isinstance(feedback, dict) or feedback.get("record_type") != "archaic_pitch_feedback" or feedback.get("schema_version") != 1:
        raise ValueError("Unsupported pitch feedback format")
    if feedback.get("reference_design_sha256") != design_sha256:
        raise ValueError("Pitch feedback does not match the reference design")
    if feedback.get("tested_cad_sha256") != cad_sha256:
        raise ValueError("Pitch feedback does not match the tested CAD document")
    if not note_ids or len(set(note_ids)) != len(note_ids):
        raise ValueError("Reference note IDs must be nonempty and unique")
    observations = feedback.get("observations")
    if not isinstance(observations, list) or not observations:
        raise ValueError("At least one playing report is required")
    samples = {note: [] for note in note_ids}
    seen = set()
    for observation in observations:
        if not isinstance(observation, dict):
            raise ValueError("Playing report must be an object")
        report_id = observation.get("id")
        if not isinstance(report_id, str) or not report_id.strip() or report_id in seen:
            raise ValueError("Playing report IDs must be unique nonempty strings")
        seen.add(report_id)
        if not isinstance(observation.get("source"), str) or not observation["source"].strip():
            raise ValueError(f"{report_id}: missing report source")
        conditions = observation.get("reed_horn_and_playing_conditions")
        if not isinstance(conditions, str) or not conditions.strip():
            raise ValueError(f"{report_id}: report the playing conditions or explicitly mark them unknown")
        shifts = _shifts(observation.get("configuration"), note_ids, design_sha256, root)
        deviations = observation.get("note_deviation_cents")
        if not isinstance(deviations, dict) or not deviations:
            raise ValueError(f"{report_id}: missing note deviations")
        if "all" in deviations and len(deviations) != 1:
            raise ValueError(f"{report_id}: 'all' cannot be combined with individual notes")
        if set(deviations) - set(note_ids) - {"all"}:
            raise ValueError(f"{report_id}: unknown note ID")
        for value in deviations.values():
            if type(value) not in (int, float) or not math.isfinite(value):
                raise ValueError(f"{report_id}: deviation must be finite cents")
        if "uncertainty_cents" not in observation:
            raise ValueError(f"{report_id}: specify uncertainty or null if unknown")
        uncertainty = observation["uncertainty_cents"]
        if uncertainty is not None and (type(uncertainty) not in (int, float)
                                        or not math.isfinite(uncertainty) or uncertainty < 0):
            raise ValueError(f"{report_id}: invalid uncertainty")
        for note in note_ids:
            if "all" in deviations:
                samples[note].append((shifts[note], deviations["all"]))
            elif note in deviations:
                samples[note].append((shifts[note], deviations[note]))
    missing = [note for note, values in samples.items() if not values]
    if missing:
        raise ValueError(f"No playing feedback for notes: {', '.join(missing)}")
    intercepts, slopes, methods = {}, {}, {}
    for note, values in samples.items():
        mean_x = statistics.mean(x for x, _ in values)
        mean_y = statistics.mean(y for _, y in values)
        variance = sum((x - mean_x) ** 2 for x, _ in values)
        fitted = max(x for x, _ in values) - min(x for x, _ in values) >= 1.0
        slope = sum((x - mean_x) * (y - mean_y) for x, y in values) / variance if fitted else 1.0
        slopes[note] = slope
        intercepts[note] = mean_y - slope * mean_x
        methods[note] = "fitted" if fitted else "physics-prior"
    return {
        "deviation_cents": intercepts,
        "response_per_modeled_cent": slopes,
        "response_method": methods,
        "reports_per_note": {note: len(values) for note, values in samples.items()},
        "observation_ids": [observation["id"] for observation in observations],
    }
