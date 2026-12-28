"""Round the thumb-contact area of the preserved v0.22.0 chanter."""
import hashlib
import math
import os
import sys
import traceback

import FreeCAD as App
import Part

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = os.getcwd()
sys.path.insert(0, os.path.join(HERE, "..", "libraries"))
import chanter_label

REFERENCE = os.path.join(HERE, "reference-v0.22.0.FCStd")
REFERENCE_SHA256 = "042be0ad05dce38ce042592df7aa9fb3088c356c8857cabe9f8b146b84a28645"
PROJECT = os.path.join(HERE, "chanter-F-archaic-round-back.FCStd")
VERSION = "0.23.0"
RADIUS = 10.0
HALF_WIDTH = 8.5
TRANSITION = 12.0


def verify_reference():
    with open(REFERENCE, "rb") as stream:
        digest = hashlib.sha256(stream.read()).hexdigest()
    if digest != REFERENCE_SHA256:
        raise ValueError(f"v0.22.0 reference changed: {digest}")


def add_thumb_rounding(doc):
    vector = App.Vector
    sag = RADIUS - math.sqrt(RADIUS * RADIUS - HALF_WIDTH * HALF_WIDTH)
    sections = []
    for i in range(18):
        start = i < 9
        step = i if start else i - 9
        t = step / 8 if start else 1 - step / 8
        t = max(0.00001, t * t * (3 - 2 * t))
        y = 0.001 - sag * t
        outer_y = y - 4.5 * t
        left, right = vector(-HALF_WIDTH, y, 0), vector(HALF_WIDTH, y, 0)
        arc = Part.Arc(left, vector(0, 0.001, 0), right).toShape()
        points = [right, vector(12, outer_y, 0), vector(12, 6, 0),
                  vector(-12, 6, 0), vector(-12, outer_y, 0), left]
        edges = [arc] + [Part.makeLine(a, b) for a, b in zip(points, points[1:])]
        section = doc.addObject("Part::Feature", f"ThumbSection{i:02d}")
        section.Shape = Part.Wire(edges)
        section.setExpression("Placement.Base.y", "VarSet.back_plane")
        hole = 2 if start else 4
        offset = -TRANSITION + TRANSITION * step / 8 if start else TRANSITION * step / 8
        section.setExpression("Placement.Base.z",
                              f"VarSet.pipe_len * VarSet.hole_{hole}_pos + ({offset} mm)")
        sections.append(section)
    tool = doc.addObject("Part::Loft", "ThumbRoundTool")
    tool.Sections, tool.Solid, tool.Ruled = sections, True, True
    doc.recompute()
    if not tool.Shape.isValid() or len(tool.Shape.Solids) != 1:
        raise RuntimeError("Thumb rounding tool is not a valid solid")
    outer = doc.addObject("Part::Cut", "ThumbRoundedOuter")
    outer.Base, outer.Tool, outer.Refine = doc.ChanterClipped, tool, True
    doc.ChanterUnlabelled.Base = outer
    doc.recompute()


def update_label(doc):
    import Draft
    text = f"archaic F, v{VERSION}"
    letters = Draft.make_shapestring(String=text, FontFile=chanter_label.FONT,
                                     Size=chanter_label.SIZE, Tracking=0)
    doc.recompute()
    if letters.Shape.isNull() or not letters.Shape.Faces:
        raise ValueError(f"Could not create {text!r}")
    template = doc.LabelTemplate0
    template.Shape = chanter_label.polygonal_letters(letters.Shape)
    template.Text = text
    box = template.Shape.BoundBox
    template.Center = (box.YMin + box.YMax) / 2
    doc.removeObject(letters.Name)
    doc.LabelFaces.Version = VERSION
    chanter_label.select_label(doc, "archaic F", VERSION)


def build():
    verify_reference()
    if os.path.exists(PROJECT) and os.environ.get("CHANTER_OVERWRITE") != "1":
        raise FileExistsError("Use build --force to replace the current CAD")
    doc = App.openDocument(REFERENCE)
    try:
        add_thumb_rounding(doc)
        update_label(doc)
        doc.Generator.Label = "generator (chanter_f_v023.py)"
        with open(__file__, encoding="utf-8") as source:
            doc.Generator.Text = source.read()
        doc.recompute()
        chanter_label.check_label(doc, "archaic F", VERSION)
        if any({"Invalid", "Error"} & set(obj.State) for obj in doc.Objects):
            raise RuntimeError("A document object failed to recompute")
        doc.saveAs(PROJECT)
        print(f"saved {PROJECT}")
    finally:
        App.closeDocument(doc.Name)


def check():
    verify_reference()
    old = App.openDocument(REFERENCE)
    doc = App.openDocument(PROJECT)
    try:
        chanter_label.check_label(doc, "archaic F", VERSION)
        with open(__file__, encoding="utf-8") as source:
            if source.read() != doc.Generator.Text:
                raise ValueError("Embedded generator differs from source")
        if any({"Invalid", "Error"} & set(obj.State) for obj in doc.Objects):
            raise ValueError("A document object failed to recompute")
        a, b = old.VarSet, doc.VarSet
        if abs(a.pipe_len.Value - b.pipe_len.Value) > 1e-8:
            raise ValueError("Bore length changed")
        for i in range(8):
            delta = b.pipe_len.Value * getattr(b, f"hole_{i}_pos") - a.pipe_len.Value * getattr(a, f"hole_{i}_pos")
            if abs(delta) > 1e-6:
                raise ValueError(f"Hole {i} moved {delta} mm")
            for suffix in ("d", "angle"):
                if abs(getattr(a, f"hole_{i}_{suffix}").Value - getattr(b, f"hole_{i}_{suffix}").Value) > 1e-8:
                    raise ValueError(f"Hole {i} {suffix} changed")
            print(f"CAD hole {i}: {delta:+.3f} mm")
        for name in ("Bores", "Holes", "TuningHole", "TuningHoleBack", "ReedEntryBevel"):
            before, after = old.getObject(name), doc.getObject(name)
            if before is None or after is None:
                raise ValueError(f"{name} missing")
            if before.Shape.cut(after.Shape).Volume + after.Shape.cut(before.Shape).Volume > 0.001:
                raise ValueError(f"{name} changed")
        before, after = old.ChanterUnlabelled.Shape, doc.ChanterUnlabelled.Shape
        tool = doc.ThumbRoundTool.Shape
        removed = before.cut(after)
        if removed.Volume < 100 or removed.cut(tool).Volume > 0.01 or after.cut(before).Volume > 0.01:
            raise ValueError("Unexpected change outside the thumb rounding")
        for name in ("Bores", "Holes", "Undercut2", "UndercutLeadIn2"):
            if tool.common(doc.getObject(name).Shape).Volume > 0.001:
                raise ValueError(f"Thumb rounding intersects {name}")
        z0 = b.pipe_len.Value * b.hole_2_pos
        z1 = b.pipe_len.Value * b.hole_4_pos
        clearance = Part.makeCylinder(9.0, z1 - z0 + 2 * TRANSITION,
                                      App.Vector(0, 0, z0 - TRANSITION))
        if tool.common(clearance).Volume > 0.001:
            raise ValueError("Thumb rounding leaves less than 5 mm of bore wall")
        box = removed.optimalBoundingBox(False, False)
        if box.ZMin < z0 - TRANSITION - 0.001 or box.ZMax > z1 + TRANSITION + 0.001:
            raise ValueError("Thumb rounding extends beyond its transitions")
        for z in (z0 + 1, (z0 + z1) / 2, z1 - 1):
            for x in (-7, -5, -3, -1, 1, 3, 5, 7):
                line = Part.makeLine(App.Vector(x, 4.1, z), App.Vector(x, 12, z))
                vertices = after.section(line).Vertexes
                expected = b.back_plane.Value + 0.001 - RADIUS + math.sqrt(RADIUS ** 2 - x ** 2)
                if not vertices or abs(max(v.Point.y for v in vertices) - expected) > 0.02:
                    raise ValueError(f"Rear is not circular at x={x}, z={z}")
        print(f"Thumb rounding: radius {RADIUS:.1f} mm, z {z0:.2f}..{z1:.2f} mm, "
              f"{TRANSITION:.0f} mm transitions; removed {removed.Volume:.1f} mm3")
        for name in ("Chanter", "Horn", "CollarFiller"):
            shape = doc.getObject(name).Shape
            if not shape.isValid() or len(shape.Solids) != 1:
                raise ValueError(f"{name} is not a valid single solid")
        for link in doc.Print.Group:
            shape = Part.getShape(link)
            box = shape.optimalBoundingBox(False, False)
            if (not shape.isValid() or len(shape.Solids) != 1 or abs(box.ZMin) > 0.001
                    or box.XLength > 250 or box.YLength > 210 or box.ZLength > 220):
                raise ValueError(f"Invalid print layout: {link.Label}")
        print("RESULT: rounded thumb area and unchanged acoustic geometry verified")
    finally:
        App.closeDocument(doc.Name)
        App.closeDocument(old.Name)


if __name__ == "__main__":
    try:
        {"build": build, "check": check}[os.environ["CHANTER_V023_ACTION"]]()
    except Exception:
        traceback.print_exc()
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(1)
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(0)
