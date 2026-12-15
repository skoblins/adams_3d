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
TIP_GAP = 0.8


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


def compact_reed(reference):
    rp, settings = reference["reed"], reference["settings"]
    settings = dict(settings)
    # Original snapshots recorded the D plug position as the shared setting.
    settings.setdefault("d_plug_position", settings["plug_position"])
    scale = settings["tongue_scale"]
    a = dict(rp, shoulder_od=14.4, body_od=13.0, chamber_d=8.6, table_d=5.85,
             table_end=33.5, thread_d=12.0, thread_pitch=1.25, thread_len=12.0,
             plug_od=14.4, plug_shank=10.5, plug_head=3.0, lig_od=16.2)
    # Keep the D clip's nominal opening/body ratio and the 0.2 mm fit allowance.
    a["lig_gap"] = (rp["lig_gap"]+0.2)*a["body_od"]/rp["body_od"]-0.2
    root = a["shoulder_len"]+(a["shoulder_od"]-a["body_od"])/2
    d_root = settings["d_placements"]["Tongue"]["position"][2]
    for key in ("tongue_len", "tongue_w", "tongue_t", "window_w",
                "table_tongue_len", "table_overrun"):
        a[key] = rp[key]*scale
    # The scaled lay keeps D's quadratic profile, opened to TIP_GAP at the tongue tip.
    a["lay_tip_gap"] = rp["lay_tip_gap"]*TIP_GAP/settings["d_actual_tip_gap"]
    settings["actual_tip_gap"] = TIP_GAP
    for key in ("lay_start", "window_z0", "window_z1"):
        a[key] = root+(rp[key]-d_root)*scale
    a["free_len_min"] = root+a["tongue_len"]-a["lay_start"]
    a["free_len_max"] = a["tongue_len"]-a["lig_h"]
    a["free_len_nom"] = settings["free_length"]
    a["tongue_variants"] = [a["tongue_t"]]

    # The captured reed CAD has a 1.5 mm collar allowance and two lead-in chamfers.
    ztop = a["table_end"]+1.5+a["thread_len"]
    first = ztop-a["plug_shank"]-a["table_end"]+0.2
    last = ztop-2.0-3*a["thread_pitch"]-a["table_end"]
    x = (first+last)/2
    groove_start = a["table_end"]+2.5
    angle = 360*(a["table_end"]+x-groove_start)/a["thread_pitch"]
    placements = json.loads(json.dumps(settings["d_placements"]))
    placements["Tongue"]["position"] = [a["table_d"], 0, root]
    placements["Ligature"]["position"][2] = root+settings["root_to_ligature_far"]-a["lig_h"]
    placements["Plug"] = dict(position=[0, 0, a["table_end"]+x],
                             quaternion=list(App.Rotation(App.Vector(0, 0, 1), angle).Q))
    settings.update(placements=placements, plug_position=x, plug_travel=[first, last])
    return dict(reference, a_reed=a, settings=settings)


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
        placements = {name: dict(position=list(d.getObject(name).Placement.Base),
                                 quaternion=list(d.getObject(name).Placement.Rotation.Q))
                      for name in ("Tongue", "Ligature", "Plug")}
        root_z = tongue_box.ZMin
        ligature_far_z = placements["Ligature"]["position"][2]+rp["lig_h"]
        free_length = tongue_box.ZMax-ligature_far_z
        root_to_ligature_far = ligature_far_z-root_z
        plug_position = Part.getShape(d.Plug).optimalBoundingBox().ZMin-rp["table_end"]
        z0 = rp["shoulder_len"]+(rp["shoulder_od"]-rp["body_od"])/2
        u = (tongue_box.ZMax-rp["lay_start"])/(z0+rp["table_tongue_len"]-rp["lay_start"])
        effective_gap = rp["lay_tip_gap"]*(2*u+u*u)/3
        scale = 2/3
        settings = dict(
            free_length=free_length*scale, plug_position=plug_position,
            actual_tip_gap=effective_gap*scale,
            d_free_length=free_length, d_actual_tip_gap=effective_gap,
            d_root_to_ligature_far=root_to_ligature_far,
            root_to_ligature_far=root_to_ligature_far*scale,
            d_placements=placements, tongue_scale=scale)
    finally:
        App.closeDocument(d.Name)
    doc = App.newDocument("BurdonA")
    doc.Label = "Compact round D - perfect fourth above A"
    for name, text in (("GeometryGenerator", geometry_source), ("ReedGeometryGenerator", reed_source),
                       ("Reference", json.dumps(dict(drone=reference, reed=rp, settings=settings),
                                                sort_keys=True))):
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
    model, reference_model = acoustic["paired_models"](doc.ReedGeometryGenerator.Text, reference)
    return acoustic, reference, model, reference_model


def label_lines(p):
    if abs(p["bore_end_d"]-p["bore_d"]) < 1e-6:
        return [f"L: {round(p['channel_len'])}mm", f"d: {p['bore_d']:.2f} mm"]
    return [f"L: {round(p['channel_len'])}mm", f"d: {p['bore_d']:.2f} ->",
            f"{p['bore_end_d']:.2f} mm"]


def place_label(geometry, lines, info, p):
    cy, radius = p["start_arc_r"], info["Rd"]
    base = geometry["label_cutter"](lines, App.Placement())
    v = App.Vector
    low = info["cutter"].common(Part.makeBox(2*radius+2, 2*radius+2, 4,
                                            v(-radius-1, cy-radius-1, -1)))
    away = v(-info["outlet"].x, cy-info["outlet"].y, 0).normalize()
    side = v(-away.y, away.x, 0)
    heading = math.degrees(math.atan2(side.y, side.x)) % 180
    for angle in (heading, 0, 90, heading+45, heading-45):
        rotation = App.Rotation(v(0, 0, 1), angle)
        for shift in range(0, int(radius), 2):
            for lateral in (0, -4, 4, -8, 8):
                offset = away*shift+side*lateral
                label = base.copy()
                label.transformShape(App.Placement(v(0, cy, 0)+offset, rotation).toMatrix())
                if any(math.hypot(vertex.X, vertex.Y-cy) > radius-p["bottom_chamfer"]-0.5
                       for vertex in label.Vertexes):
                    continue
                clearance = label.distToShape(low)[0]
                if clearance >= geometry["LABEL_FLOOR"]:
                    return label, clearance, angle, offset.x, offset.y
    raise ValueError("24 pt D label does not fit the compact disc with the required airway clearance.")


def geometry_build(doc, p, action):
    geometry = namespace(doc.GeometryGenerator.Text, "folded_geometry")
    # The shared builder engraves a label; use a small provisional mark, then
    # reconstruct its unengraved outer-minus-airway solid for compact labelling.
    geometry["label_lines"] = lambda *args: ["D"]
    spine, channel, _, info = geometry["build"](p)
    part = info["outer"].cut(info["cutter"]).removeSplitter()
    lines = label_lines(p)
    label, clearance, angle, x, y = place_label(geometry, lines, info, p)
    part = part.cut(label).removeSplitter()
    info.update(label=label, label_lines=lines, label_clearance=clearance,
                label_shift=math.hypot(x, y), label_angle=angle)
    geometry["label_lines"] = lambda *args: lines
    geometry["validate"](p, spine, channel, part, info)
    pitch = pitch_namespace(doc, action)
    part = pitch["top_pitch"](part, "D", geometry["label_faces"], info["zT"],
                              (0, p["start_arc_r"]), info["Rd"], info["cutter"])
    return geometry, spine, part, info


def check_saved(doc, p, part, spine, info):
    require(doc.Burdon.Shape.isValid() and len(doc.Burdon.Shape.Solids) == 1, "Invalid saved higher-D body.")
    require(doc.Burdon.Shape.cut(part).Volume+part.cut(doc.Burdon.Shape).Volume < 0.01,
            "Saved higher-D body is stale.")
    require(abs(doc.ChannelSpine.Shape.Length-spine.Length) < 1e-4, "Saved higher-D spine is stale.")
    require(doc.Burdon.IdentificationLabel == " / ".join(info["label_lines"]), "Saved higher-D label is stale.")
    for key, value in p.items():
        require(abs(property_number(getattr(doc.VarSet, key), key)-value) < 1e-8,
                f"Saved higher-D parameter {key} differs from its generated geometry.")
    for name, filename in (("Generator", "burdon_gen.py"), ("AcousticGenerator", "acoustics.py")):
        with open(os.path.join(HERE, filename), encoding="utf-8") as handle:
            require(doc.getObject(name).Text == handle.read(), f"Embedded {name} is stale; run build.")
    path = os.path.join(HERE, "burdon (Meshed).stl")
    with open(path, "rb") as handle:
        handle.seek(80)
        facets = struct.unpack("<I", handle.read(4))[0]
    require(os.path.getsize(path) == 84+50*facets, "Higher-D STL is not binary.")
    mesh = Mesh.Mesh(path)
    require(mesh.isSolid() and mesh.CountFacets == facets, "Higher-D STL reload is not closed.")
    require(abs(mesh.BoundBox.ZMin) < 1e-5, "Higher-D STL is not on the bed.")
    require(abs(mesh.Volume-part.Volume)/part.Volume < 0.001, "Higher-D STL volume mismatch.")
    require(doc.Mesh.Mesh.isSolid() and doc.Mesh.Mesh.CountFacets == facets,
            "Saved higher-D print mesh is stale.")
    print("PASS saved higher-D document, sources, labels and closed binary STL")


def main():
    action = os.environ.get("FOLDED_ACTION", "build")
    require(action in ("build", "check", "export"), "Unknown FOLDED_ACTION.")
    require(action == "build" or os.path.isfile(PATH), "Build the higher D before checking or exporting.")
    doc = App.openDocument(PATH) if os.path.isfile(PATH) else create()
    try:
        if action == "build":
            for name, filename in (("AcousticGenerator", "acoustics.py"), ("Generator", "burdon_gen.py")):
                with open(os.path.join(HERE, filename), encoding="utf-8") as handle:
                    doc.getObject(name).Text = handle.read()
            reference = json.loads(doc.Reference.Text)
            reference.setdefault("a_reference_parameters", json.loads(doc.Burdon.BuildParameters))
            doc.Reference.Text = json.dumps(compact_reed(reference), sort_keys=True)
        acoustic, reference, model, reference_model = model_for(doc)
        a_reference = reference["a_reference_parameters"]
        if action == "build":
            p, acoustic_info = acoustic["solve"](
                reference["drone"], model, reference_model, a_reference)
            p.update(turns=2, start_arc_r=6.8)
            App.Console.PrintMessage("Solved higher D: "+json.dumps(p, sort_keys=True)+"\n")
        else:
            p = json.loads(doc.Burdon.BuildParameters)
            acoustic_info = acoustic["verify"](
                reference["drone"], p, model, reference_model, a_reference)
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
            doc.Label = "Round musette D - perfect fourth above A"
            doc.Burdon.Label = "Round D drone - perfect fourth above A"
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
                    "Saved higher-D body is stale.")
            require(abs(doc.ChannelSpine.Shape.Length-p["channel_len"]) < 1e-4,
                    "Saved higher-D spine is stale.")
            if action == "export":
                geometry["export_mesh"](doc)
                doc.save()
        check_saved(doc, p, part, spine, info)
        print("HIGHER D DESIGN", json.dumps(p, sort_keys=True))
        print("HIGHER D ACOUSTICS", json.dumps(acoustic_info, sort_keys=True))
        print("REFERENCE SETTINGS", json.dumps(reference["settings"], sort_keys=True))
    finally:
        App.closeDocument(doc.Name)


if __name__ == "__main__":
    main()
