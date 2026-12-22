"""Build and check the v0.22.0 hole positions from the preserved v0.17.0 CAD."""
import hashlib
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

REFERENCE = os.path.join(HERE, "reference-v0.17.0.FCStd")
REFERENCE_SHA256 = "7f93cde418932e94c4c290e9008017f85b81131eebfd7b5dfdcd4ec3fdec2c49"
PROJECT = os.path.join(HERE, "chanter-F-archaic-round-back.FCStd")
VERSION = "0.22.0"
SHIFTS = {2: 0.5, 6: -0.5}


def verify_reference():
    with open(REFERENCE, "rb") as stream:
        digest = hashlib.sha256(stream.read()).hexdigest()
    if digest != REFERENCE_SHA256:
        raise ValueError(f"v0.17.0 reference changed: {digest}")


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
        length = doc.VarSet.pipe_len.Value
        for index, shift in SHIFTS.items():
            prop = f"hole_{index}_pos"
            setattr(doc.VarSet, prop, getattr(doc.VarSet, prop) + shift / length)
        update_label(doc)
        doc.Generator.Label = "generator (chanter_f_v022.py)"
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
            if abs(delta - SHIFTS.get(i, 0.0)) > 1e-6:
                raise ValueError(f"Hole {i} moved {delta} mm")
            for suffix in ("d", "angle"):
                if abs(getattr(a, f"hole_{i}_{suffix}").Value - getattr(b, f"hole_{i}_{suffix}").Value) > 1e-8:
                    raise ValueError(f"Hole {i} {suffix} changed")
            print(f"CAD hole {i}: {delta:+.3f} mm")
        for name in ("TuningHole", "TuningHoleBack", "ReedEntryBevel"):
            before, after = old.getObject(name), doc.getObject(name)
            if before is None or after is None:
                raise ValueError(f"{name} missing")
            if before.Shape.cut(after.Shape).Volume + after.Shape.cut(before.Shape).Volume > 0.001:
                raise ValueError(f"{name} changed")
        tools = [model.getObject(name).Shape for model in (old, doc)
                 for name in ("Hole2", "Hole6", "Undercut2", "UndercutLeadIn2")]
        allowed = tools[0].multiFuse(tools[1:])
        before, after = old.ChanterUnlabelled.Shape, doc.ChanterUnlabelled.Shape
        for change in (before.cut(after), after.cut(before)):
            if change.cut(allowed).Volume > 0.01:
                raise ValueError("Geometry changed outside the shifted hole cutters")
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
        print("RESULT: exact requested hole shifts and unchanged surrounding geometry verified")
    finally:
        App.closeDocument(doc.Name)
        App.closeDocument(old.Name)


if __name__ == "__main__":
    try:
        {"build": build, "check": check}[os.environ["CHANTER_V022_ACTION"]]()
    except Exception:
        traceback.print_exc()
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(1)
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(0)
