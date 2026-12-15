"""Recessed, native FreeCAD geometry for chanter release labels."""

import os
import re

import FreeCAD as App

FONT = "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"
SIZE = 4.0
START_Z = 10.0
SEMVER = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\Z")


def polygonal_letters(shape):
    import Part

    letters = []
    for face in shape.Faces:
        contours = []
        for wire in face.Wires:
            points = wire.discretize(Deflection=0.01)
            if (points[-1] - points[0]).Length > 1e-7:
                points.append(points[0])
            contours.append((wire.isSame(face.OuterWire), Part.Face(Part.makePolygon(points))))
        outer = next(contour for is_outer, contour in contours if is_outer)
        for is_outer, contour in contours:
            if not is_outer:
                outer = outer.cut(contour)
        if not outer.isValid() or len(outer.Faces) != 1:
            raise RuntimeError("invalid polygonal label outline")
        letters.append(outer.Faces[0])
    return Part.makeCompound(letters)


def add_label(doc, base, title, version, curved=False, alternatives=()):
    import Draft

    if not SEMVER.fullmatch(version):
        raise ValueError(f"release version must be MAJOR.MINOR.PATCH: {version!r}")
    if not os.path.isfile(FONT):
        raise FileNotFoundError(f"label font not found: {FONT}")
    faces = doc.addObject("Part::Feature", "LabelFaces")
    faces.addProperty("App::PropertyString", "Text", "Release", "Text engraved in the chanter.")
    faces.addProperty("App::PropertyString", "Version", "Release", "Semantic release version.")
    faces.Version = version
    faces.setEditorMode("Text", 1)
    faces.setEditorMode("Version", 1)
    settings = doc.addObject("App::VarSet", "LabelSettings")
    settings.addProperty("App::PropertyDistance", "Center", "Release")
    settings.setEditorMode("Center", 1)
    for i, variant in enumerate(dict.fromkeys((title, *alternatives))):
        text = f"{variant}, v{version}"
        letters = Draft.make_shapestring(String=text, FontFile=FONT, Size=SIZE, Tracking=0)
        doc.recompute()
        if letters.Shape.isNull() or not letters.Shape.Faces:
            raise RuntimeError(f"cannot create label {text!r}")
        template = doc.addObject("Part::Feature", f"LabelTemplate{i}")
        template.Shape = polygonal_letters(letters.Shape)
        template.addProperty("App::PropertyString", "Text", "Release")
        template.addProperty("App::PropertyDistance", "Center", "Release")
        template.Text = text
        template.setEditorMode("Text", 1)
        box = template.Shape.BoundBox
        template.Center = (box.YMin + box.YMax) / 2
        template.setEditorMode("Center", 1)
        doc.removeObject(letters.Name)
    select_label(doc, title, version)
    embedded = doc.addObject("App::TextDocument", "LabelGenerator")
    embedded.Label = "generator (chanter_label.py)"
    with open(__file__) as source:
        embedded.Text = source.read()

    rot = App.Rotation(App.Vector(0, 0, 1), App.Vector(1, 0, 0), App.Vector(0, 1, 0), "ZXY")
    yaw, pitch, roll = rot.getYawPitchRoll()
    rotation = f"rotation({yaw} deg; {pitch} deg; {roll} deg)"
    if curved:
        y = ("VarSet.pipe_in_d / 2 + VarSet.thickness_bottom + "
             f"(VarSet.thickness_top - VarSet.thickness_bottom) * {START_Z} mm / VarSet.pipe_len + 0.1 mm")
        rotation = ("rotation(vector(1; 0; 0); "
                    "atan((VarSet.thickness_bottom - VarSet.thickness_top) / VarSet.pipe_len)) * " + rotation)
    else:
        y = "VarSet.back_plane + 0.1 mm"
    faces.setExpression("Placement", f"placement(vector(-LabelSettings.Center; {y}; {START_Z} mm); {rotation})")

    tool = doc.addObject("Part::Extrusion", "LabelTool")
    tool.Base, tool.DirMode, tool.Solid, tool.Reversed = faces, "Normal", True, True
    tool.LengthFwd = 1.0 if curved else 0.5
    result = doc.addObject("Part::Cut", "Chanter")
    result.Base, result.Tool, result.Refine = base, tool, True
    return result


def select_label(doc, title, version):
    text = f"{title}, v{version}"
    templates = [o for o in doc.Objects if o.Name.startswith("LabelTemplate") and o.Text == text]
    if len(templates) != 1:
        raise ValueError(f"no unique label template for {text!r}")
    faces = doc.LabelFaces
    placement = faces.Placement
    faces.Shape = templates[0].Shape.copy()
    faces.Placement = placement
    faces.Text = text
    doc.LabelSettings.Center = templates[0].Center


def check_label(doc, title, version, curved=False):
    base, tool, result = doc.ChanterUnlabelled.Shape, doc.LabelTool.Shape, doc.Chanter.Shape
    if not SEMVER.fullmatch(version) or doc.LabelFaces.Version != version:
        raise RuntimeError("engraved release version differs from the generator")
    if doc.LabelFaces.Text != f"{title}, v{version}":
        raise RuntimeError("engraved label differs from the generator")
    with open(__file__) as source:
        if doc.LabelGenerator.Text != source.read():
            raise RuntimeError("embedded label generator differs from source")
    if tool.isNull() or not tool.Solids:
        raise RuntimeError("label engraving tool is empty")
    for i, glyph in enumerate(tool.Solids):
        if glyph.common(base).Volume < glyph.Volume * (0.6 if curved else 0.79):
            raise RuntimeError(f"label glyph {i} is not sufficiently on the chanter")
    if hasattr(doc.VarSet, "cut_z") and tool.BoundBox.ZMax >= doc.VarSet.cut_z.Value - 1:
        raise RuntimeError("label reaches the split joint")
    for name in ("Bores", "Holes"):
        if tool.common(doc.getObject(name).Shape).Volume > 1e-6:
            raise RuntimeError(f"label engraving intersects {name}")
    removed = base.Volume - result.Volume
    if removed <= 1e-3 or not result.isValid() or len(result.Solids) != 1:
        raise RuntimeError(f"invalid engraved chanter (removed {removed:.4f} mm3)")
    print(f"label {doc.LabelFaces.Text!r}: removed {removed:.2f} mm3")


def check_existing_label(doc):
    version = doc.LabelFaces.Version
    suffix = f", v{version}"
    if not doc.LabelFaces.Text.endswith(suffix):
        raise RuntimeError("label text and release version differ")
    check_label(doc, doc.LabelFaces.Text[:-len(suffix)], version,
                curved=not hasattr(doc.VarSet, "back_plane"))
