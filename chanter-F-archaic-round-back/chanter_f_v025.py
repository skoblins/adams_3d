"""Move the thumb hole and enlarge the adjacent front hole."""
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
import chanter_hole_shift
import chanter_label

REFERENCE = os.path.join(HERE, "reference-v0.24.0.FCStd")
REFERENCE_SHA256 = "9014153915464cd1a4ee9caeefb058b4b5fe7d5a20ee4d291c3bd95d3cd58921"
PROJECT = os.path.join(HERE, "chanter-F-archaic-round-back.FCStd")
TITLE = "archaic F"
VERSION = "0.25.0"
number = chanter_hole_shift.number


def build():
    if os.path.exists(PROJECT) and os.environ.get("CHANTER_OVERWRITE") != "1":
        raise FileExistsError("Use build --force to replace the current CAD")
    doc = App.openDocument(REFERENCE)
    try:
        params = doc.VarSet
        params.addProperty("App::PropertyFloat", "socket_hole_7_anchor_pos", "Socket",
                           "Thumb-hole position defining the fixed socket start.")
        params.socket_hole_7_anchor_pos = params.hole_7_pos
        params.setExpression("socket_start_z",
                             "pipe_len * socket_hole_7_anchor_pos + socket_start_offset")
        params.hole_7_pos -= 1.5 / number(params.pipe_len)
        params.hole_6_d = number(params.hole_6_d) + 1.0
        doc.recompute()
        chanter_hole_shift.label(doc, TITLE, VERSION)
        with open(__file__, encoding="utf-8") as source:
            doc.Generator.Text = source.read()
        doc.Generator.Label = "generator (chanter_f_v025.py)"
        with open(chanter_hole_shift.__file__, encoding="utf-8") as source:
            doc.HoleShiftLibrary.Text = source.read()
        doc.recompute()
        chanter_label.check_label(doc, TITLE, VERSION)
        if any({"Invalid", "Error"} & set(obj.State) for obj in doc.Objects):
            raise RuntimeError("A document object failed to recompute")
        doc.saveAs(PROJECT)
        print(f"saved {PROJECT}")
    finally:
        App.closeDocument(doc.Name)


def check():
    old = App.openDocument(REFERENCE)
    doc = App.openDocument(PROJECT)
    try:
        chanter_label.check_label(doc, TITLE, VERSION)
        if any({"Invalid", "Error"} & set(obj.State) for obj in doc.Objects):
            raise ValueError("A document object failed to recompute")
        a, b = old.VarSet, doc.VarSet
        if abs(number(a.pipe_len) - number(b.pipe_len)) > 1e-8:
            raise ValueError("Bore length changed")
        for i in range(8):
            shift = (number(b.pipe_len) * number(getattr(b, f"hole_{i}_pos"))
                     - number(a.pipe_len) * number(getattr(a, f"hole_{i}_pos")))
            diameter = number(getattr(b, f"hole_{i}_d")) - number(getattr(a, f"hole_{i}_d"))
            if abs(shift - (-1.5 if i == 7 else 0)) > 1e-7:
                raise ValueError(f"Hole {i} moved {shift:.6f} mm")
            if abs(diameter - (1 if i == 6 else 0)) > 1e-8:
                raise ValueError(f"Hole {i} diameter changed by {diameter:.6f} mm")
            if abs(number(getattr(a, f"hole_{i}_angle"))
                   - number(getattr(b, f"hole_{i}_angle"))) > 1e-8:
                raise ValueError(f"Hole {i} angle changed")
            print(f"CAD hole {i}: shift {shift:+.3f} mm, diameter change {diameter:+.3f} mm")
        if abs(number(b.hole_6_d) - 7) > 1e-8 or abs(number(doc.Hole6.Radius) * 2 - 7) > 1e-8:
            raise ValueError("Front hole 1 is not 7 mm")
        if abs(doc.Relief7.Placement.Base.z - number(b.pipe_len) * number(b.hole_7_pos)) > 1e-7:
            raise ValueError("Thumb-hole countersink did not follow the hole")
        for i, y, expected in ((6, -6, 7), (7, 6, 6)):
            z = number(b.pipe_len) * number(getattr(b, f"hole_{i}_pos"))
            halves = []
            for sign in (-1, 1):
                low, high = 0.0, 5.0
                if (doc.ChanterUnlabelled.Shape.isInside(App.Vector(0, y, z), 1e-8, True)
                        or not doc.ChanterUnlabelled.Shape.isInside(
                            App.Vector(0, y, z + sign * high), 1e-8, True)):
                    raise ValueError(f"Hole {i} is not open through the wall")
                for _ in range(30):
                    mid = (low + high) / 2
                    if doc.ChanterUnlabelled.Shape.isInside(
                            App.Vector(0, y, z + sign * mid), 1e-8, True):
                        high = mid
                    else:
                        low = mid
                halves.append((low + high) / 2)
            measured = sum(halves)
            if abs(measured - expected) > 0.01:
                raise ValueError(f"Hole {i} measured {measured:.3f} mm, expected {expected}")
            print(f"CAD hole {i}: measured diameter {measured:.3f} mm")
        for name in ("Bores", "TuningHole", "TuningHoleBack", "ReedEntryBevel",
                     "ThumbRoundTool", "RoundBody", "Horn", "CollarFiller"):
            chanter_hole_shift.same_shape(old.getObject(name).Shape, doc.getObject(name).Shape, name)
        cutters = [model.getObject(name).Shape for model in (old, doc)
                   for name in ("Hole6", "Hole7", "Relief7")]
        allowed = cutters[0].multiFuse(cutters[1:])
        before, after = old.ChanterUnlabelled.Shape, doc.ChanterUnlabelled.Shape
        changes = (before.cut(after), after.cut(before))
        if min(change.Volume for change in changes) < 0.1:
            raise ValueError("Expected material removal and addition at the adjusted holes")
        outside = sum(shape.cut(allowed).Volume for shape in changes)
        if outside > 0.01:
            raise ValueError(f"Geometry changed outside the adjusted holes: {outside:.6f} mm3")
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
        with open(__file__, encoding="utf-8") as source:
            if doc.Generator.Text != source.read():
                raise ValueError("Embedded generator differs from source")
        with open(chanter_hole_shift.__file__, encoding="utf-8") as source:
            if doc.HoleShiftLibrary.Text != source.read():
                raise ValueError("Embedded hole-shift library differs from source")
        print(f"RESULT: requested hole changes verified; outside difference {outside:.8f} mm3")
    finally:
        App.closeDocument(doc.Name)
        App.closeDocument(old.Name)


if __name__ == "__main__":
    try:
        chanter_hole_shift.verify_reference(REFERENCE, REFERENCE_SHA256)
        {"build": build, "check": check}[os.environ["CHANTER_V025_ACTION"]]()
    except Exception:
        traceback.print_exc()
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(1)
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(0)
