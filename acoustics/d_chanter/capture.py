"""Read-only capture of saved CAD; run with normal Python, not in the GUI."""

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DOCUMENTS = {
    "reed": "stroik/stroik.FCStd",
    "round": "chanter-D-medieval/chanter-D-medieval.FCStd",
    "hex": "chanter-D-medieval-hex/chanter-D-medieval-hex.FCStd",
}
CONTEXT = (
    "freecad_automation/generation/config.py",
    "chanter-D-medieval/chanter_build.py",
    "chanter-D-medieval-hex/chanter_hex_build.py",
)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def source_hashes(root=ROOT):
    return {path: sha256(root / path) for path in (*DOCUMENTS.values(), *CONTEXT)}


def xml_capture(path):
    with zipfile.ZipFile(path) as archive:
        document = ET.fromstring(archive.read("Document.xml"))
    types = {o.get("name"): o.get("type") for o in document.find("Objects")}
    parameters, objects = {}, {}
    units = {
        "App::PropertyLength": "mm", "App::PropertyDistance": "mm",
        "App::PropertyAngle": "deg", "App::PropertyFloat": "1",
    }
    for obj in document.find("ObjectData"):
        name = obj.get("name")
        props = obj.find("Properties")
        expressions = {
            e.get("path"): e.get("expression")
            for e in props.findall("Property[@name='ExpressionEngine']/ExpressionEngine/Expression")
        }
        if types[name] == "App::VarSet":
            for prop in props:
                if prop.get("group") is None:
                    continue
                typ = prop.get("type")
                if typ not in units or prop.find("Float") is None:
                    raise ValueError(f"Unsupported VarSet property {name}.{prop.get('name')}: {typ}")
                key = prop.get("name")
                parameters[key] = {
                    "value": float(prop.find("Float").get("value")),
                    "unit": units[typ], "type": typ, "group": prop.get("group"),
                    "description": prop.get("doc", ""),
                    "expression": expressions.get(key),
                }
        if expressions or types[name] == "Sketcher::SketchObject":
            objects[name] = {
                "type": types[name], "expressions": expressions,
                "saved_properties_xml": ET.tostring(props, encoding="unicode"),
            }
    if not parameters:
        raise ValueError(f"No custom VarSet parameters in {path}")
    return {"parameters": parameters, "construction": objects}


def generation_context(root):
    path = root / CONTEXT[0]
    spec = importlib.util.spec_from_file_location("acoustic_generation_config", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    project = Path(module.PROJECT_PATH).resolve()
    if project != (root / DOCUMENTS["reed"]).resolve():
        raise ValueError(f"Generator selects a different reed: {project}")
    return {
        "project_path": DOCUMENTS["reed"],
        "reed_ranges": {k: list(v) for k, v in module.STROIK_RANGES.items()},
        "leaf_ranges": {k: list(v) for k, v in module.LISTEK_RANGES.items()},
        "range_semantics": "start, stop_exclusive, step; candidates are not playing observations",
        "source_text": path.read_text(),
    }


def extract_geometry(root, output):
    import FreeCAD as App
    import Part

    root = Path(root)
    num = lambda q: float(getattr(q, "Value", q))
    vector = lambda v: [v.x / 1000, v.y / 1000, v.z / 1000]

    def solid(obj):
        if obj is None or obj.Shape.isNull() or not obj.Shape.isValid():
            raise ValueError(f"Missing/invalid solid: {obj}")
        if any(s in obj.State for s in ("Invalid", "Error", "Touched")):
            raise ValueError(f"Unrecomputed solid {obj.Name}: {obj.State}")
        return obj.Shape

    def signatures(doc, names):
        result = {}
        for name in names:
            shape = solid(doc.getObject(name))
            box = shape.optimalBoundingBox(False, False)
            result[name] = {
                "volume_mm3": shape.Volume,
                "bounds_mm": [box.XMin, box.YMin, box.ZMin, box.XMax, box.YMax, box.ZMax],
                "solids": len(shape.Solids),
            }
        return result

    def exit_distance(shape, origin, direction):
        if not shape.isInside(origin, 1e-8, True):
            raise ValueError("Chimney ray does not start inside the reference wall")
        lo = 0.0
        for i in range(1, 241):
            hi = i * 0.25
            if not shape.isInside(origin + direction * hi, 1e-8, True):
                for _ in range(32):
                    mid = (lo + hi) / 2
                    if shape.isInside(origin + direction * mid, 1e-8, True):
                        lo = mid
                    else:
                        hi = mid
                return (lo + hi) / 2
            lo = hi
        raise ValueError("Chimney ray has no wall exit within 60 mm")

    geometry = {}
    for key, relative in DOCUMENTS.items():
        doc = App.openDocument(str(root / relative))
        try:
            vs = doc.getObject("VarSet")
            if key == "reed":
                leaf = solid(doc.getObject("Body002"))
                length = num(vs.leaf_len)
                profile = []
                for i in range(57):
                    z = length * i / 56
                    sample = min(length - 0.001, max(0.001, z))
                    wires = leaf.slice(App.Vector(0, 0, 1), sample)
                    if len(wires) != 1 or not wires[0].isClosed():
                        raise ValueError(f"Leaf slice is not a single closed profile at z={sample}")
                    face = Part.Face(wires[0])
                    box = face.BoundBox
                    profile.append({
                        "z_m": z / 1000, "width_m": box.XLength / 1000,
                        "sample_z_m": sample / 1000,
                        "thickness_m": box.YLength / 1000,
                        "area_m2": face.Area / 1e6,
                    })
                airflow_variant = next(
                    (obj for obj in doc.Objects
                     if obj.TypeId == "PartDesign::Body"
                     and obj.Label == "Chanter reed - 30% less airflow"),
                    None,
                )
                reed_solids = ("Body", "Body001", "Body002", "Body003", "Body004")
                air_window = None
                if airflow_variant is not None:
                    solid(airflow_variant)
                    variant_vars = next(
                        obj for obj in airflow_variant.Group if obj.TypeId == "App::VarSet"
                    )
                    variant_sketch = next(
                        obj for obj in airflow_variant.Group
                        if obj.TypeId == "Sketcher::SketchObject"
                        and any("air_window_half_width" in expr
                                for _, expr in obj.ExpressionEngine)
                    )
                    reference_sketch = doc.getObject("Sketch002")
                    variant_wires = variant_sketch.Shape.Wires
                    reference_wires = reference_sketch.Shape.Wires
                    if (len(variant_wires) != 1 or not variant_wires[0].isClosed()
                            or len(reference_wires) != 1 or not reference_wires[0].isClosed()):
                        raise ValueError("Air-window profiles must each be one closed sketch wire")
                    opening_area = Part.Face(variant_wires[0]).Area / 1e6
                    reference_area = Part.Face(reference_wires[0]).Area / 1e6
                    air_window = {
                        "variant_label": airflow_variant.Label,
                        "half_width_m": num(variant_vars.air_window_half_width) / 1000,
                        "opening_area_m2": opening_area,
                        "reference_area_m2": reference_area,
                        "area_ratio": opening_area / reference_area,
                        "method": "Closed sketch profile face area; ratio to original Sketch002.",
                    }
                    reed_solids += (airflow_variant.Name,)
                geometry[key] = {
                    "leaf_profile": profile,
                    "leaf_profile_method": "actual Body002 slices; endpoint samples inset 0.001 mm",
                    "leaf_root_end": "z=leaf_len (thick end); effective clamp extent is unknown",
                    "inner_channel_radius_m": num(vs.d_inner) / 1000,
                    "outer_radius_m": num(vs.d_outer) / 1000,
                    "nominal_tip_gap_m": num(vs.leaf_gap) / 1000,
                    "effective_free_length_m": None, "effective_opening_m": None,
                    "effective_window_width_m": None, "insertion_depth_m": None,
                    "construction_note": (
                        "d_inner/d_outer drive radii. Leaf is displayed at y=-13 mm, not assembled. "
                        "Sketch010 binds root thickness to leaf_start_thickness, tip thickness "
                        "to leaf_end_thickness, and length to leaf_len."
                    ),
                    "solids": signatures(doc, reed_solids),
                }
                if air_window is not None:
                    geometry[key]["air_window"] = air_window
                continue

            wall = solid(doc.getObject("PipeBody" if key == "round" else "HexBody"))
            if key == "hex":
                reliefs = [
                    solid(o) for o in doc.Objects
                    if o.Name.startswith("Relief") and hasattr(o, "Shape")
                ]
                if reliefs:
                    wall = wall.cut(reliefs[0].fuse(reliefs[1:]) if len(reliefs) > 1 else reliefs[0])
            holes = []
            for i in range(9):
                hole = doc.getObject(f"Hole{i}")
                solid(hole)
                origin = hole.Placement.Base
                direction = hole.Placement.Rotation.multVec(App.Vector(0, 0, 1))
                distance = exit_distance(wall, origin, direction)
                bore_radius = num(doc.getObject("Bore").Radius)
                holes.append({
                    "index": i, "z_from_bell_m": origin.z / 1000,
                    "diameter_m": num(hole.Radius) * 2 / 1000,
                    "azimuth_deg": num(getattr(vs, f"hole_{i}_angle")),
                    "axis_to_surface_m": distance / 1000,
                    "chimney_m": (distance - bore_radius) / 1000,
                    "cad_description": vs.getDocumentationOfProperty(f"hole_{i}_pos"),
                })
            sections = []
            distance = 0.0
            previous = None
            for obj in doc.getObject("HornInnerLoft").Sections:
                if obj.Shape.isNull() or not obj.Shape.isValid():
                    raise ValueError(f"Invalid horn section: {obj.Name}")
                face = Part.Face(Part.Wire(obj.Shape.Edges))
                centre = face.CenterOfMass
                if previous is not None:
                    distance += (centre - previous).Length
                sections.append({
                    "s_m": distance / 1000, "centre_m": vector(centre),
                    "area_m2": face.Area / 1e6,
                })
                previous = centre
            bore = doc.getObject("Bore")
            seat = doc.getObject("ReedSeat")
            geometry[key] = {
                "bore": {
                    "diameter_m": num(bore.Radius) * 2 / 1000,
                    "length_m": num(vs.pipe_len) / 1000,
                    "horn_plug_length_m": num(vs.horn_plug_len) / 1000,
                    "reed_seat_diameter_m": num(seat.Radius) * 2 / 1000,
                    "reed_seat_length_m": (num(vs.socket_len) + num(vs.bag_plug_len)) / 1000,
                    "method": "saved Bore/ReedSeat primitives, trimmed by instrument extents",
                },
                "holes": holes, "horn_sections": sections,
                "horn_method": "area-equivalent saved inner loft sections; polyline centreline",
                "assembly": {
                    "horn_overlap_m": None, "residual_reed_seat_length_m": None,
                    "reed_channel_acoustic_length_m": None,
                    "note": "Exploded display placements do not specify physical insertion depths.",
                },
                "solids": signatures(doc, ("Chanter", "Bottom", "Top", "Horn", "Bores")),
            }
        finally:
            App.closeDocument(doc.Name)
    Path(output).write_text(json.dumps(geometry, indent=2, allow_nan=False) + "\n")


def capture(output, configuration_id, root=ROOT):
    if Path(output).exists():
        raise FileExistsError(f"Immutable snapshot already exists: {output}")
    if not configuration_id or not all(c.isalnum() or c in "-_" for c in configuration_id):
        raise ValueError("Configuration ID must contain letters, digits, '-' or '_'")
    before = source_hashes(root)
    components = {
        key: {"id": f"{configuration_id}-{key}", "source": path, **xml_capture(root / path)}
        for key, path in DOCUMENTS.items()
    }
    context = generation_context(root)
    # Flatpak has a private /tmp; use the already accessible workspace.
    with tempfile.TemporaryDirectory(prefix=".capture-", dir=HERE) as tmp:
        geo_file = Path(tmp) / "geometry.json"
        script = str(Path(__file__).resolve())
        code = (
            f"__file__ = {script!r}; "
            "ns = {'__file__': __file__, '__name__': '__capture_geometry__'}; "
            "exec(compile(open(__file__).read(), __file__, 'exec'), ns); "
            f"ns['extract_geometry']({str(root)!r}, {str(geo_file)!r})"
        )
        result = subprocess.run(
            ["flatpak", "run", "--command=freecadcmd", "org.freecad.FreeCAD", "-c", code],
            capture_output=True, text=True, check=False,
        )
        if result.returncode != 0 or not geo_file.exists():
            raise RuntimeError(f"Headless geometry capture failed:\n{result.stderr}\n{result.stdout}")
        geometry = json.loads(geo_file.read_text())
    after = source_hashes(root)
    if before != after:
        raise RuntimeError("Source files changed during capture; no snapshot written")
    for key in components:
        components[key]["geometry"] = geometry[key]
    record = {
        "record_type": "configuration", "schema_version": 1, "id": configuration_id,
        "provenance": {
            "source_sha256": before,
            "authority": "saved workspace files, including local modifications",
            "capture_method": "saved XML plus read-only headless FreeCAD geometry; no recompute or save",
        },
        "components": components, "generation": context,
    }
    with Path(output).open("x") as stream:
        json.dump(record, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(f"Captured {configuration_id} to {output}; all source hashes unchanged")


def compare(reference, root=ROOT):
    snapshot = json.loads(Path(reference).read_text())
    current = source_hashes(root)
    differences = []
    for path, expected in snapshot["provenance"]["source_sha256"].items():
        if current[path] != expected:
            differences.append({"path": path, "reference_sha256": expected, "current_sha256": current[path]})
    for key, path in DOCUMENTS.items():
        old = snapshot["components"][key]["parameters"]
        new = xml_capture(root / path)["parameters"]
        for name in sorted(old.keys() | new.keys()):
            if old.get(name) != new.get(name):
                differences.append({"component": key, "parameter": name, "reference": old.get(name), "current": new.get(name)})
    print(json.dumps({"matches": not differences, "differences": differences}, indent=2))
    return not differences


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    create = sub.add_parser("snapshot")
    create.add_argument("--output", type=Path, required=True)
    create.add_argument("--id", required=True)
    check = sub.add_parser("compare")
    check.add_argument("--reference", type=Path, default=HERE / "reference.json")
    args = parser.parse_args()
    if args.command == "snapshot":
        capture(args.output, args.id)
    elif not compare(args.reference):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
