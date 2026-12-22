#!/usr/bin/env python3
"""Build a sibling F chanter with selected holes drilled 45 degrees toward the reed."""

import hashlib
import math
import os
import sys
import traceback

import FreeCAD as App
import MeshPart
import Part

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = os.getcwd()

sys.path.insert(0, os.path.join(HERE, "..", "libraries"))
import chanter_label

REFERENCE = os.path.join(HERE, "reference-F-v0.16.0.FCStd")
REFERENCE_SHA256 = "61c9bb6b7beb98079cfef41a7ea72ccfa5121c1fe7673c50e5fc768bc23fa67c"
PROJECT = os.path.join(HERE, "chanter-F-archaic-round-back-45deg-holes.FCStd")
TITLE = "archaic F 45deg"
VERSION = "0.0.0"
ANGLED_HOLES = (2, 3, 4, 5, 6)
DRILL_ANGLE = 45.0
STRAIGHT_TOP_HOLES = (0, 6, 7)
STRAIGHT_CAD_HOLES = tuple(7 - index for index in STRAIGHT_TOP_HOLES)
V = App.Vector


def verify_reference():
    with open(REFERENCE, "rb") as stream:
        digest = hashlib.sha256(stream.read()).hexdigest()
    if digest != REFERENCE_SHA256:
        raise ValueError(f"F v0.16.0 reference fingerprint changed: {digest}")


def update_label(doc):
    import Draft

    text = f"{TITLE}, v{VERSION}"
    letters = Draft.make_shapestring(String=text, FontFile=chanter_label.FONT,
                                     Size=chanter_label.SIZE, Tracking=0)
    doc.recompute()
    if letters.Shape.isNull() or not letters.Shape.Faces:
        raise ValueError(f"Could not create label {text!r}")
    template = doc.LabelTemplate0
    template.Shape = chanter_label.polygonal_letters(letters.Shape)
    template.Text = text
    box = template.Shape.BoundBox
    template.Center = (box.YMin + box.YMax) / 2
    doc.removeObject(letters.Name)
    doc.LabelFaces.Version = VERSION
    chanter_label.select_label(doc, TITLE, VERSION)


def angle_hole(hole, index):
    hole.setExpression(
        "Placement",
        f"placement(vector(0 mm; 0 mm; VarSet.pipe_len * VarSet.hole_{index}_pos); "
        f"rotation(VarSet.hole_{index}_angle; 0; 90) * rotation(0; 0; {DRILL_ANGLE}))",
    )


def number(value):
    return float(getattr(value, "Value", value))


def close_value(a, b, tol=1e-8):
    return abs(number(a) - number(b)) <= tol


def check_document(doc, reference):
    chanter_label.check_label(doc, TITLE, VERSION)
    with open(__file__, encoding="utf-8") as source:
        if doc.Generator.Text != source.read():
            raise ValueError("Embedded generator differs from source")
    bad = [obj.Name for obj in doc.Objects if {"Invalid", "Error"} & set(obj.State)]
    if bad:
        raise ValueError(f"Objects failed to recompute: {bad}")

    for prop in ("pipe_len", "pipe_in_d", "thickness_bottom", "thickness_top", "back_plane"):
        if not close_value(getattr(doc.VarSet, prop), getattr(reference.VarSet, prop)):
            raise ValueError(f"{prop} differs from the v0.16.0 reference")

    for name in ("Chanter", "Horn", "CollarFiller"):
        shape = doc.getObject(name).Shape
        if not shape.isValid() or len(shape.Solids) != 1:
            raise ValueError(f"{name} must be a valid single solid")

    for index in range(8):
        for suffix in ("pos", "d", "angle"):
            prop = f"hole_{index}_{suffix}"
            if not close_value(getattr(doc.VarSet, prop), getattr(reference.VarSet, prop)):
                raise ValueError(f"{prop} differs from the v0.16.0 reference")
        hole = doc.getObject(f"Hole{index}")
        old_hole = reference.getObject(f"Hole{index}")
        if (not close_value(hole.Radius, old_hole.Radius)
                or not close_value(hole.Height, old_hole.Height)
                or (hole.Placement.Base - old_hole.Placement.Base).Length > 1e-8):
            raise ValueError(f"Hole{index}: size or bore-axis station differs from v0.16.0")
        if index in ANGLED_HOLES:
            azimuth = math.radians(number(getattr(doc.VarSet, f"hole_{index}_angle")))
            radial = V(math.sin(azimuth), -math.cos(azimuth), 0)
            axis = hole.Placement.Rotation.multVec(V(0, 0, 1))
            if (abs(axis.dot(radial) - math.cos(math.radians(DRILL_ANGLE))) > 1e-8
                    or abs(axis.z + math.sin(math.radians(DRILL_ANGLE))) > 1e-8):
                raise ValueError(f"Hole{index} must be drilled 45 degrees inward toward the reed")
        elif hole.Placement != old_hole.Placement:
            raise ValueError(f"Hole{index} must remain straight")

    for name in ("TuningHole", "TuningHoleBack"):
        current, old = doc.getObject(name), reference.getObject(name)
        if (not close_value(current.Radius, old.Radius)
                or not close_value(current.Height, old.Height)
                or current.Placement != old.Placement):
            raise ValueError(f"{name} differs from v0.16.0")

    group_names = {obj.Name for obj in doc.Holes.Shapes}
    expected_names = {
        *(f"Hole{i}" for i in range(8)),
        "TuningHole", "TuningHoleBack",
    }
    if group_names != expected_names:
        raise ValueError(f"Unexpected hole cutters: {sorted(group_names)}")

    if any(doc.getObject(f"Undercut{i}") for i in range(8)):
        raise ValueError("The sibling must use angled bores, not undercut cutters")
    if any(doc.getObject(f"Hole{i}").Placement != reference.getObject(f"Hole{i}").Placement
           for i in STRAIGHT_CAD_HOLES):
        raise ValueError("Top-down holes 0, 6 and 7 must remain straight")
    if doc.getObject("Relief7") is not None:
        raise ValueError("Top-down hole 0 must not retain the back countersink")

    changed_tools = [reference.getObject(f"Hole{i}").Shape for i in ANGLED_HOLES]
    changed_tools.extend(doc.getObject(f"Hole{i}").Shape for i in ANGLED_HOLES)
    changed_tools.extend((reference.UndercutLeadIn2.Shape, reference.Undercut2.Shape,
                          reference.Relief7.Shape))
    allowed_change = changed_tools[0].multiFuse(changed_tools[1:])
    removed = reference.ChanterUnlabelled.Shape.cut(doc.ChanterUnlabelled.Shape)
    restored = doc.ChanterUnlabelled.Shape.cut(reference.ChanterUnlabelled.Shape)
    outside = removed.cut(allowed_change).Volume + restored.cut(allowed_change).Volume
    if outside > 0.02:
        raise ValueError(f"Geometry changed outside the angled holes and straight hole 0: {outside:.5f} mm3")

    for link in doc.Print.Group:
        shape = Part.getShape(link)
        box = shape.optimalBoundingBox(False, False)
        if (not shape.isValid() or len(shape.Solids) != 1 or abs(box.ZMin) > 0.001
                or box.XLength > 250 or box.YLength > 210 or box.ZLength > 220):
            raise ValueError(f"{link.Label}: invalid print layout")


def build():
    verify_reference()
    if os.path.exists(PROJECT) and os.environ.get("CHANTER_45DEG_FORCE") != "1":
        raise FileExistsError(f"{PROJECT} exists; use build --force")
    doc = App.openDocument(REFERENCE)
    try:
        doc.Label = "chanter-F-archaic-round-back-45deg-holes"
        doc.Comment = "45-degree inward-drilled sibling of F v0.16.0; generated by chanter_45deg_build.py."

        removed_names = ("Relief7", "UndercutLeadIn2", "Undercut2")
        removed_objects = [doc.getObject(name) for name in removed_names]
        if any(obj is None or obj not in doc.Holes.Shapes for obj in removed_objects):
            raise ValueError(f"Expected reference cutters {removed_names}")
        cutters = [obj for obj in doc.Holes.Shapes if obj not in removed_objects]
        doc.Holes.Shapes = cutters
        for obj in removed_objects:
            doc.removeObject(obj.Name)
        for index in ANGLED_HOLES:
            angle_hole(doc.getObject(f"Hole{index}"), index)

        update_label(doc)
        doc.Generator.Label = "generator (chanter_45deg_build.py)"
        with open(__file__, encoding="utf-8") as source:
            doc.Generator.Text = source.read()
        doc.recompute()
        chanter_label.check_label(doc, TITLE, VERSION)
        bad = [obj.Name for obj in doc.Objects if {"Invalid", "Error"} & set(obj.State)]
        if bad:
            raise ValueError(f"Objects failed to recompute: {bad}")
        doc.saveAs(PROJECT)
        print(f"saved {PROJECT}")
    finally:
        App.closeDocument(doc.Name)


def check():
    verify_reference()
    reference = App.openDocument(REFERENCE)
    doc = App.openDocument(PROJECT)
    try:
        check_document(doc, reference)
        print("Five holes drilled 45 degrees inward toward the reed; top-down holes 0, 6 and 7 are straight.")
        print("All other design geometry matches F v0.16.0.")
        print("RESULT: all angled-hole geometry and print checks passed")
    finally:
        App.closeDocument(doc.Name)
        App.closeDocument(reference.Name)


def export():
    verify_reference()
    doc = App.openDocument(PROJECT)
    reference = App.openDocument(REFERENCE)
    try:
        doc.recompute()
        check_document(doc, reference)
        for link in doc.Print.Group:
            shape = Part.getShape(link)
            mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.025,
                                          AngularDeflection=math.radians(2), Relative=False)
            if not mesh.isSolid():
                raise ValueError(f"{link.Label}: mesh is not a closed solid")
            path = os.path.join(HERE, f"{link.Label} (Meshed).stl")
            mesh.write(path, "STL")
            print(f"{os.path.basename(path)}: {mesh.CountFacets} facets, solid=True")
    finally:
        App.closeDocument(doc.Name)
        App.closeDocument(reference.Name)


if __name__ == "__main__":
    try:
        {"build": build, "check": check, "export": export}[os.environ["CHANTER_45DEG_ACTION"]]()
    except Exception:
        traceback.print_exc()
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(1)
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(0)
