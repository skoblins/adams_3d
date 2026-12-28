"""Move the C' and A-sharp holes of the F chanter."""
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

REFERENCE = os.path.join(HERE, "reference-v0.25.0.FCStd")
REFERENCE_SHA256 = "045efa89a60283b8e4e05361c57c7058eaec491be3d0b28a00d0edebb91083f2"
PROJECT = os.path.join(HERE, "chanter-F-archaic-round-back.FCStd")
TITLE = "archaic F"
VERSION = "0.26.0"
SHIFTS = {5: -1.5, 6: 1.5}
number = chanter_hole_shift.number


def build():
    if os.path.exists(PROJECT) and os.environ.get("CHANTER_OVERWRITE") != "1":
        raise FileExistsError("Use build --force to replace the current CAD")
    doc = App.openDocument(REFERENCE)
    try:
        for index, shift in SHIFTS.items():
            name = f"hole_{index}_pos"
            setattr(doc.VarSet, name, getattr(doc.VarSet, name) + shift / number(doc.VarSet.pipe_len))
        doc.recompute()
        chanter_hole_shift.label(doc, TITLE, VERSION)
        with open(__file__, encoding="utf-8") as source:
            doc.Generator.Text = source.read()
        doc.Generator.Label = "generator (chanter_f_v026.py)"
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
            delta = (number(b.pipe_len) * number(getattr(b, f"hole_{i}_pos"))
                     - number(a.pipe_len) * number(getattr(a, f"hole_{i}_pos")))
            if abs(delta - SHIFTS.get(i, 0.0)) > 1e-7:
                raise ValueError(f"Hole {i} moved {delta:.6f} mm")
            for suffix in ("d", "angle"):
                if abs(number(getattr(a, f"hole_{i}_{suffix}"))
                       - number(getattr(b, f"hole_{i}_{suffix}"))) > 1e-8:
                    raise ValueError(f"Hole {i} {suffix} changed")
            print(f"CAD hole {i}: {delta:+.3f} mm")
        for name in ("Bores", "TuningHole", "TuningHoleBack", "ReedEntryBevel",
                     "ThumbRoundTool", "RoundBody", "Horn", "CollarFiller"):
            chanter_hole_shift.same_shape(old.getObject(name).Shape, doc.getObject(name).Shape, name)
        cutters = [model.getObject(f"Hole{i}").Shape for model in (old, doc) for i in SHIFTS]
        allowed = cutters[0].multiFuse(cutters[1:])
        before, after = old.ChanterUnlabelled.Shape, doc.ChanterUnlabelled.Shape
        changes = (before.cut(after), after.cut(before))
        if min(change.Volume for change in changes) < 0.1:
            raise ValueError("Expected material removal and addition at both moved holes")
        outside = sum(shape.cut(allowed).Volume for shape in changes)
        if outside > 0.01:
            raise ValueError(f"Geometry changed outside the moved holes: {outside:.6f} mm3")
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
        print(f"RESULT: requested hole shifts verified; outside difference {outside:.8f} mm3")
    finally:
        App.closeDocument(doc.Name)
        App.closeDocument(old.Name)


if __name__ == "__main__":
    try:
        chanter_hole_shift.verify_reference(REFERENCE, REFERENCE_SHA256)
        {"build": build, "check": check}[os.environ["CHANTER_V026_ACTION"]]()
    except Exception:
        traceback.print_exc()
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(1)
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(0)
