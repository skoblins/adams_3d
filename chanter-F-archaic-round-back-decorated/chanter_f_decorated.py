"""Build an experimental decorated F chanter and export inspection-only meshes."""
import math
import os
import struct
import sys
import tempfile
import traceback
from types import SimpleNamespace

import FreeCAD as App
import Mesh
import MeshPart
import Part

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = os.getcwd()

sys.path.insert(0, os.path.join(HERE, "..", "libraries"))
sys.path.insert(0, os.path.join(HERE, "..", "chanter-F-archaic-round-back"))
import chanter_f_archaic_build as common
import chanter_hole_shift
import chanter_label

REFERENCE = os.path.join(HERE, "reference-v0.32.0.FCStd")
REFERENCE_SHA256 = "cf4407d2871a8086bfb67ab01f63b2612dd76f631b72a24e243387416d46af85"
PROJECT = os.path.join(HERE, "chanter-F-archaic-round-back-decorated.FCStd")
TITLE = "F decor"
VERSION = "0.35.0"
V = App.Vector
number = chanter_hole_shift.number


def require(condition, message):
    if not condition:
        raise ValueError(message)


def position(index):
    return f"Hole{index}.Placement.Base.z"


def smooth(expression):
    t = f"min(1; max(0; ({expression})))"
    return f"(({t}) * ({t}) * (3 - 2 * ({t})))"


BAND_WIDTH = "DecoratedProfile.band_half_width"


def groove_half_width(index):
    return f"(0.75 * VarSet.hole_{index}_d)"


def offset_expression(z):
    average = "DecoratedProfile.avg0"
    for i in range(6):
        t = smooth(f"(({z}) - {position(i)}) / ({position(i+1)} - {position(i)})")
        average += f" + (DecoratedProfile.avg{i+1} - DecoratedProfile.avg{i}) * {t}"
    fade = smooth(f"(({z}) - ({position(7)} - 9 mm)) / (3 mm)")
    result = f"(({average}) * (1 - {fade}))"
    for i in range(7):
        hole = position(i)
        midpoint = f"({hole} + {position(i+1)}) / 2"
        result += (f" - VarSet.decoration_groove_depth / 2 * "
                   f"(1 + cos(180 deg * min(1; abs(({z}) - ({hole})) / {groove_half_width(i)})))")
        result += (f" + VarSet.decoration_band_height / 2 * "
                   f"(1 + cos(180 deg * min(1; abs(({z}) - ({midpoint})) / {BAND_WIDTH})))")
    return result


def add_offset(profile, name, z):
    profile.addProperty("App::PropertyLength", name, "Surface stations")
    profile.setExpression(name, offset_expression(z))
    return f"DecoratedProfile.{name}"


def match_original_rear(sketch, z, offset, radius):
    bell_to_kink = f"min(1; max(0; ({z}) / VarSet.kink_z))"
    kink_to_top = (f"min(1; max(0; (({z}) - VarSet.kink_z) / "
                   "(VarSet.socket_top_z - VarSet.kink_z)))")
    for side in ("left", "right"):
        for i in range(6):
            name = f"{side}_x{i}"
            bell = f"RoundBell.Constraints.{name}"
            kink = f"RoundKink.Constraints.{name}"
            top = f"RoundStopper.Constraints.{name}"
            original = (f"({bell} + ({kink} - {bell}) * ({bell_to_kink}) + "
                        f"({top} - {kink}) * ({kink_to_top}))")
            sketch.setExpression(f"Constraints.{name}", f"{original} * (1 + ({offset}) / ({radius}))")


def add_grip(doc, profile, name, old_tool):
    bounds = old_tool.Shape.BoundBox
    first, last = bounds.ZMin, bounds.ZMax
    count = math.ceil(last-first)
    sections = []
    sag = 10-math.sqrt(100-8.5**2)
    for i in range(count+1):
        z = first+(last-first)*i/count
        blend = min(1., max(0., min((z-first)/12, (last-z)/12)))
        blend = blend*blend*(3-2*blend)
        t = max(.00001, blend)
        y = -.005-sag*t
        left, right = V(-8.5, y, 0), V(8.5, y, 0)
        arc = Part.Arc(left, V(0, -.005, 0), right).toShape()
        points = [right, V(12, y-4.5*t, 0), V(12, 6, 0),
                  V(-12, 6, 0), V(-12, y-4.5*t, 0), left]
        section = doc.addObject("Part::Feature", f"{name}Section{i:03d}")
        section.Shape = Part.Wire([arc] + [Part.makeLine(a, b) for a, b in zip(points, points[1:])])
        zexpr = f"({first:.12g} mm + {last-first:.12g} mm * {i} / {count})"
        offset = add_offset(profile, f"{name}Offset{i:03d}", zexpr)
        section.setExpression("Placement.Base.z", zexpr)
        section.setExpression("Placement.Base.y",
                              f"VarSet.back_plane + {blend:.15g} * (0.15 mm + {offset})")
        sections.append(section)
    tool = doc.addObject("Part::Loft", name)
    tool.Sections, tool.Solid, tool.Ruled = sections, True, True
    return tool, sections


def decorate(doc):
    reference_filler = doc.CollarFiller.Shape.copy()
    profile = doc.addObject("App::VarSet", "DecoratedProfile")
    profile.Label = "Experimental decoration profile"
    profile.addProperty("App::PropertyLength", "band_half_width", "Surface stations")
    profile.band_half_width = math.pi*math.sqrt(number(doc.VarSet.decoration_band_radius) *
                                                 number(doc.VarSet.decoration_band_height)/2)
    doc.VarSet.decoration_band_height = number(doc.VarSet.decoration_band_height)+1.5
    for i in range(7):
        name = f"avg{i}"
        profile.addProperty("App::PropertyLength", name, "Hole averages")
        samples = []
        for j in range(24):
            x = abs(math.sin(2*math.pi*j/24))
            samples.append(f"(1 + cos(180 deg * min(1; {x:.15g} * "
                           f"VarSet.hole_{i}_d / 2 / {groove_half_width(i)})))")
        profile.setExpression(name, "VarSet.decoration_groove_depth / 48 * (" + " + ".join(samples) + ")")
    for name, tool in (("lower_start", doc.ThumbRoundTool), ("lower_end", doc.ThumbRoundTool),
                       ("top_start", doc.TopGripRoundTool), ("top_end", doc.TopGripRoundTool)):
        profile.addProperty("App::PropertyLength", name, "Grip rebuild guard")
        setattr(profile, name, tool.Shape.BoundBox.ZMin if name.endswith("start") else tool.Shape.BoundBox.ZMax)

    sections = []
    count = 242
    for i in range(count+1):
        z = f"VarSet.socket_top_z * {i} / {count}"
        offset = add_offset(profile, f"station{i:03d}", z)
        pipe = f"(VarSet.r_bottom + (VarSet.r_top - VarSet.r_bottom) * ({z}) / VarSet.pipe_len)"
        flare = (f"(VarSet.socket_stopper_d / 2 - (VarSet.socket_top_z - ({z})) * "
                 "(VarSet.socket_stopper_d / 2 - VarSet.r_top) / VarSet.socket_h)")
        radius = f"max({pipe}; {flare})"
        sketch = common.round_back_station(doc, f"DecoratedStation{i:03d}", f"({radius}) + {offset}", z)
        match_original_rear(sketch, z, offset, radius)
        sections.append(sketch)
    doc.RoundBody.Sections = sections
    doc.RoundBody.Ruled = False
    doc.DecoratedOuter.Base = doc.ThumbRoundedOuter
    doc.DecorationGrooveUnion.Shapes = [doc.ThumbGrooveClippedLeft, doc.ThumbGrooveClippedRight]
    lower, lower_sections = add_grip(doc, profile, "DecoratedLowerGrip", doc.ThumbRoundTool)
    top, top_sections = add_grip(doc, profile, "DecoratedTopGrip", doc.TopGripRoundTool)
    doc.ThumbRoundedOuter.Tool = lower
    doc.TopGripRoundedOuter.Tool = top

    group = doc.addObject("App::DocumentObjectGroup", "ExperimentalDecoration")
    group.Label = "Experimental decoration tools"
    for obj in [profile, *sections, lower, *lower_sections, top, *top_sections]:
        group.addObject(obj)
        if hasattr(obj, "Visibility"):
            obj.Visibility = False
    group.Visibility = False
    doc.recompute()
    filler = doc.addObject("Part::Feature", "DecoratedCollarFiller")
    filler.Label = "CollarFiller"
    filler.Shape = reference_filler
    doc.Parts.removeObject(doc.CollarFiller)
    doc.Parts.addObject(filler)
    doc.PrintCollar.setLink(filler)
    doc.AsmCollar.setLink(filler)
    doc.removeObject("CollarFiller")
    filler.Visibility = False
    doc.recompute()


def validate(doc, reference):
    bad = [obj.Name for obj in doc.Objects if {"Error", "Invalid"} & set(obj.State)]
    require(not bad, "Document objects failed to recompute: " + ", ".join(bad))
    require(doc.Chanter.Base == doc.ChanterUnlabelled and doc.Chanter.Tool == doc.LabelTool,
            "The chanter label is not applied to the expected base.")
    # Localize the volume check: OCC's full-loft volume integration is inaccurate.
    box = doc.LabelTool.Shape.BoundBox
    region = Part.makeBox(box.XLength+2, box.YLength+2, box.ZLength+2,
                          V(box.XMin-1, box.YMin-1, box.ZMin-1))
    label_doc = SimpleNamespace(
        ChanterUnlabelled=SimpleNamespace(Shape=doc.ChanterUnlabelled.Shape.common(region)),
        Chanter=SimpleNamespace(Shape=doc.Chanter.Shape.common(region)),
        LabelTool=doc.LabelTool, LabelFaces=doc.LabelFaces, LabelGenerator=doc.LabelGenerator,
        VarSet=doc.VarSet, getObject=doc.getObject)
    chanter_label.check_label(label_doc, TITLE, VERSION)
    p = doc.DecoratedProfile
    for prefix, tool in (("lower", doc.ThumbRoundTool), ("top", doc.TopGripRoundTool)):
        require(abs(number(getattr(p, prefix+"_start"))-tool.Shape.BoundBox.ZMin) < 1e-6
                and abs(number(getattr(p, prefix+"_end"))-tool.Shape.BoundBox.ZMax) < 1e-6,
                "Grip positions changed; rebuild the experimental model.")
    for name in ("Bores", "Holes", "Horn"):
        chanter_hole_shift.same_shape(reference.getObject(name).Shape, doc.getObject(name).Shape, name)
    filler, clipped, bores = doc.DecoratedCollarFiller.Shape, doc.ChanterClipped.Shape, doc.Bores.Shape
    require(filler.isValid() and len(filler.Solids) == 1
            and filler.common(clipped).Volume < .01 and filler.common(bores).Volume < .01
            and filler.distToShape(clipped)[0] < .001,
            "Experimental collar filler has an invalid glue fit or obstructs the bore.")
    before, after = reference.ChanterUnlabelled.Shape, doc.ChanterUnlabelled.Shape
    zs = [number(reference.getObject(f"Hole{i}").Placement.Base.z) for i in range(8)]
    averages = [number(getattr(p, f"avg{i}")) for i in range(7)]

    def average_offset(z):
        result = averages[0]
        for i in range(6):
            t = min(1., max(0., (z-zs[i])/(zs[i+1]-zs[i])))
            result += (averages[i+1]-averages[i])*t*t*(3-2*t)
        return result

    for i in range(7):
        hole = reference.getObject(f"Hole{i}")
        half_width = 1.5*number(hole.Radius)
        require(zs[i]+1.1*half_width < zs[7]-9,
                f"Hole {i} groove reaches the socket transition.")
        for fraction in (-1.1, -1., -.5, 0., .5, 1., 1.1):
            z = zs[i]+fraction*half_width
            line = Part.makeLine(V(0, -25, z), V(0, 0, z))
            points = doc.RoundBody.Shape.section(line).Vertexes
            require(points, f"No front surface at hole {i}, offset {fraction:.1f}.")
            radius = -min(vertex.Point.y for vertex in points)
            pipe = (number(doc.VarSet.r_bottom) +
                    (number(doc.VarSet.r_top)-number(doc.VarSet.r_bottom))*z/number(doc.VarSet.pipe_len))
            actual = radius-pipe-average_offset(z)
            expected = (-number(doc.VarSet.decoration_groove_depth)/2 *
                        (1+math.cos(math.pi*min(1., abs(fraction)))))
            require(abs(actual-expected) < .01,
                    f"Hole {i} groove profile differs at offset {fraction:.1f}: {actual-expected:.4f} mm.")
        radius = number(hole.Radius)+.005
        axis = hole.Placement.Rotation.multVec(V(0, 0, 1))
        changes = []
        for j in range(24):
            a = 2*math.pi*j/24
            point = hole.Placement.multVec(V(radius*math.cos(a), radius*math.sin(a), 0))
            line = Part.makeLine(point+axis*3, point+axis*20)
            intersections = []
            for shape in (before, after):
                values = [(vertex.Point-point).dot(axis) for vertex in shape.section(line).Vertexes]
                require(values, f"No rim intersection at hole {i}, sample {j}.")
                intersections.append(max(values))
            changes.append(intersections[1]-intersections[0])
        average = sum(changes)/len(changes)
        require(abs(average) < .02, f"Hole {i} average chimney change is {average:.4f} mm.")
        print(f"PASS hole {i}: groove width {2*half_width:.2f} mm, "
              f"average chimney change {average:+.4f} mm", flush=True)
    require(abs(number(doc.VarSet.decoration_band_height) -
                number(reference.VarSet.decoration_band_height)-1.5) < 1e-6,
            "The band height must be 1.5 mm above the reference height.")
    for i in range(7):
        z = (zs[i]+zs[i+1])/2
        line = Part.makeLine(V(0, -25, z), V(0, 0, z))
        points = doc.RoundBody.Shape.section(line).Vertexes
        require(points, f"No front surface at band {i}.")
        radius = -min(vertex.Point.y for vertex in points)
        pipe = (number(doc.VarSet.r_bottom) +
                (number(doc.VarSet.r_top)-number(doc.VarSet.r_bottom))*z/number(doc.VarSet.pipe_len))
        height = radius-pipe-average_offset(z)
        require(abs(height-number(doc.VarSet.decoration_band_height)) < .01,
                f"Band {i} height is {height:.4f} mm.")
        print(f"PASS band {i}: height {height:.3f} mm", flush=True)
    length = number(doc.Relief7.Placement.Base.y)
    guard = Part.makeCylinder(number(doc.DecorationHoleGuard7.Radius), length,
                              V(0, 0, number(doc.Hole7.Placement.Base.z)), V(0, 1, 0))
    old_thumb, new_thumb = before.common(guard), after.common(guard)
    difference = old_thumb.cut(new_thumb).Volume + new_thumb.cut(old_thumb).Volume
    require(difference < .001, f"Thumb chimney changed by {difference:.6f} mm3.")
    base = reference.RoundBody.Shape.cut(reference.ThumbRoundTool.Shape).cut(reference.TopGripRoundTool.Shape)
    for kind in ("band", "groove"):
        for i in range(7):
            z = (zs[i]+zs[i+1])/2 if kind == "band" else zs[i]
            if kind == "groove":
                width = 1.5*number(reference.getObject(f"Hole{i}").Radius)
                for sign in (-1, 1):
                    changes = []
                    for sample_z in (z-width, z, z+width):
                        line = Part.makeLine(V(-20, 9.99, sample_z), V(20, 9.99, sample_z))
                        edges = []
                        for shape in (before, after):
                            xs = [sign*vertex.Point.x for vertex in shape.section(line).Vertexes
                                  if sign*vertex.Point.x >= -.0001]
                            require(xs, f"No groove {i} contour near the plate.")
                            edges.append(max(xs))
                        changes.append(edges[1]-edges[0])
                    signal = changes[1]-(changes[0]+changes[2])/2
                    require(signal < -.005,
                            f"Groove {i} does not reach the plate on side {sign}: {signal:.5f} mm.")
                continue
            contour = base.section(Part.makePlane(80, 80, V(-40, -40, z)))
            for sign in (-1, 1):
                def x_at(y):
                    line = Part.makeLine(V(-20, y, z), V(20, y, z))
                    values = [vertex.Point.x for vertex in contour.section(line).Vertexes
                              if vertex.Point.x*sign >= -.0001]
                    require(values, f"No {kind} {i} side contour at y={y:.3f}.")
                    return max(values, key=lambda x: sign*x)
                y = 9.99
                x = x_at(y)
                slope = (x_at(y+.001)-x_at(y-.001))/.002
                normal = V(sign, -slope*sign, 0).normalize()
                point = V(x, y, z)
                line = Part.makeLine(point-normal*2, point+normal*2)
                surfaces = []
                for shape in (before, after):
                    values = [(vertex.Point-point).dot(normal) for vertex in shape.section(line).Vertexes]
                    require(values, f"No {kind} {i} surface near the plate.")
                    surfaces.append(max(values))
                change = surfaces[1]-surfaces[0]
                require(change > .005,
                        f"{kind} {i} does not reach the plate on side {sign}: {change:.5f} mm.")
    print("PASS both sides of all bands and grooves reach the plate", flush=True)
    for link in doc.Print.Group:
        shape = Part.getShape(link)
        box = shape.optimalBoundingBox(False, False)
        require(shape.isValid() and len(shape.Solids) == 1 and abs(box.ZMin) < .001
                and box.XLength <= 250 and box.YLength <= 210 and box.ZLength <= 220,
                f"Invalid print layout: {link.Label}")
    with open(__file__, encoding="utf-8") as source:
        require(doc.Generator.Text == source.read(), "Embedded generator differs from source.")
    print("PASS thumb chimney and print-layout bounds", flush=True)


def build():
    if os.path.exists(PROJECT) and os.environ.get("CHANTER_OVERWRITE") != "1":
        raise FileExistsError("Use CHANTER_OVERWRITE=1 to replace the experimental model.")
    doc = App.openDocument(REFERENCE)
    try:
        decorate(doc)
        chanter_hole_shift.label(doc, TITLE, VERSION)
        with open(__file__, encoding="utf-8") as source:
            doc.Generator.Text = source.read()
        doc.Generator.Label = "generator (chanter_f_decorated.py)"
        doc.recompute()
        with tempfile.TemporaryDirectory(prefix=".decorated-build-", dir=HERE) as temporary:
            path = os.path.join(temporary, os.path.basename(PROJECT))
            doc.saveCopy(path)
            require(os.path.isfile(path) and os.path.getsize(path) > 0, "Could not save experimental model.")
            os.replace(path, PROJECT)
        print("SAVED", PROJECT, flush=True)
    finally:
        App.closeDocument(doc.Name)


def inspect(export=False):
    reference = App.openDocument(REFERENCE)
    doc = App.openDocument(PROJECT)
    try:
        validate(doc, reference)
        if not export:
            return
        print("WARNING: these meshes are experimental previews, not verified for printing.", flush=True)
        for link in doc.Print.Group:
            shape = Part.getShape(link)
            mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=.025,
                                          AngularDeflection=math.radians(2), Relative=False)
            require(mesh.isSolid() and not mesh.hasNonManifolds(), f"{link.Label}: non-manifold mesh.")
            intersections = len(mesh.getSelfIntersections())
            print(f"WARNING: {link.Label}: FreeCAD reports {intersections} possible self-intersection pairs",
                  flush=True)
            path = os.path.join(HERE, f"{link.Label} PREVIEW (Meshed).stl")
            mesh.write(path, "STL")
            with open(path, "rb") as stream:
                stream.seek(80)
                count = struct.unpack("<I", stream.read(4))[0]
            saved = Mesh.Mesh(path)
            require(os.path.getsize(path) == 84+50*count and saved.CountFacets == count
                    and saved.isSolid() and not saved.hasNonManifolds(), f"Invalid binary STL: {path}")
            print(f"PREVIEW {path}: {count} triangles", flush=True)
    finally:
        App.closeDocument(doc.Name)
        App.closeDocument(reference.Name)


if __name__ == "__main__":
    try:
        chanter_hole_shift.verify_reference(REFERENCE, REFERENCE_SHA256)
        action = os.environ.get("F_DECOR_ACTION", "check")
        if action == "build":
            build()
        elif action == "check":
            inspect()
        elif action == "preview":
            inspect(export=True)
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
