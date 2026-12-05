"""Generate the compact A prototype from independent saved D reference snapshots."""
import ast
import json
import math
import os
import struct

import FreeCAD as App
import Mesh
import Part

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = os.getcwd()
PATH = os.path.join(HERE, "Burdon.FCStd")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pitch_namespace(doc, action):
    path = os.path.join(HERE, "..", "burdon_D", "pitch_labels.py")
    with open(path, encoding="utf-8") as handle:
        source = handle.read()
    ns = {"__name__": "pitch_label_loader"}
    exec(compile(source, path, "exec"), ns)
    return ns["load"](doc, action, source)


def namespace(source, name):
    ns = {"__name__": name, "__file__": os.path.join(HERE, name+".py")}
    tree = ast.parse(source)
    if tree.body and isinstance(tree.body[-1], ast.If):
        tree.body.pop()
    exec(compile(tree, name, "exec"), ns)
    return ns


def property_number(value, key):
    units = {"c": "m/s", "E": "Pa", "rho": "kg/m^3", "density": "kg/m^3"}
    if key in units and hasattr(value, "getValueAs"):
        return value.getValueAs(units[key]).Value
    return value.Value if hasattr(value, "Value") else value


def create():
    parent = os.path.join(HERE, "..")
    d = App.openDocument(os.path.join(parent, "burdon_D_876mm", "Burdon.FCStd"))
    try:
        geometry_source = d.GeometryGenerator.Text
        geometry = namespace(geometry_source, "folded_geometry")
        reference = {key: property_number(getattr(d.VarSet, key), key) for key in geometry["P"]}
    finally:
        App.closeDocument(d.Name)
    d = App.openDocument(os.path.join(parent, "burdon_reed_D", "burdon_reed_D.FCStd"))
    try:
        reed_source = d.Generator.Text
        reed = namespace(reed_source, "reed_geometry")
        rp = dict(reed["P"])
        for key in rp:
            if key in d.VarSet.PropertiesList:
                rp[key] = property_number(getattr(d.VarSet, key), key)
        tongue_box = Part.getShape(d.Tongue).optimalBoundingBox()
        ligature_box = Part.getShape(d.Ligature).optimalBoundingBox()
        placements = {name: dict(position=list(d.getObject(name).Placement.Base),
                                 quaternion=list(d.getObject(name).Placement.Rotation.Q))
                      for name in ("Tongue", "Ligature", "Plug")}
        free_length = tongue_box.ZMax-ligature_box.ZMax
        plug_position = Part.getShape(d.Plug).optimalBoundingBox().ZMin-rp["table_end"]
        z0 = rp["shoulder_len"]+(rp["shoulder_od"]-rp["body_od"])/2
        u = (tongue_box.ZMax-rp["lay_start"])/(z0+rp["table_tongue_len"]-rp["lay_start"])
        effective_gap = rp["lay_tip_gap"]*(2*u+u*u)/3
        settings = dict(free_length=free_length, plug_position=plug_position,
                        actual_tip_gap=effective_gap, placements=placements)
    finally:
        App.closeDocument(d.Name)
    doc = App.newDocument("BurdonA")
    doc.Label = "Compact round A drone - pure fifth prototype"
    for name, text in (("GeometryGenerator", geometry_source), ("ReedGeometryGenerator", reed_source),
                       ("Reference", json.dumps(dict(drone=reference, reed=rp, settings=settings), sort_keys=True))):
        obj = doc.addObject("App::TextDocument", name)
        obj.Text = text
    doc.addObject("App::TextDocument", "AcousticGenerator")
    doc.addObject("App::TextDocument", "Generator")
    doc.addObject("App::VarSet", "VarSet")
    doc.addObject("Part::Feature", "Burdon")
    doc.addObject("Part::Feature", "ChannelSpine")
    doc.addObject("Mesh::Feature", "Mesh")
    return doc


def model_for(doc):
    acoustic = namespace(doc.AcousticGenerator.Text, "acoustics")
    reference = json.loads(doc.Reference.Text)
    rp = dict(reference["reed"], free_len_nom=reference["settings"]["free_length"],
              lay_tip_gap=reference["settings"]["actual_tip_gap"])
    model = acoustic["reed_model"](doc.ReedGeometryGenerator.Text, rp)
    # Preserve the actual saved plug position instead of deriving nominal mid-travel.
    original_ranges = model["tuning_ranges"]
    x = reference["settings"]["plug_position"]
    model["tuning_ranges"] = lambda p: ((x, x), original_ranges(p)[1])
    return acoustic, reference, model


def place_label(geometry, lines, info, p):
    cy, radius = p["start_arc_r"], info["Rd"]
    base = geometry["label_cutter"](lines, App.Placement())
    v = App.Vector
    low = info["cutter"].common(Part.makeBox(2*radius+2, 2*radius+2, 4,
                                            v(-radius-1, cy-radius-1, -1)))
    for angle in (90, 0, 180, 270, 45, 135, 225, 315):
        for y in (0, -4, 4, -8, 8):
            for x in (0, -4, 4, -8, 8):
                label = base.copy()
                label.transformShape(App.Placement(v(x, cy+y, 0), App.Rotation(v(0, 0, 1), angle)).toMatrix())
                if any(math.hypot(vertex.X, vertex.Y-cy) > radius-p["bottom_chamfer"]-0.5
                       for vertex in label.Vertexes):
                    continue
                clearance = label.distToShape(low)[0]
                if clearance >= geometry["LABEL_FLOOR"]:
                    return label, clearance, angle, x, y
    raise ValueError("24 pt A label does not fit the compact disc with the required airway clearance.")


def geometry_build(doc, p, action):
    geometry = namespace(doc.GeometryGenerator.Text, "folded_geometry")
    # The shared builder engraves a label; use a small provisional mark, then
    # reconstruct its unengraved outer-minus-airway solid for compact labelling.
    geometry["label_lines"] = lambda *args: ["A"]
    spine, channel, _, info = geometry["build"](p)
    part = info["outer"].cut(info["cutter"]).removeSplitter()
    lines = [f"L: {round(p['channel_len'])}mm", f"d: {p['bore_d']:.2f} ->",
             f"{p['bore_end_d']:.2f} mm"]
    label, clearance, angle, x, y = place_label(geometry, lines, info, p)
    part = part.cut(label).removeSplitter()
    info.update(label=label, label_lines=lines, label_clearance=clearance,
                label_shift=math.hypot(x, y), label_angle=angle)
    geometry["label_lines"] = lambda *args: lines
    geometry["validate"](p, spine, channel, part, info)
    pitch = pitch_namespace(doc, action)
    part = pitch["top_pitch"](part, "A", geometry["label_faces"], info["zT"],
                              (0, p["start_arc_r"]), info["Rd"], info["cutter"])
    return geometry, spine, part, info


def check_saved(doc, p, part, spine, info):
    require(doc.Burdon.Shape.isValid() and len(doc.Burdon.Shape.Solids) == 1, "Invalid saved A body.")
    require(doc.Burdon.Shape.cut(part).Volume+part.cut(doc.Burdon.Shape).Volume < 0.01,
            "Saved A body is stale.")
    require(abs(doc.ChannelSpine.Shape.Length-spine.Length) < 1e-4, "Saved A spine is stale.")
    require(doc.Burdon.IdentificationLabel == " / ".join(info["label_lines"]), "Saved A label is stale.")
    for key, value in p.items():
        require(abs(property_number(getattr(doc.VarSet, key), key)-value) < 1e-8,
                f"Saved A parameter {key} differs from its generated geometry.")
    for name, filename in (("Generator", "burdon_gen.py"), ("AcousticGenerator", "acoustics.py")):
        with open(os.path.join(HERE, filename), encoding="utf-8") as handle:
            require(doc.getObject(name).Text == handle.read(), f"Embedded {name} is stale; run build.")
    path = os.path.join(HERE, "burdon (Meshed).stl")
    with open(path, "rb") as handle:
        handle.seek(80)
        facets = struct.unpack("<I", handle.read(4))[0]
    require(os.path.getsize(path) == 84+50*facets, "A STL is not binary.")
    mesh = Mesh.Mesh(path)
    require(mesh.isSolid() and mesh.CountFacets == facets, "A STL reload is not closed.")
    require(abs(mesh.BoundBox.ZMin) < 1e-5, "A STL is not on the bed.")
    require(abs(mesh.Volume-part.Volume)/part.Volume < 0.001, "A STL volume mismatch.")
    require(doc.Mesh.Mesh.isSolid() and doc.Mesh.Mesh.CountFacets == facets, "Saved A print mesh is stale.")
    print("PASS saved A document, sources, labels and closed binary STL")


def main():
    action = os.environ.get("FOLDED_ACTION", "build")
    require(action in ("build", "check", "export"), "Unknown FOLDED_ACTION.")
    require(action == "build" or os.path.isfile(PATH), "Build A before checking or exporting.")
    doc = App.openDocument(PATH) if os.path.isfile(PATH) else create()
    try:
        if action == "build":
            for name, filename in (("AcousticGenerator", "acoustics.py"), ("Generator", "burdon_gen.py")):
                with open(os.path.join(HERE, filename), encoding="utf-8") as handle:
                    doc.getObject(name).Text = handle.read()
        acoustic, reference, model = model_for(doc)
        if action == "build":
            p, acoustic_info = acoustic["solve"](reference["drone"], model)
            p["turns"] = 2
            App.Console.PrintMessage("Solved A: "+json.dumps(p, sort_keys=True)+"\n")
        else:
            p = json.loads(doc.Burdon.BuildParameters)
            acoustic_info = acoustic["verify"](reference["drone"], p, model)
        geometry, spine, part, info = geometry_build(doc, p, action)
        if action == "build":
            vs = doc.VarSet
            for key, value in p.items():
                if key not in vs.PropertiesList:
                    vs.addProperty("App::Property"+("Integer" if key == "turns" else "Angle" if key.endswith("_deg") else "Length"),
                                   key, "Geometry")
                setattr(vs, key, value)
                vs.setEditorMode(key, 1)
            doc.Burdon.Shape = part
            doc.Burdon.Label = "Round A drone - pure fifth"
            doc.ChannelSpine.Shape = spine
            for name, text in (("BuildParameters", json.dumps(p, sort_keys=True)),
                               ("AcousticChecks", json.dumps(acoustic_info, sort_keys=True)),
                               ("IdentificationLabel", " / ".join(info["label_lines"]))):
                if name not in doc.Burdon.PropertiesList:
                    doc.Burdon.addProperty("App::PropertyString", name, "Generator")
                setattr(doc.Burdon, name, text)
            doc.Burdon.Visibility = True
            doc.ChannelSpine.Visibility = False
            doc.Mesh.Visibility = False
            doc.recompute()
            geometry["export_mesh"](doc)
            doc.saveAs(PATH)
            print("SAVED", PATH)
        else:
            require(doc.Burdon.Shape.cut(part).Volume+part.cut(doc.Burdon.Shape).Volume < 0.01,
                    "Saved A body is stale.")
            require(abs(doc.ChannelSpine.Shape.Length-p["channel_len"]) < 1e-4, "Saved A spine is stale.")
            if action == "export":
                geometry["export_mesh"](doc)
                doc.save()
        check_saved(doc, p, part, spine, info)
        print("A DESIGN", json.dumps(p, sort_keys=True))
        print("A ACOUSTICS", json.dumps(acoustic_info, sort_keys=True))
        print("REFERENCE SETTINGS", json.dumps(reference["settings"], sort_keys=True))
    finally:
        App.closeDocument(doc.Name)


if __name__ == "__main__":
    main()
