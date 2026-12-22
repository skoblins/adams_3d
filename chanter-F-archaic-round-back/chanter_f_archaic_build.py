"""Round-front, flat-back chanter in F, closed (archaic) fingering: C D E F G G# A# C' D'.

The body, collar filler, plugs and horn are those of chanter-D-medieval-round-back (8 mm cylindrical
bore). The playing-tested v0.0.2 CAD provides the eight hole positions, diameters, angles and bore
length. The axial dimensions are scaled for an 80-cent reduction, the lowest hole is reduced and
shifted towards the reed, and a 2.5 mm through tuning vent is added. The collar filler prints separately.
The A# hole moves 2 mm toward the reed and is enlarged to 7 mm; the F hole moves 1 mm and is internally undercut.
The undercut blends into the bore below its roof to avoid an abrupt unsupported shelf.
The C' hole moves 2 mm toward the bell and is enlarged to 6 mm; the lowest D hole moves another 1 mm toward the reed.
The bell end extends 3 mm, the F hole moves 1 mm toward it, and the tuning vent moves 3 mm toward it.
The lowest D hole moves 2 mm toward the reed, the F hole grows to 7 mm, and C' moves 1.5 mm toward the bell.
The E hole moves 1 mm toward the reed.
The F tonic throat is 6 mm. A 1 mm, 45-degree bevel clears the reed at the 8 mm bore entry.

Coordinates: chanter axis = +z. z = 0 is the bell end of the fingered bore, z = pipe_len its reed end.
Finger holes face -y ("front"); azimuth 180 deg is the back (thumb side, the print bed side).

Options (module globals take precedence over environment variables):
  CHANTER_OVERWRITE  1 to replace an existing chanter-F-archaic-round-back.FCStd
"""
import json
import hashlib
import math
import os
import sys

import FreeCAD as App

try:
    _SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:
    _SCRIPT_DIR = os.getcwd()

sys.path.insert(0, os.path.join(_SCRIPT_DIR, "..", "libraries"))
from chanter_label import add_label, check_label

DOC_NAME = "chanter_F_archaic_round_back"
FCSTD = os.path.join(_SCRIPT_DIR, "chanter-F-archaic-round-back.FCStd")
DESIGN = os.path.join(_SCRIPT_DIR, "design.json")
REFERENCE = os.path.join(_SCRIPT_DIR, "reference-v0.0.2.FCStd")
REFERENCE_SHA256 = "bcb4172c6ea871ce0ecf16706edc5bcc282724f9f4b28228aa754b76918a5549"
RELEASE_VERSION = "0.17.0"
AXIAL_SCALE = 2 ** (80.0 / 1200.0)
LOWEST_HOLE_SHIFT_MM = 1.705274
BELL_EXTENSION_MM = 3.0
HORN_SECTIONS = 16  # loft intervals per horn surface (fixed topology: edit and rebuild to change)
BARBS = 6           # barbs per plug
RELIEF_MIN = 0.02   # mm: smaller chimney differences are left alone

COMMON = dict(
    thickness_bottom=8.0, thickness_top=4.0,
    socket_len=15.0, socket_stopper_d=30.0, socket_start_offset=3.0,
    bag_plug_len=25.0, bag_plug_in_d=18.0, bag_plug_out_d=20.0, bag_plug_barb=1.0,
    horn_plug_len=15.0, horn_plug_out_d=20.0, horn_plug_barb=1.05,
    horn_len=85.0, horn_bend=80.0, horn_twist=90.0, horn_grow=1.25, horn_ovality=0.15,
    horn_in_ratio=0.95, horn_fit_clearance=0.8,
    display_horn_z=-40.0, display_horn_yaw=-90.0, print_gap=10.0, print_angle=38.0,
    collar_tip_trim=0.25,
)

# (name, property type, group, doc)
PARAMS = [
    ("pipe_len", "Length", "Pipe", "Fingered bore section: bell end (z=0) to the reed socket."),
    ("pipe_in_d", "Length", "Pipe", "Bore diameter."),
    ("thickness_bottom", "Length", "Pipe", "Wall thickness at the bell end of the circular front."),
    ("thickness_top", "Length", "Pipe", "Wall thickness at the reed end."),
    ("back_plane", "Length", "Back", "Distance from the bore axis to the flat back, the print bed side. Equals the plug radius."),
    ("socket_len", "Length", "Reed socket", "Socket length above pipe_len."),
    ("socket_stopper_d", "Length", "Reed socket", "Circular collar diameter at the stopper."),
    ("socket_start_offset", "Distance", "Reed socket", "Socket flare starts this far above the top hole centre."),
    ("collar_tip_trim", "Length", "Reed socket", "Trim unprintable tangent feather edges this far behind the circular sides."),
    ("bag_plug_len", "Length", "Bag plug", "Length of the plug into the bag stock."),
    ("bag_plug_in_d", "Length", "Bag plug", "Plug inner diameter; also the reed seat bore from z=pipe_len up."),
    ("bag_plug_out_d", "Length", "Bag plug", "Plug outer diameter."),
    ("bag_plug_barb", "Float", "Bag plug", "Barb top diameter = bag_plug_out_d * bag_plug_barb (1 = no barbs)."),
    ("horn_plug_len", "Length", "Horn plug", "Length of the plug below z=0 that carries the horn."),
    ("horn_plug_out_d", "Length", "Horn plug", "Plug outer diameter (bore = pipe_in_d)."),
    ("horn_plug_barb", "Float", "Horn plug", "Barb top diameter = horn_plug_out_d * horn_plug_barb (1 = no barbs); clipped by the back plane."),
    ("horn_len", "Length", "Horn", "Horn length along its unbent axis."),
    ("horn_bend", "Angle", "Horn", "Total bend of the horn axis."),
    ("horn_twist", "Angle", "Horn", "Total twist of the oval cross-section."),
    ("horn_grow", "Float", "Horn", "Outer diameter growth: D = bottom_d * (1 + horn_grow * t), t = 0..1."),
    ("horn_ovality", "Float", "Horn", "Cross-section axes scale by (1 +/- horn_ovality * t)."),
    ("horn_in_ratio", "Float", "Horn", "Inner diameter at the mouth as a fraction of the outer one."),
    ("horn_fit_clearance", "Length", "Horn", "Added to the inner diameter along the whole horn (plug fit)."),
    ("display_horn_z", "Distance", "Display", "Horn mouth-socket height in the Assembled view."),
    ("display_horn_yaw", "Angle", "Display", "Horn rotation about the chanter axis in the Assembled view."),
    ("print_gap", "Length", "Display", "Gap between parts in the Print layout."),
    ("print_angle", "Angle", "Display", "Rotation of the one-piece chanter on the bed. 20 to 50 deg fit a 250 x 210 mm bed; 38 leaves the largest margin."),
]


def derived(top_hole):
    """(name, property type, expression, doc) -- read-only, recomputed from the parameters; order = dependency order."""
    return [
        ("bottom_d", "Length", "$pipe_in_d + 2 * $thickness_bottom", "Wall radius x 2 at the bell end."),
        ("socket_start_z", "Length", f"$pipe_len * $hole_{top_hole}_pos + $socket_start_offset", "Socket flare start height."),
        ("top_z", "Length", "$pipe_len + $socket_len + $bag_plug_len", "Height of the bag plug end."),
        ("socket_top_z", "Length", "$pipe_len + $socket_len", "Height of the stopper."),
        ("half_width", "Length", "$socket_stopper_d / 2", "Half width at the circular stopper."),
        ("r_bottom", "Length", f"$bottom_d / 2 + ($thickness_bottom - $thickness_top) * {BELL_EXTENSION_MM} mm / ($pipe_len - {BELL_EXTENSION_MM} mm)", "Circular front radius extended along the original taper."),
        ("r_top", "Length", "$pipe_in_d / 2 + $thickness_top", "Circular front radius at the reed end."),
        ("socket_h", "Length", "$pipe_len + $socket_len - $socket_start_z", "Flare height."),
        ("kink_z", "Length", "($r_bottom - $r_top + ($socket_stopper_d / 2 - $r_top) / $socket_h * $socket_start_z)"
                              " / (($socket_stopper_d / 2 - $r_top) / $socket_h + ($r_bottom - $r_top) / $pipe_len)",
         "Height where the flare overtakes the pipe taper."),
    ]


def _opt(name, default):
    return str(globals().get(name, os.environ.get(name, default)))


def load_design(path=DESIGN):
    with open(path) as f:
        design = json.load(f)
    holes = design["holes"]
    if [h["index"] for h in holes] != list(range(8)):
        raise ValueError("design.json: expected eight ordered hole descriptions")
    with open(REFERENCE, "rb") as f:
        if hashlib.sha256(f.read()).hexdigest() != REFERENCE_SHA256:
            raise ValueError("the tested v0.0.2 CAD reference has changed")
    reference = App.openDocument(REFERENCE)
    try:
        v = reference.VarSet
        number = lambda q: float(getattr(q, "Value", q))
        previous_len = number(v.pipe_len) * AXIAL_SCALE
        design["pipe_len_mm"] = previous_len + BELL_EXTENSION_MM
        design["pipe_in_d_mm"] = number(v.pipe_in_d)
        for h in holes:
            i = h["index"]
            z = number(getattr(v, f"hole_{i}_pos")) * previous_len
            h["diameter_mm"] = number(getattr(v, f"hole_{i}_d"))
            h["angle_deg"] = number(getattr(v, f"hole_{i}_angle"))
            if i == 0:
                z += LOWEST_HOLE_SHIFT_MM
                h["diameter_mm"] = 7.0
            if i in (2, 5, 6):
                h["diameter_mm"] = {2: 6.0, 5: 7.0, 6: 6.0}[i]
            z += {0: 1.0, 2: 1.0, 5: 2.0, 6: -2.0}.get(i, 0.0)
            z += BELL_EXTENSION_MM - (1.0 if i == 2 else 0.0)
            z += {0: 2.0, 1: 1.0, 2: -0.5, 6: -2.0}.get(i, 0.0)
            h["pos"] = z / design["pipe_len_mm"]
            h["z_mm"] = h["pos"] * design["pipe_len_mm"]
            r_bottom = number(v.r_bottom) + (number(v.r_bottom) - number(v.r_top)) * BELL_EXTENSION_MM / previous_len
            h["chimney_mm"] = (r_bottom + (number(v.r_top) - r_bottom)
                               * h["pos"] - design["pipe_in_d_mm"] / 2)
    finally:
        App.closeDocument(reference.Name)
    if any(b["z_mm"] <= a["z_mm"] for a, b in zip(holes, holes[1:])):
        raise ValueError("reference CAD: holes must ascend from the bell")
    return design


def ex(expr):
    return expr.replace("$", "VarSet.")


def at_z(z, x="0 mm"):
    return f"placement(vector({x}; 0 mm; {z}); rotation(0; 0; 0))"


def _print_rotation():
    """Chanter (x, y, z) -> print (z, -x, -y): axis along the bed, back (+y) down, front up."""
    ypr = App.Rotation(App.Matrix(0, 0, 1, 0, -1, 0, 0, 0, 0, -1, 0, 0, 0, 0, 0, 1)).getYawPitchRoll()
    probe = App.Placement(App.Vector(), App.Rotation(*ypr)).multVec(App.Vector(1, 2, 3))
    assert (probe - App.Vector(3, -1, -2)).Length < 1e-9, probe
    return ypr


def lying(x, y):
    yaw, pitch, roll = _print_rotation()
    return f"placement(vector({x}; {y}; $back_plane); rotation({yaw:.6g}; {pitch:.6g}; {roll:.6g}))"


def feat(doc, typ, name, **exprs):
    o = doc.addObject(typ, name)
    for prop, e in exprs.items():
        o.setExpression(prop, ex(e))
    return o


def cyl(doc, name, r, h, z):
    return feat(doc, "Part::Cylinder", name, Radius=r, Height=h, Placement=at_z(z))


def cone(doc, name, r1, r2, h, z):
    return feat(doc, "Part::Cone", name, Radius1=r1, Radius2=r2, Height=h, Placement=at_z(z))


def boolean(doc, typ, name, base, tool):
    o = doc.addObject(typ, name)
    o.Base, o.Tool, o.Refine = base, tool, True
    return o


def fuse(doc, name, shapes):
    o = doc.addObject("Part::MultiFuse", name)
    o.Shapes, o.Refine = shapes, True
    return o


def make_varset(doc, p, design):
    vs = doc.addObject("App::VarSet", "VarSet")
    vs.Label = "Parameters"
    for name, typ, group_, doc_str in PARAMS:
        vs.addProperty(f"App::Property{typ}", name, group_, doc_str)
        if name in p:
            setattr(vs, name, p[name])
    for h in design["holes"]:
        i, note = h["index"], h["note"]
        for key, typ, value, doc_str in (
            ("pos", "Float", h["pos"], "height as a fraction of pipe_len"),
            ("d", "Length", h["diameter_mm"], "diameter"),
            ("angle", "Angle", h["angle_deg"], "azimuth around the axis (0 = front, 180 = back/thumb)"),
        ):
            name = f"hole_{i}_{key}"
            vs.addProperty(f"App::Property{typ}", name, "Holes", f"Hole {i} ({note}): {doc_str}.")
            setattr(vs, name, value)
    for name, typ, expr, doc_str in derived(len(design["holes"]) - 1):
        vs.addProperty(f"App::Property{typ}", name, "Derived", doc_str)
        vs.setExpression(name, ex(expr))
        vs.setEditorMode(name, 1)
    return vs


def plug_with_barbs(doc, prefix, out_d, length, barb, z0):
    parts = [cyl(doc, prefix, f"{out_d} / 2", length, z0)]
    for i in range(BARBS):
        parts.append(cone(doc, f"{prefix}Barb{i}", f"{out_d} / 2", f"{out_d} * {barb} / 2",
                          f"{length} / {2 * BARBS}", f"{z0} + {length} * {i} / {BARBS}"))
    return parts


def hole_reliefs(p, design):
    """Countersinks that restore the circular-wall chimney of back holes under the flat back."""
    out = []
    r1 = p["pipe_in_d"] / 2 + p["thickness_top"]
    r0 = (p["pipe_in_d"] / 2 + p["thickness_bottom"]
          + (p["thickness_bottom"] - p["thickness_top"]) * BELL_EXTENSION_MM
          / (p["pipe_len"] - BELL_EXTENSION_MM))
    for h in design["holes"]:
        r, az = r0 + (r1 - r0) * h["pos"], math.radians(h["angle_deg"])
        if math.cos(az - math.pi) > 0.5:
            diff = p["back_plane"] / math.cos(az - math.pi) - r
            if diff > RELIEF_MIN:
                out.append(("countersink", h["index"], diff))
            elif diff < -RELIEF_MIN:
                out.append(("short", h["index"], diff))
    return out


def round_back_station(doc, name, radius, z):
    """Circular front and degree-five rear blends, with the hex back-contact width.

    Pole spacing gives a vertical tangent at the circular sides. The broad sections use
    a 0.98 rear slope limit for print margin. Control-polygon slopes are checked before saving.
    """
    import Part
    import Sketcher
    V = App.Vector
    sk = doc.addObject("Sketcher::SketchObject", name)
    sk.MapMode = "Deactivated"
    r, b = 15.0, 10.0
    h = (r + b) / (2 * math.sqrt(3))
    delta = r - h
    gap = f"(({radius}) - (({radius}) + $back_plane) / (2 * sqrt(3)))"
    late = f"max(0 mm; {gap} - $back_plane * 0.392)"
    xexpr = [radius, radius, f"({radius}) - {late} / 2",
             f"({radius}) - {late}", f"({radius}) - max({gap} / 2; {gap} - $back_plane * 0.196)",
             f"(({radius}) + $back_plane) / (2 * sqrt(3))"]
    late_num = max(0, delta - b * 0.392)
    xs = [r, r, r - late_num / 2, r - late_num, r - max(delta / 2, delta - b * 0.196), h]
    endpoints = []
    for side in (1, -1):
        poles = [V(side * x, b * i / 5) for i, x in enumerate(xs)]
        curve = Part.BSplineCurve()
        curve.buildFromPolesMultsKnots(poles, [6, 6], [0, 1], False, 5)
        index = sk.addGeometry(curve, False)
        first = sk.GeometryCount
        sk.exposeInternalGeometry(index)
        for i in range(6):
            pole = first + i
            c = sk.addConstraint(Sketcher.Constraint("DistanceX", pole, 3, poles[i].x))
            cname = f"{'right' if side == 1 else 'left'}_x{i}"
            sk.renameConstraint(c, cname)
            sk.setExpression(f".Constraints.{cname}", ex(f"{side} * ({xexpr[i]})"))
            if i == 0:
                sk.addConstraint(Sketcher.Constraint("PointOnObject", pole, 3, -1))
            else:
                c = sk.addConstraint(Sketcher.Constraint("DistanceY", pole, 3, poles[i].y))
                cname = f"{'right' if side == 1 else 'left'}_y{i}"
                sk.renameConstraint(c, cname)
                sk.setExpression(f".Constraints.{cname}", ex(f"$back_plane * {i} / 5"))
        endpoints.append(index)
    right, left = endpoints
    arc = sk.addGeometry(Part.ArcOfCircle(Part.Circle(V(), V(0, 0, 1), r), math.pi, 2 * math.pi), False)
    back = sk.addGeometry(Part.LineSegment(V(h, b), V(-h, b)), False)
    sk.addConstraint([
        Sketcher.Constraint("Coincident", arc, 1, left, 1),
        Sketcher.Constraint("Coincident", arc, 2, right, 1),
        Sketcher.Constraint("PointOnObject", arc, 3, -1),
        Sketcher.Constraint("Coincident", back, 1, right, 2),
        Sketcher.Constraint("Coincident", back, 2, left, 2),
    ])
    sk.setExpression("Placement", ex(at_z(z)))
    return sk


def make_chanter(doc, p, design):
    stations = [
        round_back_station(doc, "RoundBell", "$r_bottom", "0 mm"),
        round_back_station(doc, "RoundKink", "($r_bottom + ($r_top - $r_bottom) * $kink_z / $pipe_len)", "$kink_z"),
        round_back_station(doc, "RoundStopper", "$socket_stopper_d / 2", "$socket_top_z"),
    ]
    body = doc.addObject("Part::Loft", "RoundBody")
    body.Sections, body.Solid, body.Ruled, body.Closed = stations, True, True, False

    r_at = lambda i: f"($r_bottom + ($r_top - $r_bottom) * $hole_{i}_pos)"
    place = lambda i: (f"placement(vector(0 mm; 0 mm; $pipe_len * $hole_{i}_pos); rotation($hole_{i}_angle; 0; 90))"
                       f" * placement(vector(0 mm; 0 mm; {r_at(i)}); rotation(0; 0; 0))")
    holes = [feat(doc, "Part::Cylinder", f"Hole{h['index']}",
                  Radius=f"$hole_{h['index']}_d / 2", Height="$pipe_in_d + $thickness_bottom",
                  Placement=f"placement(vector(0 mm; 0 mm; $pipe_len * $hole_{h['index']}_pos); "
                            f"rotation($hole_{h['index']}_angle; 0; 90))")
             for h in design["holes"]]
    holes.append(feat(doc, "Part::Cone", "UndercutLeadIn2",
                      Radius1="$hole_2_d / 2", Radius2="$hole_2_d / 2 + 1.01 mm",
                      Height="$pipe_in_d / 2 + 0.01 mm",
                      Placement="placement(vector(0 mm; 0 mm; $pipe_len * $hole_2_pos); "
                                "rotation($hole_2_angle; 0; 90))"))
    holes.append(feat(doc, "Part::Cone", "Undercut2",
                      Radius1="$hole_2_d / 2 + 1 mm", Radius2="$hole_2_d / 2",
                      Height="1 mm",
                      Placement="placement(vector(0 mm; 0 mm; $pipe_len * $hole_2_pos); "
                                "rotation($hole_2_angle; 0; 90)) * "
                                "placement(vector(0 mm; 0 mm; $pipe_in_d / 2); rotation(0; 0; 0))"))
    holes.append(feat(doc, "Part::Cylinder", "TuningHole", Radius="1.25 mm",
                      Height="$pipe_in_d + $thickness_bottom",
                      Placement="placement(vector(0 mm; 0 mm; 3 mm); rotation(0; 0; 90))"))
    holes.append(feat(doc, "Part::Cylinder", "TuningHoleBack", Radius="1.25 mm",
                      Height="$back_plane + 1 mm",
                      Placement="placement(vector(0 mm; 0 mm; 3 mm); rotation(0; 0; -90))"))
    for kind, i, _diff in hole_reliefs(p, design):
        if kind == "countersink":
            depth = f"($back_plane - {r_at(i)} + 0.3 mm)"
            holes.append(feat(doc, "Part::Cone", f"Relief{i}", Radius1=f"$hole_{i}_d / 2",
                              Radius2=f"$hole_{i}_d / 2 + {depth}", Height=depth, Placement=place(i)))
    holed = boolean(doc, "Part::Cut", "RoundHoled", body, fuse(doc, "Holes", holes))
    bag = plug_with_barbs(doc, "BagPlug", "$bag_plug_out_d", "$bag_plug_len", "$bag_plug_barb", "($pipe_len + $socket_len)")
    horn = plug_with_barbs(doc, "HornPlug", "$horn_plug_out_d", "$horn_plug_len", "$horn_plug_barb", "(-$horn_plug_len)")
    outer = fuse(doc, "ChanterOuter", [holed] + bag + horn)
    clip = feat(doc, "Part::Box", "BackClip", Length="400 mm", Width="$back_plane + 200 mm", Height="800 mm",
                Placement="placement(vector(-200 mm; -200 mm; -300 mm); rotation(0; 0; 0))")
    clipped = boolean(doc, "Part::Common", "ChanterClipped", outer, clip)
    bores = fuse(doc, "Bores", [
        cyl(doc, "Bore", "$pipe_in_d / 2", "$top_z + $horn_plug_len + 2 mm", "-$horn_plug_len - 1 mm"),
        cyl(doc, "ReedSeat", "$bag_plug_in_d / 2", "$socket_len + $bag_plug_len + 1 mm", "$pipe_len"),
        # Overlap into the reed seat avoids a coincident end face in the bore union.
        cone(doc, "ReedEntryBevel", "$pipe_in_d / 2", "$pipe_in_d / 2 + 1.001 mm",
             "1.001 mm", "$pipe_len - 1 mm"),
    ])
    make_collar(doc, clipped, bores)
    unlabelled = boolean(doc, "Part::Cut", "ChanterUnlabelled", clipped, bores)
    return add_label(doc, unlabelled, "archaic F", RELEASE_VERSION)


def make_collar(doc, body, bores):
    """Circular collar complement, with matching glue surfaces and clear acoustic voids."""
    # The cone sits 1 um inside the chanter's circular front: a coincident front surface makes
    # the cut ill-conditioned (it randomly drops a sliver or returns the uncut cone).
    radius = "($r_bottom + ($r_top - $r_bottom) * $kink_z / $pipe_len - 0.001 mm)"
    full = cone(doc, "CollarFull", radius,
                "$socket_stopper_d / 2 - 0.001 mm", "$socket_top_z - $kink_z", "$kink_z")
    missing = boolean(doc, "Part::Cut", "CollarMissing", full, body)
    # The tangent ends have zero thickness; trim only their sub-mesh-tolerance feather tips.
    trim = feat(doc, "Part::Box", "CollarTrim", Length="400 mm", Width="400 mm",
                Height="$socket_top_z + 300 mm",
                Placement="placement(vector(-200 mm; $collar_tip_trim; -300 mm); rotation(0; 0; 0))")
    crescent = boolean(doc, "Part::Common", "CollarCrescent", missing, trim)
    return boolean(doc, "Part::Cut", "CollarFiller", crescent, bores)


def make_horn(doc):
    """Oval, bent and twisted horn lofted through HORN_SECTIONS + 1 sections per surface.

    Each section is a circle stretched by a non-uniform Part::Scale: the result is a B-spline
    ellipse, which OCC lofts reliably at any twist (analytic ellipses fail beyond ~90 deg).
    """
    lofts = {}
    for kind in ("Outer", "Inner"):
        sections = []
        for i in range(HORN_SECTIONS + 1):
            t = f"{i / HORN_SECTIONS:.6g}"
            a, c, z = f"$horn_bend * {t}", f"$horn_twist * {t}", f"$horn_len * {t}"
            d_out = f"$bottom_d * (1 + $horn_grow * {t})"
            d = d_out if kind == "Outer" else \
                f"((1 - {t}) * $horn_plug_out_d + {t} * {d_out} * $horn_in_ratio + $horn_fit_clearance)"
            circle = feat(doc, "Part::Circle", f"Horn{kind}Circle{i}", Radius=f"{d} / 2")
            section = feat(
                doc, "Part::Scale", f"Horn{kind}{i}",
                XScale=f"1 + $horn_ovality * {t}",
                YScale=f"1 - $horn_ovality * {t}",
                Placement=f"placement(vector(0 mm; 0 mm; 0 mm); rotation({c}; 0; {a})) * "
                          f"placement(vector(0 mm; {z} * sin({a}); {z}); rotation(0; 0; 0))")
            section.Base, section.Uniform = circle, False
            sections.append(section)
        loft = doc.addObject("Part::Loft", f"Horn{kind}Loft")
        loft.Sections, loft.Solid, loft.Ruled, loft.Closed = sections, True, False, False
        lofts[kind] = loft
    return boolean(doc, "Part::Cut", "Horn", lofts["Outer"], lofts["Inner"])


def link(doc, name, label, target, placement):
    lk = doc.addObject("App::Link", name)
    lk.setLink(target)
    lk.Label = label
    lk.setExpression("Placement", ex(placement))
    return lk


def group(doc, name, members):
    g = doc.addObject("App::DocumentObjectGroup", name)
    g.Group = members
    return g


def build(design):
    p = dict(COMMON, pipe_len=design["pipe_len_mm"], pipe_in_d=design["pipe_in_d_mm"])
    p["back_plane"] = max(p["horn_plug_out_d"], p["bag_plug_out_d"]) / 2
    doc = App.newDocument(DOC_NAME)
    doc.Label = "chanter-F-archaic-round-back"
    doc.Comment = "Scaled from tested v0.0.2 CAD. Generated by chanter_f_archaic_build.py."
    make_varset(doc, p, design)
    for kind, i, diff in hole_reliefs(p, design):
        print(f"hole {i}: {kind} ({diff:+.3f} mm chimney difference at the flat back)")
    chanter = make_chanter(doc, p, design)
    horn = make_horn(doc)
    collar = doc.getObject("CollarFiller")
    parts = group(doc, "Parts", [chanter, horn, collar])
    assembled = group(doc, "Assembled", [
        link(doc, "AsmChanter", "asm-chanter", chanter, at_z("0 mm")),
        link(doc, "AsmHorn", "asm-horn", horn,
             "placement(vector(0 mm; 0 mm; $display_horn_z); rotation($display_horn_yaw; 0; 180))"),
        link(doc, "AsmCollar", "asm-collar-filler", collar, at_z("0 mm")),
    ])
    # the chanter lies on its back, turned on the bed; the shift puts its footprint in the +x, +y quadrant
    printed = group(doc, "Print", [
        link(doc, "PrintChanter", "chanter-whole", chanter,
             "placement(vector($half_width * sin($print_angle); $half_width * cos($print_angle); 0 mm); rotation($print_angle; 0; 0)) * "
             + lying("$horn_plug_len", "0 mm")),
        link(doc, "PrintCollar", "chanter-collar-filler", collar,
             "placement(vector(-20 mm; -45 mm; $socket_top_z); rotation(0; 0; 180))"),
        link(doc, "PrintHorn", "horn", horn, at_z("0 mm", "-($bottom_d * (1 + $horn_grow) + $horn_len + $print_gap)")),
    ])
    gen = doc.addObject("App::TextDocument", "Generator")
    gen.Label = "generator (chanter_f_archaic_build.py)"
    with open(os.path.join(_SCRIPT_DIR, "chanter_f_archaic_build.py")) as f:
        gen.Text = f.read()
    doc.recompute()

    groups = (parts, assembled, printed)
    for o in doc.Objects:
        if o not in groups and hasattr(o, "Visibility"):
            o.Visibility = o in assembled.Group
    if App.GuiUp:
        for o, rgb in ((chanter, (0.80, 0.55, 0.30)), (horn, (0.85, 0.75, 0.55)), (collar, (0.70, 0.45, 0.25))):
            o.ViewObject.ShapeAppearance = [App.Material(DiffuseColor=rgb)]
    return doc


def check(doc):
    check_label(doc, "archaic F", RELEASE_VERSION)
    bad = [o.Name for o in doc.Objects if {"Invalid", "Error"} & set(o.State)]
    if bad:
        raise RuntimeError(f"objects failed to recompute: {bad}")
    for name in ("RoundBell", "RoundKink", "RoundStopper"):
        station = doc.getObject(name)
        if not station.FullyConstrained:
            raise RuntimeError(f"{name}: profile is not fully constrained")
        poles = station.Geometry[0].getPoles()
        slopes = [(a.x - b.x) / (b.y - a.y) for a, b in zip(poles, poles[1:])]
        if min(slopes) < -1e-6 or max(slopes) > 1 + 1e-6:
            raise RuntimeError(f"{name}: rear slope outside the printable 0..1 range: {slopes}")
    for name in ("Chanter", "Horn", "CollarFiller"):
        s = doc.getObject(name).Shape
        if not s.isValid() or len(s.Solids) != 1:
            raise RuntimeError(f"{name}: valid={s.isValid()} solids={len(s.Solids)}")
        bb = s.optimalBoundingBox(False, False)
        print(f"{name:12s} volume {s.Volume:10.1f} mm3   z {bb.ZMin:7.2f} .. {bb.ZMax:7.2f}")


def main():
    design = load_design()
    if os.path.exists(FCSTD) and _opt("CHANTER_OVERWRITE", "0") != "1":
        raise RuntimeError(f"{FCSTD} exists; pass --force to chanter-f-archaic.sh (CHANTER_OVERWRITE=1) to replace it")
    if DOC_NAME in App.listDocuments():
        App.closeDocument(DOC_NAME)
    doc = build(design)
    check(doc)
    doc.saveAs(FCSTD)
    print(f"saved {FCSTD}")
    return doc


if __name__ == "__main__":
    try:
        main()
    except Exception as e:                 # freecadcmd -c would exit 0 after an uncaught exception
        import sys
        print(f"BUILD FAILED: {type(e).__name__}: {e}")
        sys.stdout.flush()
        os._exit(1)
