"""Generate the scaled 0.4 mm A reed at the saved D reed's actual settings."""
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
PATH = os.path.join(HERE, "burdon_reed_A.FCStd")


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


def create():
    drone = App.openDocument(os.path.join(HERE, "..", "burdon_A", "Burdon.FCStd"))
    try:
        texts = dict(Reference=drone.Reference.Text, GeometryGenerator=drone.ReedGeometryGenerator.Text,
                     AcousticGenerator=drone.AcousticGenerator.Text, DroneParameters=drone.Burdon.BuildParameters)
    finally:
        App.closeDocument(drone.Name)
    doc = App.newDocument("ReedA")
    doc.Label = "A reed - 0.4 mm scaled tongue"
    for name, text in texts.items():
        doc.addObject("App::TextDocument", name).Text = text
    doc.addObject("App::TextDocument", "Generator")
    vs = doc.addObject("App::VarSet", "VarSet")
    rp = json.loads(texts["Reference"])["a_reed"]
    for key, value in rp.items():
        if isinstance(value, (list, tuple)):
            continue
        kind = "Float" if key in ("c", "rho", "E", "density", "model_offset_cents") else "Length"
        vs.addProperty("App::Property"+kind, key, "Reed")
        setattr(vs, key, value)
        vs.setEditorMode(key, 1)
    assembled = doc.addObject("App::DocumentObjectGroup", "Assembled")
    printed = doc.addObject("App::DocumentObjectGroup", "Print")
    for name in ("ReedBody", "Plug", "Ligature", "Tongue"):
        assembled.addObject(doc.addObject("Part::Feature", name))
        printed.addObject(doc.addObject("Mesh::Feature", name+"Mesh"))
    return doc


def geometry(doc):
    reference = json.loads(doc.Reference.Text)
    rp, settings = reference["a_reed"], reference["settings"]
    ns = namespace(doc.GeometryGenerator.Text, "reed_geometry")
    body, info = ns["reed_body"](rp)
    shapes = dict(ReedBody=body, Plug=ns["plug"](rp), Ligature=ns["ligature"](rp),
                  Tongue=ns["tongue"](rp, rp["tongue_t"]))
    require(all(shape.isValid() and len(shape.Solids) == 1 for shape in shapes.values()),
            "Invalid A reed geometry.")
    require(info["table_wall"] >= 0.49, "A reed lay wall is less than 0.49 mm.")
    require(max(rp["shoulder_od"], rp["plug_od"], rp["lig_od"]) < rp["socket_bore_d"],
            "A reed cannot pass through the standard bag socket.")
    require(rp["tail_od"] < 10 and rp["tail_len"] == 15, "A reed tail does not fit its drone seat.")
    scale = settings["tongue_scale"]
    require(abs(rp["tongue_w"]-8*scale) < 1e-8
            and abs(rp["tongue_t"]-0.6*scale) < 1e-8
            and abs(rp["tongue_len"]-38*scale) < 1e-8,
            "A tongue dimensions are not uniformly scaled from the saved D reed.")
    tongue_tip = settings["placements"]["Tongue"]["position"][2]+rp["tongue_len"]
    root_z = settings["placements"]["Tongue"]["position"][2]
    ligature_far = settings["placements"]["Ligature"]["position"][2]+rp["lig_h"]
    free_length = tongue_tip-ligature_far
    require(abs(free_length-settings["free_length"]) < 1e-7,
            "A scaled ligature position does not produce the requested free length.")
    require(rp["window_z0"] >= root_z and rp["window_z1"] <= tongue_tip,
            "A scaled window is not fully covered by the tongue.")
    require(rp["window_w"] <= rp["tongue_w"],
            "A scaled window is wider than its tongue.")
    z0 = rp["shoulder_len"]+(rp["shoulder_od"]-rp["body_od"])/2
    u = (tongue_tip-rp["lay_start"])/(z0+rp["table_tongue_len"]-rp["lay_start"])
    tip_gap = rp["lay_tip_gap"]*(2*u+u*u)/3
    require(abs(tip_gap-settings["actual_tip_gap"]) < 1e-7,
            "A scaled quadratic lay profile does not produce the requested tip gap.")
    info.update(free_length=free_length, tip_gap=tip_gap,
                window_coverage=rp["window_z1"]-rp["window_z0"])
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
    App.Console.PrintMessage("Preserved the actual saved D ligature geometry in the A document.\n")


def print_shape(name, shape):
    item = shape.copy()
    if name in ("ReedBody", "Plug"):
        item.rotate(App.Vector(), App.Vector(1, 0, 0), 180)
    bb = item.optimalBoundingBox()
    item.translate(App.Vector(-bb.XMin, -bb.YMin, -bb.ZMin))
    return item


def acoustic_check(doc, reference):
    ns = namespace(doc.AcousticGenerator.Text, "a_acoustics")
    settings = reference["settings"]
    rp = dict(reference["a_reed"], free_len_nom=settings["free_length"], lay_tip_gap=settings["actual_tip_gap"])
    model = ns["reed_model"](doc.GeometryGenerator.Text, rp)
    reference_model = ns["reed_model"](
        doc.GeometryGenerator.Text,
        dict(reference["reed"], free_len_nom=settings["d_free_length"],
             lay_tip_gap=settings["d_actual_tip_gap"]))
    ranges = model["tuning_ranges"]
    x = settings["plug_position"]
    model["tuning_ranges"] = lambda p: ((x, x), ranges(p)[1])
    d_ranges = reference_model["tuning_ranges"]
    reference_model["tuning_ranges"] = lambda p: ((x, x), d_ranges(p)[1])
    candidate = json.loads(doc.DroneParameters.Text)
    checks = ns["verify"](reference["drone"], candidate, model, reference_model)
    # Evaluate the actual plug travel at the copied vibrating span.
    travel = ranges(rp)[0]
    checks["plug_in_model_hz"] = ns["fundamental"](candidate, model, plug_position=travel[0])
    checks["plug_out_model_hz"] = ns["fundamental"](candidate, model, plug_position=travel[1])
    return checks


def check_saved(doc, shapes, reference):
    positions = reference["settings"]["placements"]
    for key, value in reference["a_reed"].items():
        if not isinstance(value, (list, tuple)):
            actual = getattr(doc.VarSet, key)
            actual = actual.Value if hasattr(actual, "Value") else actual
            require(abs(actual-value) < 1e-8, f"Saved A reed parameter {key} differs from its reference.")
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
        print_obj = doc.getObject(name+"Mesh")
        require(print_obj.Mesh.isSolid() and print_obj.Mesh.CountFacets == facets,
                f"Saved {name} print mesh is stale or not closed.")
        column = list(shapes).index(name)
        require(abs(print_obj.Placement.Base.x-(10+30*column)) < 1e-6
                and abs(print_obj.Placement.Base.y-10) < 1e-6,
                f"{name} is not in its separated print-layout column.")
    tongue = Part.getShape(doc.Tongue).optimalBoundingBox()
    ligature_far = doc.Ligature.Placement.Base.z+reference["a_reed"]["lig_h"]
    require(abs(tongue.ZMax-ligature_far-reference["settings"]["free_length"]) < 1e-6,
            "Copied reed free span is incorrect.")
    require(abs(Part.getShape(doc.Plug).optimalBoundingBox().ZMin-reference["a_reed"]["table_end"]
                -reference["settings"]["plug_position"]) < 1e-6, "Copied plug position is incorrect.")
    with open(os.path.join(HERE, "reed_gen.py"), encoding="utf-8") as handle:
        require(doc.Generator.Text == handle.read(), "Embedded A reed generator is stale.")
    print("PASS saved A reed: scaled placements; four closed binary print-ready STLs")


def main():
    action = os.environ.get("REED_ACTION", "build")
    require(action in ("build", "check", "export"), "Unknown REED_ACTION.")
    require(action == "build" or os.path.isfile(PATH), "Build the A reed before checking/exporting.")
    doc = App.openDocument(PATH) if os.path.isfile(PATH) else create()
    try:
        if action == "build":
            snapshot_ligature(doc)
        require(doc.getObject("ReferenceLigature") is not None, "Build A to snapshot its reference ligature.")
        shapes, reference, info = geometry(doc)
        checks = acoustic_check(doc, reference)
        if action == "export":
            check_saved(doc, shapes, reference)
        if action == "build":
            names = dict(ReedBody="reed-body-A", Plug="tuning-plug-A",
                         Ligature="ligature-A", Tongue="tongue-A-0.4")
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
            for name, key in (("ActualFreeLength", "free_length"), ("PlugFaceDistance", "plug_position"),
                              ("ActualTongueTipGap", "actual_tip_gap")):
                if name not in doc.VarSet.PropertiesList:
                    doc.VarSet.addProperty("App::PropertyLength", name, "Saved setup")
                setattr(doc.VarSet, name, reference["settings"][key])
                doc.VarSet.setEditorMode(name, 1)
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
        print("A REED CHECKS", json.dumps(checks, sort_keys=True))
        print("A REED GEOMETRY", json.dumps(info, sort_keys=True))
    finally:
        App.closeDocument(doc.Name)


if __name__ == "__main__":
    main()
