"""Add and export the separate flexible liner for the standard bag socket."""
import math
import os
import struct

import FreeCAD as App
import MeshPart
import Part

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
    ):
        add_parameter(vs, *args)
    vs.setExpression("seal_inner_d", "seal_insert_d - 2 * seal_radial_interference")
    vs.setEditorMode("seal_inner_d", 1)

    doc.Sketch.setExpression(
        "Constraints[17]",
        "VarSet.r_in + VarSet.eps_loose + VarSet.seal_bore_growth",
    )

    seal_group = doc.getObject("StandardSeal")
    if seal_group is None:
        seal_group = doc.addObject("App::DocumentObjectGroup", "StandardSeal")
        seal_group.Label = "Standard socket: separate TPU seal"
        doc.StandardSocket.addObject(seal_group)

    outer = doc.getObject("StandardSealOuter") or doc.addObject("Part::Cylinder", "StandardSealOuter")
    outer.Label = "TPU seal outer profile"
    outer.setExpression("Radius", "VarSet.r_in + VarSet.eps_loose + VarSet.seal_bore_growth")
    outer.setExpression("Height", "VarSet.l_in")
    outer.Placement.Base = App.Vector(0, 0, 0)

    inner = doc.getObject("StandardSealCore") or doc.addObject("Part::Cylinder", "StandardSealCore")
    inner.Label = "TPU seal central free opening"
    inner.setExpression("Radius", "VarSet.seal_inner_d / 2")
    inner.setExpression("Height", "VarSet.l_in - VarSet.seal_bevel")
    inner.setExpression("Placement.Base.z", "VarSet.seal_bevel")

    bottom = doc.getObject("StandardSealBottomBevel") or doc.addObject("Part::Cone", "StandardSealBottomBevel")
    bottom.Label = "TPU seal lower 45-degree entry bevel"
    bottom.setExpression("Radius1", "VarSet.seal_inner_d / 2 + VarSet.seal_bevel")
    bottom.setExpression("Radius2", "VarSet.seal_inner_d / 2")
    bottom.setExpression("Height", "VarSet.seal_bevel")
    bottom.Placement.Base = App.Vector(0, 0, 0)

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
    inner_profile = Part.makeCylinder(liner_r, vs.l_in.Value-bevel,
                                      App.Vector(0, 0, bevel))
    inner_profile = inner_profile.fuse(Part.makeCone(
        liner_r+bevel, liner_r, bevel, App.Vector(0, 0, 0)))
    expected = Part.makeCylinder(bore_r, vs.l_in.Value, App.Vector(0, 0, 0)).cut(inner_profile)
    liner = doc.StandardSealLiner.Shape
    require(liner.cut(expected).Volume + expected.cut(liner).Volume < 1e-6,
            "TPU liner dimensions do not match the receiving bore and spigot.")
    body = doc.Body.Shape
    require(body.common(liner).Volume < 1e-6, "TPU liner overlaps the socket wall.")
    spigot = Part.makeCylinder(vs.seal_insert_d.Value/2, 50, App.Vector(0, 0, 0))
    overlap = liner.common(spigot).Volume
    if vs.seal_radial_interference.Value == 0:
        require(overlap < 1e-6, "The zero-interference seal overlaps the spigot.")
    else:
        require(overlap > 1e-3, "The model does not represent radial TPU compression.")
    require(abs(liner.BoundBox.ZLength-vs.l_in.Value) < 1e-8,
            "TPU liner does not span the full socket length.")
    bad = [obj.Name for obj in doc.Objects if {"Error", "Invalid"} & set(obj.State)]
    require(not bad, "Invalid standard socket objects: "+str(bad))
    print(f"PASS standard socket bore Ø{2*bore_r:g}, full {vs.l_in.Value:g} mm liner, "
          f"free ID Ø{vs.seal_inner_d.Value:g}")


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

    liner_mesh = mesh_and_export(
        doc.StandardSealLiner.Shape, os.path.join(HERE, "socket-bag-seal (Meshed).stl"),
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
