"""Split the open wheel cover into two interlocking printable halves."""

import math
import os

import FreeCAD as App
import MeshPart
import Part
from FreeCAD import Matrix, Vector


folder = os.path.dirname(os.path.abspath(__file__))
source = App.ActiveDocument
if source is None:
    source = App.openDocument(os.path.join(folder, "Wheel Cover.FCStd"))
if os.path.realpath(source.FileName) != os.path.realpath(
    os.path.join(folder, "Wheel Cover.FCStd")
):
    raise RuntimeError("Open Wheel Cover.FCStd and make it the active document first")

body = source.getObject("Body")
if body is None or body.Shape.isNull() or not body.Shape.isValid():
    raise RuntimeError("The source body is missing or invalid")
source_shape = body.Shape.copy()
bounds = source_shape.BoundBox
if (
    abs(bounds.XMin + 155) > 0.01
    or abs(bounds.XMax - 155) > 0.01
    or abs(bounds.YMin + 10) > 0.01
    or abs(bounds.YMax) > 0.01
    or abs(bounds.ZMax - 80) > 0.01
):
    raise RuntimeError("The source dimensions changed; review the joint before rebuilding")

end_faces = [
    face for face in source_shape.Faces
    if type(face.Surface).__name__ == "Plane"
    and abs(face.BoundBox.YLength) < 1e-6
    and abs(face.CenterOfMass.y) < 1e-6
]
if len(end_faces) != 1:
    raise RuntimeError("Expected one planar end face at Y=0")
original = end_faces[0].extrude(Vector(0, -60, 0))
if not original.isValid() or len(original.Solids) != 1:
    raise RuntimeError("The 60 mm deep cover is invalid")

cylinders = [f.Surface for f in original.Faces if type(f.Surface).__name__ == "Cylinder"]
if len(cylinders) != 2:
    raise RuntimeError("Expected the two cylindrical faces of the cover")
outer = max(cylinders, key=lambda cylinder: cylinder.Radius)
radius = outer.Radius
center = outer.Center
width_scale = 305 / 310

outputs = [
    os.path.join(folder, "Wheel Cover Blade Split.FCStd"),
    os.path.join(folder, "Wheel Cover Blade Left (Meshed).stl"),
    os.path.join(folder, "Wheel Cover Blade Right (Meshed).stl"),
]
if any(os.path.exists(path) for path in outputs):
    raise RuntimeError("Output already exists; move it aside before rebuilding")


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, Vector(x0, y0, z0))


def ring(inner_radius, outer_radius):
    base = Vector(center.x, -61, center.z)
    outer_cylinder = Part.makeCylinder(outer_radius, 62, base, Vector(0, 1, 0))
    inner_cylinder = Part.makeCylinder(inner_radius, 62, base, Vector(0, 1, 0))
    return outer_cylinder.cut(inner_cylinder)


def height(x, circle_radius):
    return center.z + math.sqrt(circle_radius**2 - x**2)


def tapered_edge(start, end):
    points = []
    for i in range(51):
        x = start + (end - start) * i / 50
        t = (abs(x) - 40) / 115
        blend = 1 - 3 * t**2 + 2 * t**3
        z = height(x, radius) + blend * (height(x, radius + 2.7) - height(x, radius))
        points.append(Vector(x, -60, z))
    tangents = []
    for x in (start, end):
        r = radius + 2.7 if abs(x) == 40 else radius
        tangents.append(Vector(1, 0, -x / math.sqrt(r**2 - x**2)))
    spline = Part.BSplineCurve()
    spline.interpolate(Points=points, InitialTangent=tangents[0], FinalTangent=tangents[1])
    return spline.toShape()


# Taper from the original feet to the circular lap profile, with matching
# tangents at both ends of each taper.
left_edge = tapered_edge(-155, -40)
right_edge = tapered_edge(40, 155)
crown = Part.Arc(
    Vector(-40, -60, height(-40, radius + 2.7)),
    Vector(0, -60, height(0, radius + 2.7)),
    Vector(40, -60, height(40, radius + 2.7)),
).toShape()
baseline = Part.makeLine(Vector(155, -60, 0), Vector(-155, -60, 0))
profile = Part.Face(Part.Wire([left_edge, crown, right_edge, baseline]))
envelope = profile.extrude(Vector(0, 60, 0))
reinforcement = ring(radius - 0.15, radius + 5).common(envelope)
if not reinforcement.isValid():
    raise RuntimeError("The tapered reinforcement is invalid")
full_cover = original.fuse(reinforcement).removeSplitter()
if not full_cover.isValid() or len(full_cover.Solids) != 1:
    raise RuntimeError("The reinforced cover is not one valid solid")

def seam(y):
    return 15 * math.sin(2 * math.pi * (y + 60) / 60)


def split_mask(overlap):
    points = []
    for i in range(121):
        y = -60 + i * 0.5
        x = (seam(y) + overlap) / width_scale
        points.append(Vector(x, y, -1))
    curve = Part.BSplineCurve()
    curve.interpolate(Points=points)
    edges = [
        Part.makeLine(Vector(-200, -60, -1), points[0]),
        curve.toShape(),
        Part.makeLine(points[-1], Vector(-200, 0, -1)),
        Part.makeLine(Vector(-200, 0, -1), Vector(-200, -60, -1)),
    ]
    return Part.Face(Part.Wire(edges)).extrude(Vector(0, 0, 86))


outer_mask = split_mask(0)
blade_mask = split_mask(22)
socket_mask = split_mask(22.2)
if not all(mask.isValid() for mask in (outer_mask, blade_mask, socket_mask)):
    raise RuntimeError("The wavy split masks are invalid")
blade = ring(radius - 0.25, radius + 0.95).common(blade_mask.cut(outer_mask))
socket = ring(radius - 0.45, radius + 1.15).common(socket_mask.cut(outer_mask))
left = full_cover.common(outer_mask).fuse(blade).removeSplitter()
right = full_cover.cut(outer_mask).cut(socket).removeSplitter()

# Compress X only; compensate the split masks above to retain a 30 mm wave.
compression = Matrix()
compression.A11 = width_scale
left = left.transformGeometry(compression)
right = right.transformGeometry(compression)
original = original.transformGeometry(compression)

for name, shape in (("left", left), ("right", right)):
    if not shape.isValid() or len(shape.Solids) != 1:
        raise RuntimeError("%s half is not one valid solid" % name)
    foot = shape.section(Part.makePlane(400, 70, Vector(-200, -65, 0)))
    if not foot.Edges or abs(foot.BoundBox.XLength - 2 * width_scale) > 1e-5:
        raise RuntimeError("%s foot thickness is incorrect" % name)
if left.common(right).Volume > 1e-6:
    raise RuntimeError("The assembled halves interfere")
allowed_clearance = socket.cut(blade).transformGeometry(compression)
if original.cut(left).cut(right).cut(allowed_clearance).Volume > 1e-5:
    raise RuntimeError("The split removed material outside the socket clearance")
if abs(left.BoundBox.XMin + 152.5) > 1e-5 or abs(right.BoundBox.XMax - 152.5) > 1e-5:
    raise RuntimeError("The assembled cover is not 305 mm wide")

for y in (-59, -45, -30, -15, -1):
    for extension in (2, 10, 20):
        x = seam(y) + extension
        for radial_offset, in_left, in_right in (
            (-1, False, True),
            (-0.35, False, False),
            (0.35, True, False),
            (1.05, False, False),
            (2, False, True),
        ):
            point = Vector(x, y, height(x / width_scale, radius + radial_offset))
            if (
                left.isInside(point, 1e-6, False) != in_left
                or right.isInside(point, 1e-6, False) != in_right
            ):
                raise RuntimeError("The tongue, slot cheeks or glue clearances are incorrect")

increments = []
ray_center = Vector(center.x, -45, center.z)
for angle in range(10, 55):
    direction = Vector(math.sin(math.radians(angle)), 0, math.cos(math.radians(angle)))
    line = Part.makeLine(ray_center, ray_center + direction * 210)
    outer_distance = max((v.Point - ray_center).Length for v in right.common(line).Vertexes)
    original_distance = max((v.Point - ray_center).Length for v in original.common(line).Vertexes)
    increments.append(outer_distance - original_distance)
if any(a + 1e-4 < b for a, b in zip(increments, increments[1:])) or increments[-1] < 0:
    raise RuntimeError("The reinforcement does not taper towards the foot")
for angle in (0.25, 1, 2, 4, 6, 8, 12, 16):
    moving = right.copy()
    moving.rotate(center, Vector(0, 1, 0), angle)
    if left.common(moving).Volume > 1e-6:
        raise RuntimeError("The joint cannot swing together at %s degrees" % angle)

# Only the internal glue clearance may be missing from the continuous cover.
skin = ring(radius + 2.69, radius + 2.7).common(box(-40, 40, -60, 0, 0, 85))
skin = skin.transformGeometry(compression)
if skin.cut(left).cut(right).Volume > 1e-5:
    raise RuntimeError("The joint interrupts the outside profile")

for y in (-59, -52.5, -45, -37.5, -30, -22.5, -15, -7.5, -1):
    for offset, expected, other in ((-0.1, left, right), (0.1, right, left)):
        x = seam(y) + offset
        point = Vector(x, y, height(x / width_scale, radius + 2.7) - 0.02)
        if not expected.isInside(point, 1e-6, False) or other.isInside(point, 1e-6, False):
            raise RuntimeError("The visible joint does not follow the requested wave")

doc = App.newDocument("WheelCoverBladeSplit", "Wheel Cover Blade Split")
for name, label, shape, color in (
    ("LeftHalf", "Left half (tongue)", left, (0.32, 0.60, 0.85)),
    ("RightHalf", "Right half (slot)", right, (0.90, 0.62, 0.27)),
):
    feature = doc.addObject("Part::Feature", name)
    feature.Label = label
    feature.Shape = shape
    if App.GuiUp:
        feature.ViewObject.ShapeColor = color
        feature.ViewObject.Visibility = True

generator = doc.addObject("App::TextDocument", "Generator")
generator.Label = "generator (split_wheel_cover.py)"
with open(__file__, encoding="utf-8") as script:
    generator.Text = script.read()
doc.recompute()
if App.GuiUp:
    Gui.activeDocument().activeView().viewAxonometric()
    Gui.activeDocument().activeView().fitAll()

for path, shape, angle in zip(outputs[1:], (left, right), (-90, 90)):
    printable = shape.copy()
    printable.rotate(Vector(0, 0, 0), Vector(1, 0, 0), angle)
    b = printable.BoundBox
    printable.translate(Vector(-b.XMin, -b.YMin, -b.ZMin))
    b = printable.BoundBox
    if b.XLength > 250 or b.YLength > 210 or b.ZLength > 220:
        raise RuntimeError("Part exceeds the Prusa MK4 build volume")
    mesh = MeshPart.meshFromShape(
        Shape=printable,
        LinearDeflection=0.025,
        AngularDeflection=math.radians(2),
        Relative=False,
    )
    if not mesh.isSolid():
        raise RuntimeError("Exported mesh is not closed: %s" % path)
    mesh.write(path)
    b = mesh.BoundBox
    print("EXPORTED", path, "dimensions", b.XLength, b.YLength, b.ZLength)
doc.saveAs(outputs[0])
print("SAVED", outputs[0])
