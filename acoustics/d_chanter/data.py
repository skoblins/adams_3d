"""Validate acoustic records or append a configuration-linked playing report."""

import argparse
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
SCHEMA = json.loads((HERE / "schema.json").read_text())


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def loads(text):
    def invalid_constant(value):
        raise ValueError(f"Non-finite JSON number: {value}")
    return json.loads(text, object_pairs_hook=_unique_pairs, parse_constant=invalid_constant)


def _equal(a, b):
    if isinstance(a, bool) != isinstance(b, bool):
        return False
    return a == b


def _is_type(value, name):
    return {
        "null": value is None,
        "object": isinstance(value, dict),
        "array": isinstance(value, list),
        "string": isinstance(value, str),
        "boolean": isinstance(value, bool),
        "number": type(value) in (int, float) and math.isfinite(value),
        "integer": type(value) is int,
    }[name]


def validate_schema(value, schema, path="$"):
    """Check the local schema's small, dependency-free JSON Schema subset."""
    allowed = {
        "$schema", "$defs", "title", "description", "$ref", "anyOf", "type", "const",
        "enum", "pattern", "minimum", "maximum", "minItems", "maxItems",
        "required", "properties", "additionalProperties", "items",
    }
    unsupported = schema.keys() - allowed
    if unsupported:
        raise ValueError(f"Unsupported schema keywords: {sorted(unsupported)}")
    if "$ref" in schema:
        prefix = "#/$defs/"
        if not schema["$ref"].startswith(prefix):
            raise ValueError("Only local definition references are supported")
        validate_schema(value, SCHEMA["$defs"][schema["$ref"][len(prefix):]], path)
    if "anyOf" in schema:
        errors = []
        for option in schema["anyOf"]:
            try:
                validate_schema(value, option, path)
            except ValueError as exc:
                errors.append(str(exc))
            else:
                break
        else:
            raise ValueError(f"{path}: no schema alternative matches: {'; '.join(errors)}")
    if "type" in schema:
        types = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_is_type(value, typ) for typ in types):
            raise ValueError(f"{path}: expected {types}")
    if "const" in schema and not _equal(value, schema["const"]):
        raise ValueError(f"{path}: expected constant {schema['const']!r}")
    if "enum" in schema and not any(_equal(value, item) for item in schema["enum"]):
        raise ValueError(f"{path}: invalid category {value!r}")
    if isinstance(value, str) and "pattern" in schema and not re.search(schema["pattern"], value):
        raise ValueError(f"{path}: does not match {schema['pattern']}")
    if type(value) in (int, float):
        if not math.isfinite(value):
            raise ValueError(f"{path}: non-finite number")
        for name, passes in (("minimum", lambda n: value >= n), ("maximum", lambda n: value <= n)):
            if name in schema and not passes(schema[name]):
                raise ValueError(f"{path}: violates {name}={schema[name]}")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0) or len(value) > schema.get("maxItems", math.inf):
            raise ValueError(f"{path}: invalid array length {len(value)}")
        if "items" in schema:
            for i, item in enumerate(value):
                validate_schema(item, schema["items"], f"{path}[{i}]")
    if isinstance(value, dict):
        missing = set(schema.get("required", [])) - value.keys()
        if missing:
            raise ValueError(f"{path}: missing keys {sorted(missing)}")
        props = schema.get("properties", {})
        extra = schema.get("additionalProperties", True)
        for key, item in value.items():
            if key in props:
                validate_schema(item, props[key], f"{path}.{key}")
            elif extra is False:
                raise ValueError(f"{path}: unexpected key {key}")
            elif isinstance(extra, dict):
                validate_schema(item, extra, f"{path}.{key}")


def validate_record(record):
    if not isinstance(record, dict):
        raise ValueError("Acoustic record must be a JSON object")
    kind = record.get("record_type")
    if kind not in ("configuration", "observation", "model", "solver_input", "solver_result"):
        raise ValueError(f"Unknown record type: {kind}")
    validate_schema(record, SCHEMA["$defs"][kind])

    def finite_and_no_temperature(value):
        if type(value) in (int, float) and not math.isfinite(value):
            raise ValueError("Non-finite value in acoustic record")
        if isinstance(value, dict):
            for key, child in value.items():
                if key == "temperature" or key.startswith("temperature_"):
                    raise ValueError("Temperature is excluded from this model")
                finite_and_no_temperature(child)
        elif isinstance(value, list):
            for child in value:
                finite_and_no_temperature(child)
    finite_and_no_temperature(record)
    if kind == "observation":
        _validate_observation(record)
    elif kind == "configuration":
        _validate_geometry(record)
    elif kind == "solver_input":
        from solver import validate_inputs
        validate_inputs(record)
    elif kind == "solver_result":
        from solver import validate_inputs
        validate_inputs(record["inputs"])
        _validate_result(record)


def _reading(reading, unit, positive=False, nonnegative=False):
    if reading["unit"] != unit:
        raise ValueError(f"Expected {unit}, got {reading['unit']}")
    value = reading["value"]
    if (value is None) != (reading["evidence"] == "unknown"):
        raise ValueError("Unknown readings must have null values, and numeric readings need evidence")
    if reading["evidence"] == "assumed":
        raise ValueError("Playing observations cannot contain assumed numeric measurements")
    if value is None and reading["uncertainty"] is not None:
        raise ValueError("An unknown value cannot have numeric uncertainty")
    if value is not None and (positive and value <= 0 or nonnegative and value < 0):
        raise ValueError(f"Invalid physical reading {value} {unit}")


def _pitch_reading(item):
    _reading(item["pressure"], "Pa", nonnegative=True)
    _reading(item["frequency"], "Hz", positive=True)
    if item["pressure_category"] is None and item["pressure"]["value"] is None:
        raise ValueError("A pitch reading needs a pressure category or a pressure value")


def _validate_observation(record):
    _reading(record["pressure"], "Pa", nonnegative=True)
    _reading(record["airflow"], "L/min", nonnegative=True)
    _reading(record["loudness"], "dB")
    if len(set(record["variants"])) != len(record["variants"]):
        raise ValueError("Duplicate variant in observation")
    ids = [note["id"] for note in record["notes"]]
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate note ID in observation")
    for note in record["notes"]:
        _reading(note["frequency"], "Hz", positive=True)
        for item in note.get("readings", []):
            _pitch_reading(item)
    if record.get("fingering_system") == "closed":
        for note in record["notes"]:
            if note["hole_open"] is not None and sum(note["hole_open"]) > 1:
                raise ValueError(f"Closed fingering opens at most one hole: {note['id']}")
    drone_ids = [drone["id"] for drone in record.get("drones", [])]
    if len(set(drone_ids)) != len(drone_ids) or set(drone_ids) & set(ids):
        raise ValueError("Drone IDs must be unique and distinct from note IDs")
    for drone in record.get("drones", []):
        for item in drone["readings"]:
            _pitch_reading(item)
    relative = record.get("relative_to")
    if relative is not None:
        _reading(relative["airflow_ratio"], "ratio", nonnegative=True)
        _reading(relative["loudness_delta"], "dB")
        for reading in relative["note_cents"].values():
            _reading(reading, "cents")
        if not relative["matched_conditions"].strip():
            raise ValueError("Relative measurements need a description of matched conditions")


def _validate_geometry(record):
    for variant in ("round", "hex"):
        g = record["components"][variant]["geometry"]
        bore = g["bore"]
        for key in ("diameter_m", "length_m", "horn_plug_length_m", "reed_seat_diameter_m", "reed_seat_length_m"):
            if type(bore[key]) not in (float, int) or bore[key] <= 0:
                raise ValueError(f"{variant}: invalid bore dimension {key}")
        holes = g["holes"]
        if [h["index"] for h in holes] != list(range(9)):
            raise ValueError("Holes must be indexed 0..8 from the bell")
        previous = -math.inf
        for hole in holes:
            if not previous < hole["z_from_bell_m"] < bore["length_m"]:
                raise ValueError("Hole positions must increase within the fingered bore")
            if hole["diameter_m"] <= 0 or hole["chimney_m"] <= 0:
                raise ValueError("Hole diameter and wall chimney length must be positive")
            if abs(hole["axis_to_surface_m"] - hole["chimney_m"] - bore["diameter_m"] / 2) > 1e-8:
                raise ValueError("Chimney length must exclude the bore radius")
            previous = hole["z_from_bell_m"]
        sections = g["horn_sections"]
        if len(sections) < 2 or sections[0]["s_m"] != 0:
            raise ValueError("Horn needs at least two sections starting at s=0")
        for a, b in zip(sections, sections[1:]):
            if b["s_m"] <= a["s_m"] or a["area_m2"] <= 0 or b["area_m2"] <= 0:
                raise ValueError("Horn sections must have increasing length and positive area")
    profile = record["components"]["reed"]["geometry"]["leaf_profile"]
    if len(profile) < 2 or profile[0]["z_m"] != 0:
        raise ValueError("Leaf profile must start at thick root z=0")
    previous = -math.inf
    for point in profile:
        if point["z_m"] <= previous or min(point[k] for k in ("width_m", "thickness_m", "area_m2")) <= 0:
            raise ValueError("Leaf profile must increase in z with positive section dimensions")
        previous = point["z_m"]
    air_window = record["components"]["reed"]["geometry"].get("air_window")
    if air_window is not None:
        ratio = air_window["opening_area_m2"] / air_window["reference_area_m2"]
        if ratio >= 1 or not math.isclose(ratio, air_window["area_ratio"], rel_tol=1e-9):
            raise ValueError("Reduced-flow reed aperture ratio must match its captured areas and be below 1")


def _validate_result(record):
    inputs = record["inputs"]
    if record["input_id"] != inputs["id"] or record["variant"] != inputs["variant"]:
        raise ValueError("Solver result metadata differs from embedded inputs")
    results = record["results"]
    modes = results["coupled_linearized_modes"]
    if bool(modes) != (results["numerical_status"] == "converged_modes_found"):
        raise ValueError("Numerical status disagrees with converged mode list")
    for mode in modes:
        if mode["normalized_residual"] > inputs["root_tolerance_dimensionless"]:
            raise ValueError("Accepted mode exceeds root residual tolerance")
        if mode["maximum_outlet_complex_ka"] > inputs["maximum_radiation_ka"]:
            raise ValueError("Accepted mode exceeds radiation validity limit")
        if not inputs["frequency_min_hz"] <= mode["frequency_hz"] <= inputs["frequency_max_hz"]:
            raise ValueError("Accepted mode is outside the requested frequency band")
        s = mode["complex_frequency_s_per_s"]
        if not math.isclose(s["imag"], 2 * math.pi * mode["frequency_hz"], rel_tol=1e-10):
            raise ValueError("Complex root does not match reported mode frequency")
        if not math.isclose(s["real"], mode["growth_rate_per_s"], rel_tol=1e-10, abs_tol=1e-12):
            raise ValueError("Complex root does not match reported growth rate")
    search = results["root_search"]
    if search["attempt_count"] != len(search["attempts"]):
        raise ValueError("Root search attempt count mismatch")
    if search["converged_attempt_count"] != sum(a["converged"] for a in search["attempts"]):
        raise ValueError("Root search convergence count mismatch")
    if any(not a["converged"] and not a.get("reason") for a in search["attempts"]):
        raise ValueError("Failed root attempt has no reason")


def load_dataset(model_path=HERE / "model.json"):
    model_path = Path(model_path)
    model = loads(model_path.read_text())
    validate_record(model)
    configurations = {}
    for entry in model["configurations"]:
        path = model_path.parent / entry["file"]
        content = path.read_bytes()
        if hashlib.sha256(content).hexdigest() != entry["sha256"]:
            raise ValueError(f"Immutable configuration hash mismatch: {path}")
        record = loads(content.decode())
        if record.get("record_type") != "configuration":
            raise ValueError("Configuration manifest must reference a configuration")
        validate_record(record)
        if entry["id"] != record["id"] or entry["id"] in configurations:
            raise ValueError("Mismatched/duplicate configuration ID")
        configurations[entry["id"]] = record
    path = model_path.parent / model["observation_file"]
    observations = [loads(line) for line in path.read_text().splitlines() if line.strip()]
    validate_observations(observations, configurations)
    if model["baseline_observation_id"] not in {r["id"] for r in observations}:
        raise ValueError("Baseline observation not found")
    observation_ids = {r["id"] for r in observations}
    if set(model["calibration"]["data_observation_ids"]) - observation_ids:
        raise ValueError("Calibration references unknown observations")
    return model, configurations, observations


def validate_observations(observations, configurations):
    seen = {}
    for record in observations:
        if not isinstance(record, dict) or record.get("record_type") != "observation":
            raise ValueError("Observation file contains a non-observation record")
        validate_record(record)
        if record["id"] in seen:
            raise ValueError(f"Duplicate observation ID: {record['id']}")
        if record["configuration_id"] not in configurations:
            raise ValueError(f"Unknown configuration ID: {record['configuration_id']}")
        components = configurations[record["configuration_id"]]["components"]
        if any(v == "reed" or v not in components for v in record["variants"]):
            raise ValueError(f"Observation variants not chanters of its configuration: {record['variants']}")
        parent = record["parent_observation_id"]
        if parent is not None and parent not in seen:
            raise ValueError("Parent observation must already exist")
        relative = record.get("relative_to")
        if relative is not None:
            if relative["observation_id"] not in seen:
                raise ValueError("Comparative reference observation must already exist")
            targets = {n["id"] for n in seen[relative["observation_id"]]["notes"]}
            if relative["note_cents"].keys() - targets:
                raise ValueError("Comparative cents reference an unknown baseline note")
        seen[record["id"]] = record


def append_observation(report, model_path=HERE / "model.json"):
    model_path = Path(model_path)
    model, configurations, _ = load_dataset(model_path)
    path = model_path.parent / model["observation_file"]
    with path.open("a+") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        stream.seek(0)
        text = stream.read()
        records = [loads(line) for line in text.splitlines() if line.strip()]
        validate_observations([*records, report], configurations)
        stream.seek(0, os.SEEK_END)
        if text and not text.endswith("\n"):
            stream.write("\n")
        stream.write(json.dumps(report, separators=(",", ":"), allow_nan=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    print(f"Appended {report['id']} to {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("validate")
    check.add_argument("--model", type=Path, default=HERE / "model.json")
    check.add_argument("--record", type=Path)
    append = sub.add_parser("append")
    append.add_argument("report", type=Path)
    append.add_argument("--model", type=Path, default=HERE / "model.json")
    args = parser.parse_args()
    if args.command == "append":
        append_observation(loads(args.report.read_text()), args.model)
    elif args.record:
        records = loads(args.record.read_text())
        records = records if isinstance(records, list) else [records]
        model, configurations, _ = load_dataset(args.model)
        for record in records:
            validate_record(record)
            if record["record_type"] == "solver_result":
                if record["model_revision"] != model["id"] or record["configuration_id"] not in configurations:
                    raise ValueError("Solver result references an unregistered model/configuration")
        print(f"Valid record: {args.record}")
    else:
        model, configurations, observations = load_dataset(args.model)
        print(f"Valid {model['id']}: {len(configurations)} configurations, {len(observations)} observations")


if __name__ == "__main__":
    main()
