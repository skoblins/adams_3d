"""Move the F chanters' G-sharp and F holes without moving their rounded grip."""
import hashlib
import math
import os
import sys
import traceback

import FreeCAD as App
import MeshPart
import Part

import chanter_label


def number(value):
    return float(getattr(value, "Value", value))


def same_shape(a, b, name, tolerance=0.001):
    difference = a.cut(b).Volume + b.cut(a).Volume
    if difference > tolerance:
        raise ValueError(f"{name} changed by {difference:.6f} mm3")


def verify_reference(path, fingerprint):
    with open(path, "rb") as source:
        digest = hashlib.sha256(source.read()).hexdigest()
    if digest != fingerprint:
        raise ValueError(f"Reference fingerprint changed: {digest}")


def label(doc, title, version):
    import Draft
    text = f"{title}, v{version}"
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
    doc.LabelFaces.Version = version
    chanter_label.select_label(doc, title, version)


def validate(doc, reference, title, version, entry):
    chanter_label.check_label(doc, title, version)
    for obj in doc.Objects:
        if {"Invalid", "Error"} & set(obj.State):
            raise ValueError(f"{obj.Name} failed to recompute")
    a, b = reference.VarSet, doc.VarSet
    if abs(number(a.pipe_len)-number(b.pipe_len)) > 1e-8:
        raise ValueError("Bore length changed")
    for i in range(8):
        if reference.getObject(f"Hole{i}") is None:
            if doc.getObject(f"Hole{i}") is not None:
                raise ValueError(f"Hole {i} unexpectedly exists")
            continue
        delta = (number(b.pipe_len)*number(getattr(b, f"hole_{i}_pos"))
                 - number(a.pipe_len)*number(getattr(a, f"hole_{i}_pos")))
        if abs(delta-(1.0 if i in (2, 4) else 0.0)) > 1e-7:
            raise ValueError(f"Hole {i} moved {delta:.6f} mm")
        for suffix in ("d", "angle"):
            if abs(number(getattr(a, f"hole_{i}_{suffix}"))
                   - number(getattr(b, f"hole_{i}_{suffix}"))) > 1e-8:
                raise ValueError(f"Hole {i} {suffix} changed")
        print(f"CAD hole {i}: {delta:+.3f} mm")
    for name in ("Bores", "TuningHole", "TuningHoleBack", "ReedEntryBevel",
                 "ThumbRoundTool", "Horn", "CollarFiller"):
        same_shape(reference.getObject(name).Shape, doc.getObject(name).Shape, name)
    cutters = [document.getObject(name).Shape for document in (reference, doc)
               for name in ("Hole2", "Hole4", "Undercut2", "UndercutLeadIn2")]
    allowed = cutters[0].multiFuse(cutters[1:])
    before, after = reference.ChanterUnlabelled.Shape, doc.ChanterUnlabelled.Shape
    changes = (before.cut(after), after.cut(before))
    if min(change.Volume for change in changes) < 0.1:
        raise ValueError("Expected material removal and addition at the shifted holes")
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
    with open(entry, encoding="utf-8") as source:
        if doc.Generator.Text != source.read():
            raise ValueError("Embedded generator differs from source")
    with open(__file__, encoding="utf-8") as source:
        if doc.HoleShiftLibrary.Text != source.read():
            raise ValueError("Embedded hole-shift library differs from source")
    print(f"RESULT: both holes shifted 1 mm; other geometry unchanged "
          f"(outside difference {outside:.8f} mm3)")


def build(reference_path, project, title, version, entry, force):
    if os.path.exists(project) and not force:
        raise FileExistsError("Use build --force to replace the current CAD")
    doc = App.openDocument(reference_path)
    try:
        for i in (2, 4):
            name = f"thumb_anchor_{i}_pos"
            doc.VarSet.addProperty("App::PropertyFloat", name, "Thumb grip")
            setattr(doc.VarSet, name, getattr(doc.VarSet, f"hole_{i}_pos"))
        for index in range(18):
            section = doc.getObject(f"ThumbSection{index:02d}")
            expressions = dict(section.ExpressionEngine)
            expression = expressions[".Placement.Base.z"]
            hole = 2 if index < 9 else 4
            token = f"VarSet.hole_{hole}_pos"
            if token not in expression:
                raise ValueError(f"Unexpected thumb section expression: {expression}")
            section.setExpression("Placement.Base.z", expression.replace(token, f"VarSet.thumb_anchor_{hole}_pos"))
        for i in (2, 4):
            name = f"hole_{i}_pos"
            setattr(doc.VarSet, name, getattr(doc.VarSet, name)+1.0/number(doc.VarSet.pipe_len))
        doc.recompute()
        label(doc, title, version)
        with open(entry, encoding="utf-8") as source:
            doc.Generator.Text = source.read()
        doc.Generator.Label = f"generator ({os.path.basename(entry)})"
        embedded = doc.getObject("HoleShiftLibrary") or doc.addObject("App::TextDocument", "HoleShiftLibrary")
        embedded.Label = "library (chanter_hole_shift.py)"
        with open(__file__, encoding="utf-8") as source:
            embedded.Text = source.read()
        doc.recompute()
        doc.saveAs(project)
        print(f"saved {project}")
    finally:
        App.closeDocument(doc.Name)


def check(reference_path, project, title, version, entry):
    reference = App.openDocument(reference_path)
    doc = App.openDocument(project)
    try:
        validate(doc, reference, title, version, entry)
    finally:
        App.closeDocument(doc.Name)
        App.closeDocument(reference.Name)


def export(project, title, version):
    doc = App.openDocument(project)
    try:
        chanter_label.check_label(doc, title, version)
        for link in doc.Print.Group:
            shape = Part.getShape(link)
            mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.025,
                                          AngularDeflection=math.radians(2), Relative=False)
            if not shape.isValid() or len(shape.Solids) != 1 or not mesh.isSolid():
                raise ValueError(f"Invalid print part: {link.Label}")
            path = os.path.join(os.path.dirname(project), f"{link.Label} (Meshed).stl")
            mesh.write(path, "STL")
            print(f"EXPORTED {path}: {mesh.CountFacets} facets")
    finally:
        App.closeDocument(doc.Name)


def run(entry, reference_name, fingerprint, project_name, title, version):
    here = os.path.dirname(os.path.abspath(entry))
    reference = os.path.join(here, reference_name)
    project = os.path.join(here, project_name)
    try:
        verify_reference(reference, fingerprint)
        action = os.environ["CHANTER_SHIFT_ACTION"]
        if action == "build":
            build(reference, project, title, version, entry, os.environ.get("CHANTER_OVERWRITE") == "1")
        elif action == "check":
            check(reference, project, title, version, entry)
        elif action == "export":
            export(project, title, version)
        else:
            raise ValueError(f"Unknown action: {action}")
    except Exception:
        traceback.print_exc()
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(1)
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(0)
