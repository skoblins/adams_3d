#!/usr/bin/env python3
"""Generate the shared PETG clip for the standard and economical chanter reeds."""

import os
import struct
import sys
import traceback

import FreeCAD as App
import Mesh

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = os.path.join(os.getcwd(), "stroik")

sys.path.insert(0, os.path.join(os.path.dirname(HERE), "small-chanter-reed"))
import small_reed

PROJECT = os.path.join(HERE, "stroik.FCStd")
STL = os.path.join(HERE, "chanter-ligature-PETG (Meshed).stl")


def check_reeds(doc):
    p, q = doc.VarSet, doc.VarSet001
    for name in ("d_outer", "leaf_len", "leaf_start_thickness", "leaf_end_thickness"):
        if abs(getattr(p, name).Value - getattr(q, name).Value) > 1e-8:
            raise ValueError(f"Reed variants differ in {name}; one clip cannot be assumed to fit both")
    small_reed.check_ligature(doc, check_stl=False)
    clip = small_reed.valid_solid(doc.PETGLigature)
    original = small_reed.valid_solid(doc.Body)
    tongue = doc.Body002.Shape.copy()
    tongue.translate(App.Vector(0, -0.6 * p.d_outer.Value - tongue.BoundBox.YMax, 0))
    for fraction in (0.1, 0.5, 0.9):
        z = p.leaf_len.Value - p.clip_height.Value * (1 - fraction)
        r = p.d_outer.Value
        lay = -0.6 * r
        thickness = (p.leaf_end_thickness.Value +
                     (p.leaf_start_thickness.Value - p.leaf_end_thickness.Value)
                     * z / p.leaf_len.Value)
        for body in (original, doc.Body007.Shape):
            if (not body.isInside(App.Vector(r - 0.01, 0, z), 1e-7, True)
                    or body.isInside(App.Vector(r + 0.01, 0, z), 1e-7, True)
                    or not body.isInside(App.Vector(0, lay + 0.01, z), 1e-7, True)
                    or body.isInside(App.Vector(0, lay - 0.01, z), 1e-7, True)):
                raise ValueError(f"Reed root geometry is stale or incompatible at z={z}")
        if (not tongue.isInside(App.Vector(0, lay - thickness + 0.01, z), 1e-7, True)
                or tongue.isInside(App.Vector(0, lay - thickness - 0.01, z), 1e-7, True)):
            raise ValueError(f"Tongue geometry is stale or incompatible at z={z}")
    overlap = clip.common(original).Volume
    if overlap > 1e-6:
        raise ValueError(f"Clip intersects the standard reed by {overlap:.8f} mm3")
    if doc.Sketch002.Shape.BoundBox.ZMax >= clip.BoundBox.ZMin:
        raise ValueError("Clip covers the standard reed's air window")
    print(f"Standard reed body interference: {overlap:.8f} mm3")


def check_mesh(doc):
    with open(STL, "rb") as stream:
        stream.seek(80)
        facets = struct.unpack("<I", stream.read(4))[0]
    mesh = Mesh.Mesh(STL)
    clip = doc.PETGLigature.Shape
    if (os.path.getsize(STL) != 84 + 50 * facets or mesh.CountFacets != facets
            or not mesh.isSolid() or abs(mesh.BoundBox.ZMin) > 1e-5
            or abs(mesh.Volume - clip.Volume) / clip.Volume > 0.001):
        raise ValueError("Ligature STL is invalid, stale or not on the bed")


def build(doc):
    if not App.GuiUp:
        raise RuntimeError("Build in the FreeCAD GUI to preserve the document's GUI metadata")
    for name in ("Body", "Body002", "Body007", "Sketch002", "Sketch025"):
        if "Touched" in doc.getObject(name).State:
            raise ValueError(f"{name} needs recomputing before generating the ligature")
    new_opening = "clip_opening" not in doc.VarSet.PropertiesList
    small_reed.ligature_parameters(doc.VarSet)
    if new_opening:
        doc.VarSet.clip_opening = 7.8
    clip = doc.getObject("PETGLigature")
    if clip is None:
        clip = doc.addObject("Part::Feature", "PETGLigature")
    clip.Label = "PETG chanter reed snap ligature"
    clip.Visibility = False
    clip.Shape = small_reed.ligature_shape(doc)
    check_reeds(doc)
    small_reed.ligature_mesh(clip.Shape).write(STL, "STL")
    check_mesh(doc)
    generator = doc.getObject("ChanterLigatureGenerator")
    if generator is None:
        generator = doc.addObject("App::TextDocument", "ChanterLigatureGenerator")
    generator.Label = "generator (chanter_ligature.py)"
    with open(__file__, encoding="utf-8") as stream:
        generator.Text = stream.read()
    clip.Visibility = True
    print("Exported", STL)


def check():
    doc = App.openDocument(PROJECT)
    try:
        check_reeds(doc)
        check_mesh(doc)
        with open(__file__, encoding="utf-8") as stream:
            if doc.ChanterLigatureGenerator.Text != stream.read():
                raise ValueError("Embedded ligature generator is stale")
        print("RESULT: standard and economical chanter ligature checks passed")
    finally:
        App.closeDocument(doc.Name)


if __name__ == "__main__":
    try:
        check()
    except Exception:
        traceback.print_exc()
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(1)
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(0)
