"""Export the printable DA parts, never the reference reeds."""
import math
import os
import struct
import sys

import FreeCAD as App
import Mesh
import MeshPart

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
sys.path.insert(0, HERE)
from burdon_da_build import PARTS, PATH, V, require


def verify_mesh(path, shape):
    with open(path, "rb") as handle:
        handle.seek(80)
        count = struct.unpack("<I", handle.read(4))[0]
    require(os.path.getsize(path) == 84+50*count, "Not a binary STL: "+path)
    mesh = Mesh.Mesh(path)
    require(mesh.CountFacets == count and mesh.isSolid() and not mesh.hasNonManifolds(),
            "Non-closed mesh: "+path)
    require(not mesh.getSelfIntersections(), "Self-intersecting mesh: "+path)
    require(abs(mesh.BoundBox.ZMin) < 1e-5, "Mesh is not on the print bed: "+path)
    error = abs(mesh.Volume-shape.Volume)/shape.Volume
    require(error < 0.002 and abs(mesh.Volume-shape.Volume)/shape.Area <= 0.025,
            f"Mesh volume mismatch ({error:.6f}): "+path)
    require(mesh.BoundBox.XLength <= 250 and mesh.BoundBox.YLength <= 210
            and mesh.BoundBox.ZLength <= 220,
            "Mesh exceeds reference print bed: "+path)
    return mesh


def export_document(doc):
    group = doc.getObject("PrintMeshes") or doc.addObject("App::DocumentObjectGroup", "PrintMeshes")
    for name, label in PARTS.items():
        shape = doc.getObject(name).Shape.copy()
        if name == "BagSeal":
            shape.rotate(V(), V(1, 0, 0), 180)
        box = shape.optimalBoundingBox(False, False)
        shape.translate(V(-box.Center.x, -box.Center.y, -box.ZMin))
        mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.025,
                                      AngularDeflection=math.radians(2), Relative=False)
        path = os.path.join(HERE, label+" (Meshed).stl")
        mesh.write(path, "STL")
        mesh = verify_mesh(path, shape)
        obj = doc.getObject(name+"Mesh") or doc.addObject("Mesh::Feature", name+"Mesh")
        obj.Mesh = mesh
        obj.Label = label+" (Meshed)"
        group.addObject(obj)
        obj.Visibility = False
        print("EXPORTED", label, mesh.CountFacets, flush=True)


def main():
    from burdon_da_check import check_saved
    check_saved(meshes=False)
    doc = App.openDocument(PATH)
    try:
        export_document(doc)
        doc.recompute()
        doc.save()
    finally:
        App.closeDocument(doc.Name)
    check_saved()


if __name__ == "__main__":
    main()
