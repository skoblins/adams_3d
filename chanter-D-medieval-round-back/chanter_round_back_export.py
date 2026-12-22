"""Export the Print layout of chanter-D-medieval-round-back.FCStd as binary STL files.

Each link in the `Print` and `PrintWhole` groups is written as "<label> (Meshed).stl" next to this script, already in
print orientation. When the document is open in the FreeCAD GUI, the open (possibly edited)
document is exported; otherwise the saved file is loaded.
"""
import math
import os
import sys

import FreeCAD as App
import Mesh
import MeshPart
import Part

try:
    _SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:
    _SCRIPT_DIR = os.getcwd()

sys.path.insert(0, os.path.join(_SCRIPT_DIR, "..", "libraries"))
from chanter_label import check_existing_label

FCSTD = os.path.join(_SCRIPT_DIR, "chanter-D-medieval-round-back.FCStd")
LINEAR_DEFLECTION = 0.025              # mm
ANGULAR_DEFLECTION = math.radians(2)   # rad


def open_doc():
    for doc in App.listDocuments().values():
        if os.path.basename(doc.FileName or "") == os.path.basename(FCSTD):
            return doc, False
    return App.openDocument(FCSTD), True


def export(doc, out_dir):
    doc.recompute()
    check_existing_label(doc)
    paths = []
    links = [lk for name in ("Print", "PrintWhole") if doc.getObject(name) for lk in doc.getObject(name).Group]
    for lk in links:
        shape = Part.getShape(lk)
        if not shape.isValid() or len(shape.Solids) != 1:
            raise RuntimeError(f"{lk.Label}: invalid shape (solids={len(shape.Solids)})")
        mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=LINEAR_DEFLECTION,
                                      AngularDeflection=ANGULAR_DEFLECTION, Relative=False)
        if not mesh.isSolid():
            raise RuntimeError(f"{lk.Label}: mesh is not a closed solid")
        path = os.path.join(out_dir, f"{lk.Label} (Meshed).stl")
        mesh.write(path, "STL")
        bb = mesh.BoundBox
        print(f"{os.path.basename(path)}: {mesh.CountFacets} facets, solid={mesh.isSolid()}, "
              f"{bb.XLength:.1f} x {bb.YLength:.1f} x {bb.ZLength:.1f} mm, z from {bb.ZMin:.2f}")
        paths.append(path)
    if not any(lk.Label == "chanter-whole" for lk in links):
        raise RuntimeError("whole-chanter STL was not exported")
    return paths


def main():
    doc, opened = open_doc()
    try:
        export(doc, os.path.dirname(doc.FileName))
    finally:
        if opened:
            App.closeDocument(doc.Name)


try:
    main()
except Exception as e:
    if App.GuiUp:
        raise
    print(f"EXPORT FAILED: {type(e).__name__}: {e}", file=sys.stderr, flush=True)
    os._exit(1)
