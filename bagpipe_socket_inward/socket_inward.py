"""Build and check the inward-facing, two-collar Burdon socket."""
import hashlib
import math
import os
import struct

import FreeCAD as App
import Mesh
import MeshPart
import Part

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = os.getcwd()

SOURCE = os.path.join(HERE, "reference-BagPipeSocket.FCStd")
OUTPUT = os.path.join(HERE, "BagPipeSocketInward.FCStd")
REFERENCE_SHA256 = "0b2ac87cc03b0cffc699ba5d13a24b64ebbf600a2550ece21b281b559bab07c9"
ACTION = os.environ.get("SOCKET_INWARD_ACTION", "build")
V = App.Vector
PITCH = 2.0
THREAD_START = 3.2
THREAD_LENGTH = 40.0
THREAD_END = THREAD_START + THREAD_LENGTH
SEAT_R = 12.2
LINER_R = 10.0
LINER_STOP_R = SEAT_R - 2.0
LINER_BOTTOM = -71.1
MOUTH_BOTTOM = THREAD_END - 2.0
MOUTH_TOP = THREAD_END - 0.5
LINER_TOP = MOUTH_BOTTOM
FLANGE_R = 29.0
SLOPE = math.tan(math.radians(4))
WASHER_ADJUST = 0.0300193383470635
INNER_FLIP_Z = 24.0
OUTER_SHIFT_Z = 18.0
GASKET_THICKNESS = 0.8
EXPORTS = (
    ("InwardBase", "socket-inward-base"),
    ("InwardWasher", "socket-inward-washer"),
    ("InwardCollar", "socket-inward-collar"),
    ("InwardLiner", "socket-inward-seal"),
    ("BagGasket", "socket-inward-bag-gasket"),
    ("MouthSeal", "socket-inward-mouth-seal"),
)


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def cylinder(radius, low, high):
    return Part.makeCylinder(radius, high - low, V(0, 0, low))


def annulus(outer, inner, low, high):
    return cylinder(outer, low, high).cut(cylinder(inner, low - 1, high + 1))


def sloped_ring(inner, outer, lower_z, thickness):
    def z(radius):
        return lower_z + (FLANGE_R - radius) * SLOPE
    points = [V(inner, 0, z(inner)), V(outer, 0, z(outer)),
              V(outer, 0, z(outer) + thickness),
              V(inner, 0, z(inner) + thickness)]
    return Part.Face(Part.Wire(Part.makePolygon(points + [points[0]]).Edges)).revolve(
        V(0, 0, 0), V(0, 0, 1), 360)


def solid(shape, name):
    require(not shape.isNull() and shape.isValid() and len(shape.Solids) == 1,
            name + ": invalid or disconnected solid")


def overlap(a, b):
    return a.common(b).Volume


def flipped(shape, offset):
    result = shape.copy()
    result.rotate(V(0, 0, 0), V(1, 0, 0), 180)
    result.translate(V(0, 0, offset))
    return result


def shifted(shape, offset):
    result = shape.copy()
    result.translate(V(0, 0, offset))
    return result


def feature(doc, name, label, shape, color):
    obj = doc.addObject("Part::Feature", name)
    obj.Label = label
    obj.Shape = shape
    if App.GuiUp:
        obj.ViewObject.ShapeColor = color
    return obj


def validate(doc, meshes=False):
    base = doc.InwardBase.Shape
    outer = doc.InwardCollar.Shape
    inner = doc.InnerCollar.Shape
    washer = doc.InwardWasher.Shape
    inner_washer = doc.InnerWasher.Shape
    liner = doc.InwardLiner.Shape
    gasket = doc.BagGasket.Shape
    mouth = doc.MouthSeal.Shape
    parts = (("base", base), ("outer collar", outer), ("inner collar", inner),
             ("outer washer", washer), ("inner washer", inner_washer),
             ("liner", liner), ("bag gasket", gasket), ("mouth seal", mouth))
    for name, shape in parts:
        solid(shape, name)
        box = shape.optimalBoundingBox(False, False)
        require(max(box.XLength, box.YLength) <= 58.0001,
                name + ": exceeds the 58 mm insertion envelope")
    base_box = base.optimalBoundingBox(False, False)
    require(max(base_box.XLength, base_box.YLength) <= 28.001,
            "The base has a flange or other projection wider than its sleeve")
    require(abs(base_box.ZMax - THREAD_END) < 1e-5,
            "Incorrect threaded end height")

    for a, b, name in (
        (base, outer, "base/outer collar"), (base, inner, "base/inner collar"),
        (outer, inner, "collar/collar"), (base, washer, "base/outer washer"),
        (base, inner_washer, "base/inner washer"), (base, liner, "base/liner"),
        (base, mouth, "base/mouth seal"), (outer, washer, "outer collar/washer"),
        (inner, inner_washer, "inner collar/washer"), (gasket, inner_washer, "gasket/washer"),
        (gasket, base, "gasket/base"), (gasket, washer, "gasket/outer washer"),
        (liner, mouth, "liner/mouth seal"),
    ):
        require(overlap(a, b) < 1e-4, name + ": unexpected interference")
    require(outer.distToShape(washer)[0] < 1e-4, "Outer collar does not contact its washer")
    require(inner.distToShape(inner_washer)[0] < 1e-4, "Inner collar does not contact its washer")
    require(gasket.distToShape(inner_washer)[0] < 1e-4, "Gasket does not contact inner washer")

    for collar, name in ((outer, "outer"), (inner, "inner")):
        turn = shifted(collar, -PITCH)
        require(overlap(base, turn) < 1e-4, name + " collar cannot move one full turn")
        half = collar.copy()
        half.rotate(V(0, 0, 0), V(0, 0, 1), 180)
        half.translate(V(0, 0, -PITCH / 2))
        require(overlap(base, half) < 1e-4, name + " collar cannot move half a turn")
        for half_turns in (5, 12, 21, 28):
            traveling = collar.copy()
            if half_turns % 2:
                traveling.rotate(V(0, 0, 0), V(0, 0, 1), 180)
            traveling.translate(V(0, 0, half_turns * PITCH / 2))
            require(overlap(base, traveling) < 1e-4,
                    name + " collar cannot travel to the exposed end")
    tight_outer = shifted(outer, -PITCH)
    tight_washer = shifted(washer, -PITCH)
    require(overlap(tight_washer, gasket) < 1e-4 and
            overlap(tight_washer, inner_washer) < 1e-4 and
            overlap(tight_outer, inner) < 1e-4, "Thin-wall clamping is obstructed")

    washer_outer_z = 5.130060 + WASHER_ADJUST + OUTER_SHIFT_Z
    inner_washer_outer_z = INNER_FLIP_Z - (5.130060 + WASHER_ADJUST)
    wall_thickness = washer_outer_z - inner_washer_outer_z - GASKET_THICKNESS
    bag = flipped(sloped_ring(15.2, 28.8, 0, wall_thickness), inner_washer_outer_z +
                  GASKET_THICKNESS + wall_thickness)
    for name, shape in parts:
        require(overlap(bag, shape) < 0.005, "Nominal bag wall collides with " + name)
    require(3.4 < wall_thickness < 3.6, "Unexpected nominal bag thickness")

    require(abs(liner.BoundBox.ZMin - LINER_BOTTOM) < 1e-5 and
            abs(liner.BoundBox.ZMax - LINER_TOP) < 1e-5,
            "Liner length or placement is wrong")
    stop = annulus(SEAT_R, LINER_STOP_R, LINER_BOTTOM - 2, LINER_BOTTOM)
    require(abs(base_box.ZMin - (LINER_BOTTOM - 2)) < 1e-5,
            "The liner stop must be at the print-bed end of the base")
    require(stop.cut(base).Volume < 1e-5,
            "Inner liner stop does not provide the full 2 mm radial lip")
    require(overlap(base, cylinder(LINER_STOP_R, LINER_BOTTOM - 2, LINER_BOTTOM)) < 1e-5,
            "Inner liner stop obstructs the specified opening")
    require(overlap(base, annulus(12.1, 11.1, MOUTH_TOP + 0.05,
                                  THREAD_END - 0.05)) > 10,
            "Mouth seal retaining lip is missing")
    nominal = cylinder(LINER_R, LINER_BOTTOM - 1, THREAD_END + 1)
    require(overlap(liner, nominal) < 1e-5 and overlap(mouth, nominal) < 1e-5,
            "TPU seals must have zero nominal spigot interference")
    spigot = cylinder(10.05, THREAD_END - 50, THREAD_END + 1)
    require(overlap(base, spigot) < 1e-5 and overlap(outer, spigot) < 1e-5 and
            overlap(inner, spigot) < 1e-5, "Spigot collides with rigid parts")
    require(overlap(liner, spigot) > 10 and overlap(mouth, spigot) > 0.1,
            "Spigot does not engage both TPU seals")
    airway = cylinder(9.99, base_box.ZMin - 1, THREAD_END + 1)
    for name, shape in parts:
        require(overlap(shape, airway) < 1e-4, name + " obstructs the airway")
    require(LINER_TOP - (THREAD_END - 50) >= 47.5, "Insufficient liner engagement")
    print("PASS headless base, two collars, half/full-turn travel, %.2f mm bag wall, "
          "seals, spigot and 58 mm insertion envelope" % wall_thickness, flush=True)

    if meshes:
        for objname, filename in EXPORTS:
            path = os.path.join(HERE, filename + " (Meshed).stl")
            mesh = Mesh.Mesh(path)
            require(mesh.isSolid() and not mesh.hasNonManifolds() and
                    not mesh.getSelfIntersections(), filename + ": bad STL mesh")
            require(abs(mesh.BoundBox.ZMin) < 1e-4 and
                    max(mesh.BoundBox.XLength, mesh.BoundBox.YLength) <= 58.001,
                    filename + ": STL placement or insertion envelope")
            if objname == "InwardBase":
                bed_radii = [
                    math.hypot(point[0], point[1])
                    for face in mesh.Facets for point in face.Points
                    if abs(point[2]) < 1e-4
                ]
                require(bed_radii and abs(min(bed_radii) - LINER_STOP_R) < 1e-4,
                        "Base STL does not have the 2 mm liner stop")
                unsupported = [
                    face for face in mesh.Facets
                    if face.Normal.z < -1e-6
                    and max(point[2] for point in face.Points) > 1e-4
                    and min(point[2] for point in face.Points) < 2 - 1e-4
                ]
                require(not unsupported, "The bed-side liner stop has an unsupported overhang")
            with open(path, "rb") as handle:
                handle.seek(80)
                facets = struct.unpack("<I", handle.read(4))[0]
            require(facets == mesh.CountFacets and os.path.getsize(path) == 84 + 50 * facets,
                    filename + ": invalid binary STL")
            print("PASS mesh", filename, facets, flush=True)


def mesh_export(obj, filename):
    shape = obj.Shape.copy()
    shape.translate(V(0, 0, -shape.BoundBox.ZMin))
    mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.025,
                                 AngularDeflection=math.radians(2), Relative=False)
    require(mesh.isSolid() and not mesh.hasNonManifolds() and not mesh.getSelfIntersections(),
            filename + ": invalid generated mesh")
    mesh.translate(0, 0, -mesh.BoundBox.ZMin)
    mesh.write(os.path.join(HERE, filename + " (Meshed).stl"), "STL")
    print("EXPORTED", filename, mesh.CountFacets, flush=True)


def build():
    with open(SOURCE, "rb") as handle:
        require(hashlib.sha256(handle.read()).hexdigest() == REFERENCE_SHA256,
                "Reference document fingerprint changed")
    source = App.openDocument(SOURCE)
    doc = None
    try:
        vs = source.VarSet
        require(abs(vs.l_in.Value - 86) < 1e-7 and abs(vs.seal_inner_d.Value - 20) < 1e-7,
                "Unexpected reference socket dimensions")
        current = 86
        while current > 18:
            current = max(18, current - 4)
            vs.l_in = current
            source.recompute()
            solid(source.Body.Shape, "reference base while shortening")
        vs.addProperty("App::PropertyLength", "inward_flange_d", "Inward variant")
        vs.inward_flange_d = 58
        source.Sketch.setExpression(
            "Constraints[14]",
            "VarSet.inward_flange_d / 2 - VarSet.r_in - VarSet.eps_loose - VarSet.seal_bore_growth")
        source.recompute()
        washer = shifted(source.Body001.Shape, -4 + WASHER_ADJUST)
        cap = shifted(source.Body002.Shape, -source.Body002.Placement.Base.z + 2.05 - 4)
        cap_envelope = cylinder(30, 0, 11).fuse(cylinder(16, 10.9, 17.4))
        cap = cap.common(cap_envelope).removeSplitter()
        solid(cap, "through-threaded collar")

        while current < THREAD_END + 2:
            current = min(THREAD_END + 2, current + 4)
            vs.l_in = current
            source.recompute()
            solid(source.Body.Shape, "reference base while lengthening")
        base = source.Body.Shape.common(cylinder(35, 0, THREAD_END))
        flange = annulus(35, 13.9, 0, THREAD_START)
        base = base.cut(flange)
        base = base.fuse(annulus(14, SEAT_R, LINER_BOTTOM, 1))
        base = base.fuse(annulus(14, LINER_STOP_R, LINER_BOTTOM - 2, LINER_BOTTOM))
        base = base.fuse(annulus(SEAT_R, 11, MOUTH_TOP, THREAD_END)).removeSplitter()
        solid(base, "headless threaded base")

        inner = cylinder(LINER_R, LINER_BOTTOM - 1, LINER_TOP - 1)
        inner = inner.fuse(Part.makeCone(LINER_R, LINER_R + 1, 1, V(0, 0, LINER_TOP - 1)))
        liner = cylinder(SEAT_R, LINER_BOTTOM, LINER_TOP).cut(inner).removeSplitter()
        mouth = annulus(SEAT_R, LINER_R, MOUTH_BOTTOM, MOUTH_TOP)
        gasket = flipped(sloped_ring(14.2, 29, 0, GASKET_THICKNESS),
                         INNER_FLIP_Z - (5.130060 + WASHER_ADJUST) + GASKET_THICKNESS)

        doc = App.newDocument("BagPipeSocketInward")
        feature(doc, "InwardBase", "socket-inward-base", base, (0.75, 0.75, 0.78))
        feature(doc, "InwardCollar", "outer collar", shifted(cap, OUTER_SHIFT_Z), (0.6, 0.6, 0.65))
        feature(doc, "InnerCollar", "inner collar (same part)", flipped(cap, INNER_FLIP_Z), (0.6, 0.6, 0.65))
        feature(doc, "InwardWasher", "outer washer", shifted(washer, OUTER_SHIFT_Z), (0.8, 0.8, 0.8))
        feature(doc, "InnerWasher", "inner washer (same part)", flipped(washer, INNER_FLIP_Z), (0.8, 0.8, 0.8))
        feature(doc, "InwardLiner", "TPU liner", liner, (0.15, 0.68, 0.58))
        feature(doc, "BagGasket", "TPU bag gasket", gasket, (0.2, 0.6, 0.5))
        feature(doc, "MouthSeal", "TPU mouth seal", mouth, (0.2, 0.7, 0.6))
        params = doc.addObject("App::VarSet", "Parameters")
        params.addProperty("App::PropertyLength", "thread_length", "Dimensions", "Base threaded section")
        params.thread_length = THREAD_LENGTH
        params.setEditorMode("thread_length", 1)
        text = doc.addObject("App::TextDocument", "Generator")
        text.Label = "generator (socket_inward.py)"
        with open(__file__, encoding="utf-8") as handle:
            text.Text = handle.read()
        doc.recompute()
        validate(doc)
        for name, filename in EXPORTS:
            mesh_export(doc.getObject(name), filename)
        doc.saveAs(OUTPUT)
    finally:
        App.closeDocument(source.Name)
        if doc:
            App.closeDocument(doc.Name)
    saved = App.openDocument(OUTPUT)
    try:
        validate(saved, meshes=True)
    finally:
        App.closeDocument(saved.Name)


if __name__ == "__main__":
    require(ACTION in ("build", "check"), "Unknown SOCKET_INWARD_ACTION: " + ACTION)
    if ACTION == "build":
        build()
    else:
        document = App.openDocument(OUTPUT)
        try:
            validate(document, meshes=True)
        finally:
            App.closeDocument(document.Name)
