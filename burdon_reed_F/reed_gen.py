"""Generate the compact 0.45 mm F reed from the preserved D reference."""
import ast
import json
import math
import os
import struct

import FreeCAD as App
import Mesh
import MeshPart
import Part

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = os.getcwd()
PATH = os.path.join(HERE, "burdon_reed_F.FCStd")
TONGUE_THICKNESS = 0.45
TIP_GAP_INCREASE = 0.3


def require(condition, message):
    if not condition:
        raise ValueError(message)


def namespace(source, name):
    tree = ast.parse(source)
    if isinstance(tree.body[-1], ast.If):
        tree.body.pop()
    ns = {"__name__": name}
    exec(compile(tree, name, "exec"), ns)
    return ns


def paired_texts():
    drone = App.openDocument(os.path.join(HERE, "..", "burdon_F", "Burdon.FCStd"))
    try:
        reference = json.loads(drone.Reference.Text)
        reed = reference["f_reed"]
        original_thickness = reed["tongue_t"]
        require(abs(original_thickness-0.5) < 1e-8, "Unexpected F drone reed reference thickness.")
        reed["tongue_t"] = TONGUE_THICKNESS
        reed["tongue_variants"] = [TONGUE_THICKNESS]
        settings = reference["settings"]
        original_gap = settings["actual_tip_gap"]
        require(original_gap > 0, "F drone reed reference tip gap must be positive.")
        settings["actual_tip_gap"] = original_gap + TIP_GAP_INCREASE
        reed["lay_tip_gap"] *= settings["actual_tip_gap"]/original_gap
        # Preserve the existing clip's pad position with the selected tongue.
        reed["lig_preload"] -= original_thickness-TONGUE_THICKNESS
        require(reed["lig_preload"] > 0, "Existing F ligature has no tongue preload.")
        return dict(Reference=json.dumps(reference, sort_keys=True),
                    GeometryGenerator=drone.ReedGeometryGenerator.Text,
                    AcousticGenerator=drone.AcousticGenerator.Text, DroneParameters=drone.Burdon.BuildParameters)
    finally:
        App.closeDocument(drone.Name)


def create():
    doc = App.newDocument("ReedF")
    for name in ("Reference", "GeometryGenerator", "AcousticGenerator", "DroneParameters"):
        doc.addObject("App::TextDocument", name)
    doc.addObject("App::TextDocument", "Generator")
    doc.addObject("App::VarSet", "VarSet")
    assembled = doc.addObject("App::DocumentObjectGroup", "Assembled")
    printed = doc.addObject("App::DocumentObjectGroup", "Print")
    for name in ("ReedBody", "Plug", "Ligature", "Tongue"):
        assembled.addObject(doc.addObject("Part::Feature", name))
        printed.addObject(doc.addObject("Mesh::Feature", name+"Mesh"))
    return doc


def param_values(reference):
    settings = reference["settings"]
    yield from ((key, value) for key, value in reference["f_reed"].items()
                if not isinstance(value, (list, tuple)))
    yield "ActualFreeLength", settings["free_length"]
    yield "PlugFaceDistance", settings["plug_position"]
    yield "PlugTravelIn", settings["plug_travel"][0]
    yield "PlugTravelOut", settings["plug_travel"][1]
    yield "ActualTongueTipGap", settings["actual_tip_gap"]


def compact_plug(ns, rp):
    pitch, major, minor, flank, off = ns["thread_geom"](rp)
    root, crest = minor-off, major-off
    shank_len, head_h, head_r = rp["plug_shank"], rp["plug_head"], rp["plug_od"]/2
    shank = ns["revolve"]([(0, 0), (root-0.5, 0), (crest, crest-root+0.5),
                           (crest, shank_len-0.6), (root+0.4, shank_len), (0, shank_len)])
    # Cut the space between male turns with the same helix tool as the nut.
    def groove_half_width(r):
        return pitch/2-(pitch/16+(major-r)*flank-off/math.cos(math.pi/6))

    outer = crest+0.2
    w0, w1 = groove_half_width(root), groove_half_width(outer)
    groove = [(root, -w0), (outer, -w1), (outer, w1), (root, w0)]
    threaded = ns["helical_groove_cut"](shank, groove, pitch, -pitch/2, shank_len+2*pitch)
    require(threaded.Volume < shank.Volume and threaded.Volume > math.pi*root**2*(shank_len-1),
            "The compact plug thread did not cut a continuous shank.")

    v = App.Vector
    head = Part.makeCylinder(head_r, head_h, v(0, 0, shank_len))
    head = head.makeChamfer(0.5, [e for e in head.Edges
                                 if abs(e.BoundBox.ZMin-shank_len-head_h) < 1e-6])
    serrations = [Part.makeCylinder(0.7, head_h+1,
                  v(head_r*math.cos(i*math.tau/12), head_r*math.sin(i*math.tau/12), shank_len-0.5))
                  for i in range(12)]
    return threaded.fuse(head.cut(serrations)).removeSplitter()


def verify_fit(shapes, rp, settings, info):
    body, plug, ligature = (shapes[name] for name in ("ReedBody", "Plug", "Ligature"))
    ztop, wall = info["ztop"], rp["plug_od"]/2-(rp["thread_d"]/2+rp["thread_offset"])
    require(wall >= 1-1e-7, "Full collar wall at the thread root is under 1 mm.")
    pitch, table_end = rp["thread_pitch"], rp["table_end"]
    axis = App.Vector(0, 0, 1)
    groove_start = table_end+2.5
    first, last = settings["plug_travel"]
    require(first < settings["plug_position"] < last, "Nominal plug setting is not inside its travel.")
    overlap, min_engagement = 0, math.inf
    for x in (first, settings["plug_position"], last):
        face = table_end+x
        require(face+rp["plug_shank"] >= ztop+0.2-1e-7, "Plug head contacts the collar.")
        engaged = min(ztop-1.0, face+rp["plug_shank"]-0.6)-max(groove_start+0.75, face+1)
        require(engaged >= 3*pitch, "Fewer than three full turns of plug engagement.")
        min_engagement = min(min_engagement, engaged)
        item = plug.copy()
        item.Placement = App.Placement(axis*face, App.Rotation(axis, 360*(face-groove_start)/pitch))
        overlap = max(overlap, item.common(body).Volume)
    require(overlap < 1e-3, f"Plug thread interferes with the body ({overlap:.4f} mm^3).")

    def section(radius, z):
        return Part.Face(Part.Wire(Part.makeCircle(radius, axis*z)))

    window_z = (rp["window_z0"]+rp["window_z1"])/2
    for r, z in ((rp["bore_d"]/2-0.01, -rp["tail_len"]),
                 (rp["chamber_d"]/2-0.01, window_z),
                 (info["r_nut"]-0.01, ztop)):
        require(body.common(section(r, z)).Area < 1e-6, "Blocked reed airway.")
    window_axis = Part.makeLine(axis*window_z, App.Vector(rp["body_od"], 0, window_z))
    require(body.common(window_axis).Length < 1e-6, "Blocked reed window.")
    pad = rp["table_d"]+rp["tongue_t"]-rp["lig_preload"]
    expected_pad = App.Vector(pad, 0, rp["lig_h"]/2)
    require(ligature.distToShape(Part.Vertex(expected_pad))[0] < 1e-6
            and not ligature.isInside(expected_pad-App.Vector(0.01, 0, 0), 1e-7, True),
            "F clip does not provide the specified tongue preload.")
    require(rp["lig_gap"] < rp["body_od"], "F clip cannot retain the reed body.")
    require(rp["table_d"]**2+(rp["tongue_w"]/2)**2 < (rp["body_od"]/2)**2,
            "The compact lay does not back the full tongue width.")
    info.update(collar_wall=wall, plug_overlap=overlap, min_engagement=min_engagement)


def geometry(doc):
    reference = json.loads(doc.Reference.Text)
    rp, settings = reference["f_reed"], reference["settings"]
    ns = namespace(doc.GeometryGenerator.Text, "reed_geometry")
    body, info = ns["reed_body"](rp)
    shapes = dict(ReedBody=body, Plug=compact_plug(ns, rp), Ligature=ns["ligature"](rp),
                  Tongue=ns["tongue"](rp, rp["tongue_t"]))
    require(all(shape.isValid() and len(shape.Solids) == 1 for shape in shapes.values()),
            "Invalid F reed geometry.")
    require(info["table_wall"] >= 0.55, "F reed lay wall is less than 0.55 mm.")
    require(max(rp["shoulder_od"], rp["plug_od"], rp["lig_od"]) < rp["socket_bore_d"],
            "F reed cannot pass through the standard bag socket.")
    require(rp["tail_od"] < 10 and rp["tail_len"] == 15, "F reed tail does not fit its drone seat.")
    scale = settings["tongue_scale"]
    require(abs(rp["tongue_w"]-8*scale) < 1e-8
            and abs(rp["tongue_t"]-TONGUE_THICKNESS) < 1e-8
            and abs(rp["tongue_len"]-38*scale) < 1e-8,
            "F tongue dimensions differ from the selected D-based design.")
    tongue_tip = settings["placements"]["Tongue"]["position"][2]+rp["tongue_len"]
    root_z = settings["placements"]["Tongue"]["position"][2]
    ligature_far = settings["placements"]["Ligature"]["position"][2]+rp["lig_h"]
    free_length = tongue_tip-ligature_far
    require(abs(free_length-settings["free_length"]) < 1e-7,
            "F scaled ligature position does not produce the requested free length.")
    require(rp["window_z0"] >= root_z and rp["window_z1"] <= tongue_tip,
            "F scaled window is not fully covered by the tongue.")
    require(rp["window_w"] <= rp["tongue_w"],
            "F scaled window is wider than its tongue.")
    z0 = rp["shoulder_len"]+(rp["shoulder_od"]-rp["body_od"])/2
    u = (tongue_tip-rp["lay_start"])/(z0+rp["table_tongue_len"]-rp["lay_start"])
    tip_gap = rp["lay_tip_gap"]*(2*u+u*u)/3
    require(abs(tip_gap-settings["actual_tip_gap"]) < 1e-7,
            "F scaled quadratic lay profile does not produce the requested tip gap.")
    info.update(free_length=free_length, tip_gap=tip_gap,
                window_coverage=rp["window_z1"]-rp["window_z0"])
    verify_fit(shapes, rp, settings, info)
    return shapes, reference, info


def snapshot_ligature(doc):
    if doc.getObject("ReferenceLigature") is not None:
        return
    source = App.openDocument(os.path.join(HERE, "..", "burdon_reed_D", "burdon_reed_D.FCStd"))
    try:
        local = source.Ligature.Shape.copy()
        local.Placement = App.Placement()
    finally:
        App.closeDocument(source.Name)
    reference = doc.addObject("Part::Feature", "ReferenceLigature")
    reference.Label = "saved D ligature geometry (reference)"
    reference.Shape = local
    reference.Visibility = False
    App.Console.PrintMessage("Preserved the actual saved D ligature geometry in the F document.\n")


def print_shape(name, shape):
    item = shape.copy()
    if name in ("ReedBody", "Plug"):
        item.rotate(App.Vector(), App.Vector(1, 0, 0), 180)
    bb = item.optimalBoundingBox()
    item.translate(App.Vector(-bb.XMin, -bb.YMin, -bb.ZMin))
    return item


def acoustic_check(doc, reference):
    ns = namespace(doc.AcousticGenerator.Text, "f_acoustics")
    model, reference_model = ns["paired_models"](doc.GeometryGenerator.Text, reference)
    candidate = json.loads(doc.DroneParameters.Text)
    require(abs(model["P"]["tongue_t"]-ns["TESTED_TONGUE"]) < 1e-8
            and abs(model["P"]["lay_tip_gap"]-ns["TESTED_TIP_GAP"]) < 1e-8,
            "F reed differs from the hardware-tested retuning reference.")
    drone_checks = ns["verify"](reference["drone"], candidate, model, reference_model)
    tested = dict(model, P=dict(model["P"], tongue_t=0.4))
    frequency = ns["fundamental"](candidate, model)
    tested_frequency = ns["fundamental"](candidate, tested)
    compliance, resonance, closing = model["tongue_props"](
        model["P"]["free_len_nom"], model["P"]["tongue_t"], model["P"])
    _, _, tested_closing = tested["tongue_props"](
        tested["P"]["free_len_nom"], tested["P"]["tongue_t"], tested["P"])
    checks = dict(f_model_hz=frequency, tested_0_4_model_hz=tested_frequency,
                  hardware_observation=drone_checks["hardware_observation"],
                  change_from_0_4_cents=1200*math.log2(frequency/tested_frequency),
                  reed_resonance_hz=resonance, reed_compliance=compliance,
                  closing_pressure_cmH2O=closing/98.0665,
                  closing_pressure_ratio_to_0_4=closing/tested_closing)
    first, last = reference["settings"]["plug_travel"]
    checks["plug_in_model_hz"] = ns["fundamental"](candidate, model, plug_position=first)
    checks["plug_out_model_hz"] = ns["fundamental"](candidate, model, plug_position=last)
    return checks


def check_saved(doc, shapes, reference):
    positions = reference["settings"]["placements"]
    for key, value in param_values(reference):
        actual = getattr(doc.VarSet, key)
        actual = actual.Value if hasattr(actual, "Value") else actual
        require(abs(actual-value) < 1e-8, f"Saved F reed parameter {key} differs from its reference.")
    for name, local in shapes.items():
        obj = doc.getObject(name)
        expected = local.copy()
        if name in positions:
            saved = positions[name]
            expected.Placement = App.Placement(App.Vector(*saved["position"]),
                                               App.Rotation(*saved["quaternion"]))
        require(Part.getShape(obj).cut(expected).Volume+expected.cut(Part.getShape(obj)).Volume < 0.01,
                f"Saved {name} is stale.")
        path = os.path.join(HERE, obj.Label+" (Meshed).stl")
        with open(path, "rb") as handle:
            handle.seek(80)
            facets = struct.unpack("<I", handle.read(4))[0]
        require(os.path.getsize(path) == 84+50*facets, f"{name} STL is not binary.")
        mesh = Mesh.Mesh(path)
        require(mesh.isSolid() and mesh.CountFacets == facets, f"{name} STL is not closed.")
        require(abs(mesh.BoundBox.ZMin) < 1e-5, f"{name} STL is not on the bed.")
        require(abs(mesh.Volume-local.Volume)/local.Volume < 0.001, f"{name} mesh volume mismatch.")
        if name == "Tongue":
            require(abs(mesh.BoundBox.ZLength-TONGUE_THICKNESS) < 1e-5,
                    "F tongue STL has the wrong print thickness.")
        print_obj = doc.getObject(name+"Mesh")
        require(print_obj.Mesh.isSolid() and print_obj.Mesh.CountFacets == facets,
                f"Saved {name} print mesh is stale or not closed.")
        column = list(shapes).index(name)
        require(abs(print_obj.Placement.Base.x-(10+30*column)) < 1e-6
                and abs(print_obj.Placement.Base.y-10) < 1e-6,
                f"{name} is not in its separated print-layout column.")
    tongue = Part.getShape(doc.Tongue).optimalBoundingBox()
    ligature_far = doc.Ligature.Placement.Base.z+reference["f_reed"]["lig_h"]
    require(abs(tongue.ZMax-ligature_far-reference["settings"]["free_length"]) < 1e-6,
            "Saved reed free span is incorrect.")
    require(abs(Part.getShape(doc.Plug).optimalBoundingBox().ZMin-reference["f_reed"]["table_end"]
                -reference["settings"]["plug_position"]) < 1e-6, "Saved plug position is incorrect.")
    with open(os.path.join(HERE, "reed_gen.py"), encoding="utf-8") as handle:
        require(doc.Generator.Text == handle.read(), "Embedded F reed generator is stale.")
    print("PASS saved F reed: scaled placements; four closed binary print-ready STLs")


def main():
    action = os.environ.get("REED_ACTION", "build")
    require(action in ("build", "check", "export"), "Unknown REED_ACTION.")
    require(action == "build" or os.path.isfile(PATH), "Build the F reed before checking/exporting.")
    doc = App.openDocument(PATH) if os.path.isfile(PATH) else create()
    try:
        texts = paired_texts()
        if action == "build":
            doc.Label = "Compact F reed - 0.45 mm tongue"
            for name, text in texts.items():
                doc.getObject(name).Text = text
            snapshot_ligature(doc)
        else:
            for name, text in texts.items():
                require(doc.getObject(name).Text == text, f"Paired {name} mismatch; rebuild the F reed.")
        require(doc.getObject("ReferenceLigature") is not None, "Build F to snapshot its reference ligature.")
        shapes, reference, info = geometry(doc)
        checks = acoustic_check(doc, reference)
        if action == "export":
            check_saved(doc, shapes, reference)
        if action == "build":
            names = dict(ReedBody="reed-body-F", Plug="tuning-plug-F",
                         Ligature="ligature-F", Tongue="tongue-F-0.45")
            for name, shape in shapes.items():
                obj = doc.getObject(name)
                obj.Shape = shape
                obj.Label = names[name]
                if name in reference["settings"]["placements"]:
                    saved = reference["settings"]["placements"][name]
                    obj.Placement = App.Placement(App.Vector(*saved["position"]), App.Rotation(*saved["quaternion"]))
                obj.Visibility = True
            with open(os.path.join(HERE, "reed_gen.py"), encoding="utf-8") as handle:
                doc.Generator.Text = handle.read()
            if "AcousticChecks" not in doc.VarSet.PropertiesList:
                doc.VarSet.addProperty("App::PropertyString", "AcousticChecks", "Checks")
            doc.VarSet.AcousticChecks = json.dumps(checks, sort_keys=True)
            for key, value in param_values(reference):
                if key not in doc.VarSet.PropertiesList:
                    kind = "Float" if key in ("c", "rho", "E", "density", "model_offset_cents") else "Length"
                    doc.VarSet.addProperty("App::Property"+kind, key, "Reed")
                setattr(doc.VarSet, key, value)
                doc.VarSet.setEditorMode(key, 1)
        if action in ("build", "export"):
            for column, (name, shape) in enumerate(shapes.items()):
                mesh = MeshPart.meshFromShape(Shape=print_shape(name, shape), LinearDeflection=0.025,
                                              AngularDeflection=math.radians(2), Relative=False)
                require(mesh.isSolid(), f"{name} export mesh is not closed.")
                print_obj = doc.getObject(name+"Mesh")
                print_obj.Placement = App.Placement()
                print_obj.Mesh = mesh
                print_obj.Placement = App.Placement(App.Vector(10+30*column, 10, 0), App.Rotation())
                path = os.path.join(HERE, doc.getObject(name).Label+" (Meshed).stl")
                mesh.write(path, "STL")
                print("EXPORTED", path, mesh.CountFacets)
            doc.Assembled.Visibility = True
            doc.Print.Visibility = False
            doc.recompute()
            doc.saveAs(PATH)
            print("SAVED", PATH)
        check_saved(doc, shapes, reference)
        print("F REED CHECKS", json.dumps(checks, sort_keys=True))
        print("F REED GEOMETRY", json.dumps(info, sort_keys=True))
    finally:
        App.closeDocument(doc.Name)


if __name__ == "__main__":
    main()
