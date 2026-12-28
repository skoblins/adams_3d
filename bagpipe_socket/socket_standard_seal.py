"""Add and export the separate flexible liner for the standard bag socket."""
import math
import os
import struct

import FreeCAD as App
import MeshPart
import Part
import Sketcher

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = os.getcwd()

PATH = os.path.join(HERE, "BagPipeSocket.FCStd")


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def add_parameter(vs, name, kind, value, group, description):
    if name not in vs.PropertiesList:
        vs.addProperty("App::Property"+kind, name, group, description)
        setattr(vs, name, value)


def configure(doc):
    vs = doc.VarSet
    for args in (
        ("seal_bore_growth", "Length", 2.0, "Flexible seal", "Radial increase in the standard socket entry bore."),
        ("seal_radial_interference", "Length", 0.0, "Flexible seal", "Radial squeeze against the spigot."),
        ("seal_insert_d", "Length", 20.0, "Flexible seal", "Outside diameter of the matching spigot."),
        ("seal_infill_pct", "Float", 5.0, "Flexible seal", "Recommended flexible-filament infill percentage."),
        ("seal_bevel", "Length", 1.0, "Flexible seal", "45-degree internal entry bevel depth and radial expansion."),
        ("seal_inner_d", "Length", 0.0, "Flexible seal", "Derived free diameter of the TPU liner."),
        ("seal_stop_radial", "Length", 2.0, "Flexible seal", "Radial projection of the bag-side seal stop."),
        ("seal_stop_height", "Length", 1.0, "Flexible seal", "Axial height of the bag-side seal stop."),
    ):
        add_parameter(vs, *args)
    vs.setExpression("seal_inner_d", "seal_insert_d - 2 * seal_radial_interference")
    vs.setEditorMode("seal_inner_d", 1)

    doc.Sketch.setExpression(
        "Constraints[17]",
        "VarSet.r_in + VarSet.eps_loose + VarSet.seal_bore_growth",
    )

    stop_sketch = doc.getObject("StandardSealStopSketch")
    if stop_sketch is None:
        stop_sketch = doc.addObject("Sketcher::SketchObject", "StandardSealStopSketch")
        doc.Body.addObject(stop_sketch)
        stop_sketch.Label = "Seal stop profile (bag side)"
        for radius in (12.3, 11.2):
            index = stop_sketch.addGeometry(Part.Circle(App.Vector(0, 0, 0), App.Vector(0, 0, 1), radius), False)
            stop_sketch.addConstraint(Sketcher.Constraint("Coincident", index, 3, -1, 1))
            stop_sketch.addConstraint(Sketcher.Constraint("Radius", index, radius))
    stop_sketch.setExpression("Constraints[1]", "VarSet.r_in + VarSet.eps_loose + VarSet.seal_bore_growth + 0.1 mm")
    stop_sketch.setExpression("Constraints[3]", "VarSet.r_in + VarSet.eps_loose + VarSet.seal_bore_growth - VarSet.seal_stop_radial")
    stop = doc.getObject("StandardSealStop")
    if stop is None:
        stop = doc.Body.newObject("PartDesign::Pad", "StandardSealStop")
        stop.Label = "Bag-side TPU seal stop"
        stop.Profile = stop_sketch
    stop.setExpression("Length", "VarSet.seal_stop_height")
    doc.Body.Tip = stop
    doc.Thread_M28_2_LeadInChamfer.Visibility = False
    stop_sketch.Visibility = False
    stop.Visibility = True

    seal_group = doc.getObject("StandardSeal")
    if seal_group is None:
        seal_group = doc.addObject("App::DocumentObjectGroup", "StandardSeal")
        seal_group.Label = "Standard socket: separate TPU seal"
        doc.StandardSocket.addObject(seal_group)

    outer = doc.getObject("StandardSealOuter") or doc.addObject("Part::Cylinder", "StandardSealOuter")
    outer.Label = "TPU seal outer profile"
    outer.setExpression("Radius", "VarSet.r_in + VarSet.eps_loose + VarSet.seal_bore_growth")
    outer.setExpression("Height", "VarSet.l_in - VarSet.seal_stop_height")
    outer.setExpression("Placement.Base.z", "VarSet.seal_stop_height")

    inner = doc.getObject("StandardSealCore") or doc.addObject("Part::Cylinder", "StandardSealCore")
    inner.Label = "TPU seal central free opening"
    inner.setExpression("Radius", "VarSet.seal_inner_d / 2")
    inner.setExpression("Height", "VarSet.l_in - VarSet.seal_stop_height - VarSet.seal_bevel")
    inner.setExpression("Placement.Base.z", "VarSet.seal_stop_height")

    bottom = doc.getObject("StandardSealBottomBevel") or doc.addObject("Part::Cone", "StandardSealBottomBevel")
    bottom.Label = "TPU seal plug-entry 45-degree bevel"
    bottom.setExpression("Radius1", "VarSet.seal_inner_d / 2")
    bottom.setExpression("Radius2", "VarSet.seal_inner_d / 2 + VarSet.seal_bevel")
    bottom.setExpression("Height", "VarSet.seal_bevel")
    bottom.setExpression("Placement.Base.z", "VarSet.l_in - VarSet.seal_bevel")

    core = doc.getObject("StandardSealCoreProfile") or doc.addObject("Part::MultiFuse", "StandardSealCoreProfile")
    core.Label = "TPU seal complete internal opening"
    core.Shapes = [inner, bottom]
    core.Refine = True

    liner = doc.getObject("StandardSealLiner") or doc.addObject("Part::Cut", "StandardSealLiner")
    liner.Label = "socket-bag-seal (TPU, 5% infill)"
    liner.Base = outer
    liner.Tool = core
    liner.Refine = True
    if "InfillPercent" not in liner.PropertiesList:
        liner.addProperty("App::PropertyFloat", "InfillPercent", "Printing",
                          "Recommended flexible-filament infill percentage.")
    liner.setExpression("InfillPercent", "VarSet.seal_infill_pct")
    for obj in (outer, inner, bottom, core, liner):
        if obj not in seal_group.Group:
            seal_group.addObject(obj)
    for obj in (outer, inner, bottom, core):
        obj.Visibility = False
    liner.Visibility = True
    if App.GuiUp and liner.ViewObject:
        liner.ViewObject.ShapeColor = (0.15, 0.68, 0.58)
    doc.recompute()
    return liner


def validate(doc):
    vs = doc.VarSet
    bore_r = vs.r_in.Value + vs.eps_loose.Value + vs.seal_bore_growth.Value
    liner_r = vs.seal_insert_d.Value/2 - vs.seal_radial_interference.Value
    require(vs.seal_bore_growth.Value > 0, "Standard socket seal bore growth must be positive.")
    require(0 <= vs.seal_radial_interference.Value < vs.seal_insert_d.Value/2,
            "Standard socket seal interference must be non-negative and leave an opening.")
    require(abs(vs.seal_bevel.Value-1.0) < 1e-8,
            "Standard socket seal bevel must be 1 mm axial and radial for 45 degrees.")
    stop_h = vs.seal_stop_height.Value
    stop_r = bore_r - vs.seal_stop_radial.Value
    require(0 < stop_h < vs.l_in.Value - vs.seal_bevel.Value,
            "Seal stop height must leave room for the liner and entry bevel.")
    require(vs.seal_insert_d.Value / 2 < stop_r < bore_r,
            "Seal stop must retain the liner while leaving clearance for the spigot.")
    require(abs(vs.seal_inner_d.Value -
                (vs.seal_insert_d.Value-2*vs.seal_radial_interference.Value)) < 1e-8,
            "Unexpected free liner ID.")
    require(0 < vs.seal_infill_pct <= 100, "Seal infill must be between 0 and 100 percent.")
    require(abs(doc.StandardSealLiner.InfillPercent-vs.seal_infill_pct) < 1e-8,
            "Liner infill metadata does not match the parameters.")
    require(abs(abs(doc.Sketch.Geometry[0].StartPoint.x) - bore_r) < 1e-8,
            "Standard socket bore expression did not update.")
    for obj in (doc.Body, doc.Body001, doc.Body002, doc.StandardSealLiner):
        require(obj.Shape.isValid() and len(obj.Shape.Solids) == 1, "Invalid standard socket solid: "+obj.Label)

    bevel = vs.seal_bevel.Value
    inner_profile = Part.makeCylinder(liner_r, vs.l_in.Value-stop_h-bevel,
                                      App.Vector(0, 0, stop_h))
    inner_profile = inner_profile.fuse(Part.makeCone(
        liner_r, liner_r+bevel, bevel, App.Vector(0, 0, vs.l_in.Value-bevel)))
    expected = Part.makeCylinder(bore_r, vs.l_in.Value-stop_h, App.Vector(0, 0, stop_h)).cut(inner_profile)
    liner = doc.StandardSealLiner.Shape
    require(liner.cut(expected).Volume + expected.cut(liner).Volume < 1e-6,
            "TPU liner dimensions do not match the receiving bore and spigot.")
    body = doc.Body.Shape
    require(body.common(liner).Volume < 1e-6, "TPU liner overlaps the socket wall.")
    old_body = doc.Thread_M28_2_LeadInChamfer.Shape
    stop_shape = Part.makeCylinder(bore_r, stop_h).cut(Part.makeCylinder(stop_r, stop_h))
    require(old_body.cut(body).Volume < 1e-6 and
            body.cut(old_body).cut(stop_shape).Volume < 1e-6 and
            stop_shape.cut(body).Volume < 1e-6,
            "The base change does not match the bag-side retaining ring.")
    require(body.common(Part.makeCylinder(stop_r, stop_h)).Volume < 1e-6,
            "Seal stop obstructs the specified opening.")
    spigot = Part.makeCylinder(vs.seal_insert_d.Value/2, 50, App.Vector(0, 0, vs.l_in.Value-50))
    overlap = liner.common(spigot).Volume
    if vs.seal_radial_interference.Value == 0:
        require(overlap < 1e-6, "The zero-interference seal overlaps the spigot.")
    else:
        require(overlap > 1e-3, "The model does not represent radial TPU compression.")
    require(abs(liner.BoundBox.ZMin-stop_h) < 1e-8 and
            abs(liner.BoundBox.ZMax-vs.l_in.Value) < 1e-8,
            "TPU liner does not seat against the stop.")
    bad = [obj.Name for obj in doc.Objects if {"Error", "Invalid"} & set(obj.State)]
    require(not bad, "Invalid standard socket objects: "+str(bad))
    print(f"PASS standard socket bore Ø{2*bore_r:g}, {vs.l_in.Value-stop_h:g} mm liner, "
          f"free ID Ø{vs.seal_inner_d.Value:g}, stop opening Ø{2*stop_r:g}")


def same_shape(current, previous, label):
    require(abs(current.Volume-previous.Volume) < 1e-7, label+" volume changed unexpectedly.")
    require(current.cut(previous).Volume < 1e-6 and previous.cut(current).Volume < 1e-6,
            label+" geometry changed unexpectedly.")


def mesh_and_export(shape, path, label):
    mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.025,
                                  AngularDeflection=math.radians(2), Relative=False)
    require(mesh.isSolid() and not mesh.hasNonManifolds(), "Invalid mesh: "+label)
    require(not mesh.getSelfIntersections(), "Self-intersections: "+label)
    mesh.write(path, "STL")
    with open(path, "rb") as handle:
        handle.seek(80)
        facets = struct.unpack("<I", handle.read(4))[0]
    require(facets == mesh.CountFacets and os.path.getsize(path) == 84+50*facets,
            "Invalid binary STL: "+label)
    print("EXPORTED", os.path.basename(path), facets, flush=True)
    return mesh


def export_standard(doc):
    base_mesh = mesh_and_export(
        doc.Body.Shape, os.path.join(HERE, "socket-base (Meshed).stl"), "socket-base")
    doc.PrintMesh.Mesh = base_mesh

    liner_shape = doc.StandardSealLiner.Shape.copy()
    liner_shape.translate(App.Vector(0, 0, -doc.VarSet.seal_stop_height.Value))
    liner_mesh = mesh_and_export(
        liner_shape, os.path.join(HERE, "socket-bag-seal (Meshed).stl"),
        "socket-bag-seal")
    liner_mesh.translate(45, 0, 0)
    print_liner = doc.getObject("StandardSealPrintMesh")
    if print_liner is None:
        print_liner = doc.addObject("Mesh::Feature", "StandardSealPrintMesh")
    print_liner.Label = "socket-bag-seal (Meshed)"
    print_liner.Mesh = liner_mesh
    if print_liner not in doc.PrintMeshes.Group:
        doc.PrintMeshes.addObject(print_liner)


def run():
    doc = App.openDocument(PATH)
    unchanged_names = ("Body001", "Body002", "Body003", "Body004", "Body005")
    unchanged = {name: doc.getObject(name).Shape.copy() for name in unchanged_names}
    try:
        configure(doc)
        validate(doc)
        for name, old_shape in unchanged.items():
            same_shape(doc.getObject(name).Shape, old_shape, name)
        export_standard(doc)
        script = doc.getObject("StandardSealGenerator")
        if script is None:
            script = doc.addObject("App::TextDocument", "StandardSealGenerator")
        script.Label = "generator (socket_standard_seal.py)"
        with open(__file__, encoding="utf-8") as handle:
            script.Text = handle.read()
        doc.recompute()
        doc.save()
    finally:
        App.closeDocument(doc.Name)

    doc = App.openDocument(PATH)
    try:
        validate(doc)
        for name, old_shape in unchanged.items():
            same_shape(doc.getObject(name).Shape, old_shape, name)
        print("VERIFIED saved standard seal and unchanged washer, cap and musette variant", flush=True)
    finally:
        App.closeDocument(doc.Name)


if __name__ == "__main__":
    run()
