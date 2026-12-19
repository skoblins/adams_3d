"""Round-front D chanter with a flat horizontal-print back.

Native constrained sketches define an exact circular front and smooth rear blends to the hex
variant's contact strip. The fingered bore and all playing-hole centers are lengthened proportionally for an
80-cent-lower version. The optional split version uses a narrower dovetail to retain
printable walls inside the circular silhouette.
The circular collar filler is separate; PrintWhole contains the unsplit chanter.

Coordinates: chanter axis = +z. z = 0 is the bell end of the fingered bore, z = pipe_len its reed end.
Finger holes face -y ("front"); azimuth 180 deg is the back (thumb side, the print bed side).

Options (module globals take precedence over environment variables):
  CHANTER_PRESET     minor (default) | major | 7mm  -- initial parameter set
  CHANTER_OVERWRITE  1 to replace an existing chanter-D-medieval-round-back.FCStd
"""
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

DOC_NAME = "chanter_D_medieval_round_back"
FCSTD = os.path.join(_SCRIPT_DIR, "chanter-D-medieval-round-back.FCStd")
RELEASE_VERSION = "0.1.0"
PITCH_LOWERING_CENTS = 80.0
LENGTH_SCALE = 2 ** (PITCH_LOWERING_CENTS / 1200)
LABEL_TITLES = {name: f"D-flat {name}" for name in ("minor", "major", "7mm")}
HORN_SECTIONS = 16  # loft intervals per horn surface (fixed topology: edit and rebuild to change)
BARBS = 6           # barbs per plug
RELIEF_MIN = 0.02   # mm: smaller chimney differences are left alone

COMMON = dict(
    pipe_len=200.0, pipe_in_d=8.0, thickness_bottom=8.0, thickness_top=4.0,
    socket_len=15.0, socket_stopper_d=30.0, socket_start_offset=3.0,
    bag_plug_len=25.0, bag_plug_in_d=18.0, bag_plug_out_d=20.0, bag_plug_barb=1.0,
    horn_plug_len=15.0, horn_plug_out_d=20.0, horn_plug_barb=1.05,
    tuning_hole_pos=0.025, tuning_hole_d=1.0,
    cut_at=0.57, tenon_len=18.0, joint_thickness=3.2, joint_len_clearance=0.4,
    joint_back_half=2.0, joint_flank_angle=60.0, joint_roof_angle=45.0, joint_clearance=0.15,
    horn_len=85.0, horn_bend=80.0, horn_twist=90.0, horn_grow=1.25, horn_ovality=0.15,
    horn_in_ratio=0.95, horn_fit_clearance=0.8,
    hole_angle=(-20.0, 0.0, 0.0, 180.0, 0.0, 0.0, 0.0, 0.0, 180.0),
    display_horn_z=-40.0, display_horn_yaw=-90.0, print_gap=10.0, print_angle=38.0,
    collar_tip_trim=0.25,
)

PRESETS = {
    "minor": dict(
        notes=("d", "e", "f", "f#", "g", "a", "bb", "c", "d'"),
        hole_pos=(0.082, 0.273, 0.400, 0.483, 0.54, 0.69, 0.786, 0.878, 0.951),
        hole_d=(8.0, 8.0, 6.0, 6.0, 7.0, 7.0, 6.0, 6.0, 6.0),
    ),
    "major": dict(
        notes=("d", "e", "f", "f#", "g", "a", "b", "c", "d'"),
        hole_pos=(0.082, 0.273, 0.401, 0.483, 0.54, 0.69, 0.81, 0.878, 0.955),
        hole_d=(8.0, 8.0, 6.0, 6.0, 7.0, 7.0, 6.0, 6.0, 6.0),
    ),
    "7mm": dict(
        notes=("d", "e", "f", "f#", "g", "a", "b", "c", "d'"),
        pipe_len=198.0, pipe_in_d=7.0, thickness_top=3.5, thickness_bottom=8.75,
        bag_plug_in_d=15.0, bag_plug_out_d=19.0, socket_stopper_d=26.0, horn_plug_len=13.0,
        socket_start_offset=2.0, joint_back_half=1.5,
        hole_pos=(0.095, 0.245, 0.37, 0.41, 0.505, 0.66, 0.765, 0.87, 0.95),
        hole_d=tuple(7.0 * x / 8.0 for x in (5, 7, 5, 6, 7, 7, 6, 5, 5)),
    ),
}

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
    ("tuning_hole_pos", "Float", "Tuning", "Tuning-hole centre as a fraction of the fingered bore length, near the horn plug."),
    ("tuning_hole_d", "Length", "Tuning", "Tuning-hole diameter; the front-facing vent opens directly into the bore."),
    ("cut_at", "Float", "Joint", "Split height as a fraction of pipe_len."),
    ("tenon_len", "Length", "Joint", "Tenon length on the lower part."),
    ("joint_thickness", "Length", "Joint", "Wall between the bore and the roof flanks of the tenon = joint_thickness / 2."),
    ("joint_back_half", "Length", "Joint", "Half width of the flat back of the tenon (it lies in the back plane)."),
    ("joint_flank_angle", "Angle", "Joint", "Lower flank angle of the tenon from the back plane; 45 deg or more prints without overhang."),
    ("joint_roof_angle", "Angle", "Joint", "Roof flank angle of the tenon from the horizontal; 45 deg or more prints without overhang (45 gives the lowest roof)."),
    ("joint_clearance", "Length", "Joint", "Clearance per side between tenon and mortise."),
    ("joint_len_clearance", "Length", "Joint", "Extra mortise depth in the upper part."),
    ("horn_len", "Length", "Horn", "Horn length along its unbent axis."),
    ("horn_bend", "Angle", "Horn", "Total bend of the horn axis."),
    ("horn_twist", "Angle", "Horn", "Total twist of the oval cross-section."),
    ("horn_grow", "Float", "Horn", "Outer diameter growth: D = bottom_d * (1 + horn_grow * t), t = 0..1."),
    ("horn_ovality", "Float", "Horn", "Cross-section axes scale by (1 +/- horn_ovality * t)."),
    ("horn_in_ratio", "Float", "Horn", "Inner diameter at the mouth as a fraction of the outer one."),
    ("horn_fit_clearance", "Length", "Horn", "Added to the inner diameter along the whole horn (plug fit)."),
    ("display_top_lift", "Distance", "Display", "Upper part lift in the Assembled view."),
    ("display_horn_z", "Distance", "Display", "Horn mouth-socket height in the Assembled view."),
    ("display_horn_yaw", "Angle", "Display", "Horn rotation about the chanter axis in the Assembled view."),
    ("print_gap", "Length", "Display", "Gap between parts in the Print layout."),
    ("print_angle", "Angle", "Display", "Rotation of the one-piece chanter on the bed (PrintWhole). 20 to 50 deg fit a 250 x 210 mm bed; 38 leaves the largest margin."),
]

# (name, property type, expression, doc) -- read-only, recomputed from the parameters; order = dependency order
DERIVED = [
    ("bottom_d", "Length", "$pipe_in_d + 2 * $thickness_bottom", "Wall radius x 2 at the bell end."),
    ("cut_z", "Length", "$pipe_len * $cut_at", "Split height."),
    ("socket_start_z", "Length", "$pipe_len * $hole_8_pos + $socket_start_offset", "Socket flare start height."),
    ("top_z", "Length", "$pipe_len + $socket_len + $bag_plug_len", "Height of the bag plug end."),
    ("socket_top_z", "Length", "$pipe_len + $socket_len", "Height of the stopper."),
    ("half_width", "Length", "$socket_stopper_d / 2", "Half width at the circular stopper."),
    ("r_bottom", "Length", "$bottom_d / 2", "Circular front radius at the bell end."),
    ("r_top", "Length", "$pipe_in_d / 2 + $thickness_top", "Circular front radius at the reed end."),
    ("socket_h", "Length", "$pipe_len + $socket_len - $socket_start_z", "Flare height."),
    ("kink_z", "Length", "($r_bottom - $r_top + ($socket_stopper_d / 2 - $r_top) / $socket_h * $socket_start_z)"
                          " / (($socket_stopper_d / 2 - $r_top) / $socket_h + ($r_bottom - $r_top) / $pipe_len)",
     "Height where the flare overtakes the pipe taper."),
    ("joint_r_wall", "Length", "$pipe_in_d / 2 + $joint_thickness / 2", "Distance from the axis to the tenon roof flanks."),
    ("tenon_ya", "Length", "-$joint_r_wall / cos($joint_roof_angle)", "y of the tenon roof ridge."),
    ("tenon_yw", "Length", "($joint_back_half + $back_plane / tan($joint_flank_angle) + $tenon_ya / tan($joint_roof_angle))"
                           " / (1 / tan($joint_roof_angle) + 1 / tan($joint_flank_angle))", "y of the widest point of the tenon."),
    ("tenon_xw", "Length", "($tenon_yw - $tenon_ya) / tan($joint_roof_angle)", "Half width of the tenon at its widest."),
    ("mortise_hb", "Length", "$joint_back_half + $joint_clearance * tan($joint_flank_angle / 2)", "Half width of the mortise at its back."),
    ("mortise_ya", "Length", "$tenon_ya - $joint_clearance / cos($joint_roof_angle)", "y of the mortise roof ridge."),
    ("mortise_yw", "Length", "($joint_back_half + $joint_clearance / sin($joint_flank_angle) + $back_plane / tan($joint_flank_angle)"
                             " + $mortise_ya / tan($joint_roof_angle)) / (1 / tan($joint_roof_angle) + 1 / tan($joint_flank_angle))",
     "y of the widest point of the mortise."),
    ("mortise_xw", "Length", "($mortise_yw - $mortise_ya) / tan($joint_roof_angle)", "Half width of the mortise at its widest."),
]


def _opt(name, default):
    return str(globals().get(name, os.environ.get(name, default)))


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


def make_varset(doc, p):
    vs = doc.addObject("App::VarSet", "VarSet")
    vs.Label = "Parameters"
    for name, typ, group_, doc_str in PARAMS:
        vs.addProperty(f"App::Property{typ}", name, group_, doc_str)
        if name in p:
            setattr(vs, name, p[name])
    vs.setExpression("display_top_lift", ex("$tenon_len * 1.5"))
    for i, note in enumerate(p["notes"]):
        for key, typ, doc_str in (
            ("pos", "Float", "height as a fraction of pipe_len"),
            ("d", "Length", "diameter"),
            ("angle", "Angle", "azimuth around the axis (0 = front, 180 = back/thumb)"),
        ):
            name = f"hole_{i}_{key}"
            vs.addProperty(f"App::Property{typ}", name, "Holes", f"Hole {i} ({note}): {doc_str}.")
            setattr(vs, name, p[f"hole_{key}"][i])
    for name, typ, expr, doc_str in DERIVED:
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


def wall_radius(p, i):
    """Original round wall radius at hole i."""
    r0 = p["pipe_in_d"] / 2 + p["thickness_bottom"]
    r1 = p["pipe_in_d"] / 2 + p["thickness_top"]
    return r0 + (r1 - r0) * p["hole_pos"][i]


def hole_reliefs(p):
    """Back-hole reliefs for the retained flat back."""
    out = []
    for i in range(len(p["hole_pos"])):
        r, az = wall_radius(p, i), math.radians(p["hole_angle"][i])
        if math.cos(az - math.pi) > 0.5:
            diff = p["back_plane"] / math.cos(az - math.pi) - r
            if diff > RELIEF_MIN:
                out.append(("countersink", i, diff))
            elif diff < -RELIEF_MIN:
                out.append(("short", i, diff))
    return out


def round_back_station(doc, name, radius, z):
    """Circular front and degree-five rear blends, with the hex back-contact width.

    Pole spacing gives a vertical tangent at the circular sides. The broad sections use
    a 0.98 rear slope limit for print margin; delayed blends on narrower sections keep
    material around the mortise. Control-polygon slopes are checked before saving.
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


def make_chanter(doc, p, preset):
    n_holes = len(p["hole_pos"])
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
    holes = [feat(doc, "Part::Cylinder", f"Hole{i}",
                  Radius=f"$hole_{i}_d / 2", Height="$pipe_in_d + $thickness_bottom",
                  Placement=f"placement(vector(0 mm; 0 mm; $pipe_len * $hole_{i}_pos); rotation($hole_{i}_angle; 0; 90))")
             for i in range(n_holes)]
    holes.append(feat(doc, "Part::Cylinder", "TuningHole",
                      Radius="$tuning_hole_d / 2", Height="$pipe_in_d + $thickness_bottom",
                      Placement="placement(vector(0 mm; 0 mm; $pipe_len * $tuning_hole_pos); rotation(0; 0; 90))"))
    for kind, i, _diff in hole_reliefs(p):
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
    ])
    make_collar(doc, clipped, bores)
    unlabelled = boolean(doc, "Part::Cut", "ChanterUnlabelled", clipped, bores)
    return add_label(doc, unlabelled, LABEL_TITLES[preset], RELEASE_VERSION)


def make_collar(doc, body, bores):
    """Circular collar complement, with matching glue surfaces and clear acoustic voids."""
    radius = "($r_bottom + ($r_top - $r_bottom) * $kink_z / $pipe_len)"
    full = cone(doc, "CollarFull", radius,
                "$socket_stopper_d / 2", "$socket_top_z - $kink_z", "$kink_z")
    missing = boolean(doc, "Part::Cut", "CollarMissing", full, body)
    # The tangent ends have zero thickness; trim only their sub-mesh-tolerance feather tips.
    trim = feat(doc, "Part::Box", "CollarTrim", Length="400 mm", Width="400 mm",
                Height="$socket_top_z + 300 mm",
                Placement="placement(vector(-200 mm; $collar_tip_trim; -300 mm); rotation(0; 0; 0))")
    crescent = boolean(doc, "Part::Common", "CollarCrescent", missing, trim)
    return boolean(doc, "Part::Cut", "CollarFiller", crescent, bores)


def joint_profile(doc, name, ya, hb, xw, ym, yb):
    """Pentagonal "house" profile, every dimension an expression. Local frame: origin on the roof ridge
    (world y = ya), x symmetric, y towards the back. The widest points are (+-xw, ym), the flat back is
    2 * hb wide at yb."""
    import Part
    import Sketcher
    V = App.Vector
    sk = doc.addObject("Sketcher::SketchObject", name)
    sk.MapMode = "Deactivated"
    pts = [(0, 0), (8, 9), (3.5, 17), (-3.5, 17), (-8, 9)]
    sk.addGeometry([Part.LineSegment(V(*pts[i], 0), V(*pts[(i + 1) % 5], 0)) for i in range(5)], False)
    cons = [Sketcher.Constraint("Coincident", i, 2, (i + 1) % 5, 1) for i in range(5)]
    cons += [
        Sketcher.Constraint("Coincident", 0, 1, -1, 1),
        Sketcher.Constraint("Symmetric", 0, 2, 3, 2, -2),
        Sketcher.Constraint("Symmetric", 1, 2, 2, 2, -2),
    ]
    named = [("xw", ("DistanceX", -1, 1, 0, 2, 8.0), xw),
             ("ym", ("DistanceY", -1, 1, 0, 2, 9.0), ym),
             ("hb", ("DistanceX", -1, 1, 1, 2, 3.5), hb),
             ("yb", ("DistanceY", -1, 1, 1, 2, 17.0), yb)]
    first = len(cons)
    for _name, args, _expr in named:
        cons.append(Sketcher.Constraint(*args))
    sk.addConstraint(cons)
    for k, (cname, _args, expr) in enumerate(named):
        sk.renameConstraint(first + k, cname)
        sk.setExpression(f".Constraints.{cname}", ex(expr))
    sk.setExpression("Placement", ex(f"placement(vector(0 mm; {ya}; $cut_z); rotation(0; 0; 0))"))
    return sk


def prism(doc, name, sketch, length):
    o = doc.addObject("Part::Extrusion", name)
    o.Base, o.DirMode, o.Solid = sketch, "Normal", True
    o.setExpression("LengthFwd", ex(length))
    return o


def below_box(doc, name):
    return feat(doc, "Part::Box", name, Length="400 mm", Width="400 mm", Height="$cut_z + $horn_plug_len + 1 mm",
                Placement="placement(vector(-200 mm; -200 mm; -$horn_plug_len - 1 mm); rotation(0; 0; 0))")


def make_parts(doc, chanter):
    tenon_sk = joint_profile(doc, "TenonProfile", "$tenon_ya", "$joint_back_half", "$tenon_xw",
                             "$tenon_yw - $tenon_ya", "$back_plane - $tenon_ya")
    mortise_sk = joint_profile(doc, "MortiseProfile", "$mortise_ya", "$mortise_hb", "$mortise_xw",
                               "$mortise_yw - $mortise_ya", "$back_plane + $joint_clearance - $mortise_ya")
    tenon = prism(doc, "Tenon", tenon_sk, "$tenon_len")
    mortise = prism(doc, "Mortise", mortise_sk, "$tenon_len + $joint_len_clearance")
    bottom = boolean(doc, "Part::Common", "Bottom", chanter,
                     fuse(doc, "TenonKeep", [below_box(doc, "TenonBelow"), tenon]))
    top = boolean(doc, "Part::Cut", "Top", chanter,
                  fuse(doc, "MortiseKeep", [below_box(doc, "MortiseBelow"), mortise]))
    return bottom, top


def make_horn(doc):
    """Oval, bent and twisted horn lofted through HORN_SECTIONS + 1 sections per surface (unchanged from chanter-D-medieval).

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


def build(preset="minor"):
    p = dict(COMMON, **PRESETS[preset])
    # The normalized hole positions remain unchanged; scaling pipe_len therefore
    # scales every actual playing-hole centre and the complete fingered bore together.
    p["pipe_len"] *= LENGTH_SCALE
    p["back_plane"] = max(p["horn_plug_out_d"], p["bag_plug_out_d"]) / 2
    doc = App.newDocument(DOC_NAME)
    doc.Label = "chanter-D-medieval-round-back"
    doc.Comment = f"Initial parameters: preset '{preset}'. Generated by chanter_round_back_build.py."
    make_varset(doc, p)
    for kind, i, diff in hole_reliefs(p):
        print(f"hole {i}: {kind} ({diff:+.3f} mm chimney difference at the flat back)")
    bottom, top = make_parts(doc, make_chanter(doc, p, preset))
    horn = make_horn(doc)
    collar = doc.getObject("CollarFiller")
    parts = group(doc, "Parts", [bottom, top, horn, collar])
    assembled = group(doc, "Assembled", [
        link(doc, "AsmBottom", "asm-bottom", bottom, at_z("0 mm")),
        link(doc, "AsmTop", "asm-top", top, at_z("$display_top_lift")),
        link(doc, "AsmHorn", "asm-horn", horn,
             "placement(vector(0 mm; 0 mm; $display_horn_z); rotation($display_horn_yaw; 0; 180))"),
        link(doc, "AsmCollar", "asm-collar-filler", collar, at_z("$display_top_lift")),
    ])
    printed = group(doc, "Print", [
        link(doc, "PrintBottom", "chanter-bottom", bottom, lying("$horn_plug_len", "0 mm")),
        link(doc, "PrintTop", "chanter-top", top, lying("-$cut_z", "$socket_stopper_d + $print_gap")),
        link(doc, "PrintHorn", "horn", horn, at_z("0 mm", "-($bottom_d * (1 + $horn_grow) + $horn_len + $print_gap)")),
        link(doc, "PrintCollar", "chanter-collar-filler", doc.getObject("CollarFiller"),
             "placement(vector(-20 mm; -45 mm; $socket_top_z); rotation(0; 0; 180))"),
    ])
    # the whole chanter as one piece, lying on its back and turned on the bed; the shift puts the footprint in the +x, +y quadrant
    whole = group(doc, "PrintWhole", [
        link(doc, "PrintChanter", "chanter-whole", doc.getObject("Chanter"),
             "placement(vector($half_width * sin($print_angle); $half_width * cos($print_angle); 0 mm); rotation($print_angle; 0; 0)) * "
             + lying("$horn_plug_len", "0 mm")),
    ])
    gen = doc.addObject("App::TextDocument", "Generator")
    gen.Label = "generator (chanter_round_back_build.py)"
    with open(os.path.join(_SCRIPT_DIR, "chanter_round_back_build.py")) as f:
        gen.Text = f.read()
    doc.recompute()

    groups = (parts, assembled, printed, whole)
    for o in doc.Objects:
        if o not in groups and hasattr(o, "Visibility"):
            o.Visibility = o in assembled.Group
    if App.GuiUp:
        for o, rgb in ((bottom, (0.80, 0.55, 0.30)), (top, (0.70, 0.45, 0.25)),
                       (horn, (0.85, 0.75, 0.55)), (collar, (0.70, 0.45, 0.25))):
            o.ViewObject.ShapeAppearance = [App.Material(DiffuseColor=rgb)]
    return doc


def check(doc):
    title = doc.LabelFaces.Text.removesuffix(f", v{RELEASE_VERSION}")
    if title not in LABEL_TITLES.values():
        raise RuntimeError(f"unknown label title {title!r}")
    check_label(doc, title, RELEASE_VERSION)
    vs = doc.getObject("VarSet")
    preset = next((name for name in PRESETS if f"preset '{name}'" in doc.Comment), None)
    if preset is None:
        raise RuntimeError(f"cannot identify preset from document comment: {doc.Comment!r}")
    base = dict(COMMON, **PRESETS[preset])
    expected_pipe_len = base["pipe_len"] * LENGTH_SCALE
    if abs(vs.pipe_len.Value - expected_pipe_len) > 1e-6:
        raise RuntimeError(f"fingered bore length {vs.pipe_len.Value:.6f} != scaled target {expected_pipe_len:.6f} mm")
    for i, original_fraction in enumerate(PRESETS[preset]["hole_pos"]):
        actual_fraction = float(getattr(vs, f"hole_{i}_pos"))
        actual_z = vs.pipe_len.Value * actual_fraction
        expected_z = base["pipe_len"] * original_fraction * LENGTH_SCALE
        if abs(actual_fraction - original_fraction) > 1e-9 or abs(actual_z - expected_z) > 1e-6:
            raise RuntimeError(f"hole {i} centre is not proportionally scaled: z={actual_z:.6f}, expected {expected_z:.6f} mm")
    tuning = doc.getObject("TuningHole")
    expected_tuning_z = vs.pipe_len.Value * vs.tuning_hole_pos
    if abs(vs.tuning_hole_d.Value - 1.0) > 1e-9:
        raise RuntimeError(f"tuning hole diameter is {vs.tuning_hole_d.Value:g} mm, expected 1 mm")
    tune_box = tuning.Shape.BoundBox
    if abs((tune_box.ZMin + tune_box.ZMax) / 2 - expected_tuning_z) > 1e-6:
        raise RuntimeError("tuning hole is not at its parameterized position")
    axis = tuning.Placement.Rotation.multVec(App.Vector(0, 0, 1))
    if (axis - App.Vector(0, -1, 0)).Length > 1e-9:
        raise RuntimeError(f"tuning hole must face the printable front (-y), got {axis}")
    printed_axis = doc.PrintChanter.Placement.Rotation.multVec(axis)
    if printed_axis.z < 0.99:
        raise RuntimeError(f"tuning hole must face upward in print orientation, got {printed_axis}")
    first_hole_z = vs.pipe_len.Value * float(vs.hole_0_pos)
    if first_hole_z - expected_tuning_z <= (vs.tuning_hole_d.Value + vs.hole_0_d.Value) / 2:
        raise RuntimeError("tuning hole overlaps the lowest playing hole")
    if doc.Bores.Shape.common(tuning.Shape).Volume <= 0:
        raise RuntimeError("tuning hole does not open into the bore")
    for step in range(1, 21):
        y = -(vs.pipe_in_d.Value / 2 + vs.thickness_bottom.Value) * step / 20
        if doc.Chanter.Shape.isInside(App.Vector(0, y, expected_tuning_z), 1e-7, True):
            raise RuntimeError(f"tuning-hole path is obstructed at y={y:.3f} mm")
    bad = [o.Name for o in doc.Objects if {"Invalid", "Error"} & set(o.State)]
    if bad:
        raise RuntimeError(f"objects failed to recompute: {bad}")
    for name in ("RoundBell", "RoundKink", "RoundStopper"):
        station = doc.getObject(name)
        if not station.FullyConstrained:
            raise RuntimeError(f"{name}: profile is not fully constrained")
        rear = station.Geometry[0]
        poles = rear.getPoles()
        slopes = [(a.x - b.x) / (b.y - a.y) for a, b in zip(poles, poles[1:])]
        if min(slopes) < -1e-6 or max(slopes) > 1 + 1e-6:
            raise RuntimeError(f"{name}: rear slope outside the printable 0..1 range: {slopes}")
    for name in ("Bottom", "Top", "Horn", "CollarFiller"):
        s = doc.getObject(name).Shape
        if not s.isValid() or len(s.Solids) != 1:
            raise RuntimeError(f"{name}: valid={s.isValid()} solids={len(s.Solids)}")
        bb = s.optimalBoundingBox(False, False)
        print(f"{name:7s} volume {s.Volume:10.1f} mm3   z {bb.ZMin:7.2f} .. {bb.ZMax:7.2f}")


def main():
    preset = _opt("CHANTER_PRESET", "minor")
    if preset not in PRESETS:
        raise ValueError(f"unknown preset {preset!r}, choose one of {sorted(PRESETS)}")
    if os.path.exists(FCSTD) and _opt("CHANTER_OVERWRITE", "0") != "1":
        raise RuntimeError(f"{FCSTD} exists; pass --force to chanter-round-back.sh (CHANTER_OVERWRITE=1) to replace it")
    if DOC_NAME in App.listDocuments():
        App.closeDocument(DOC_NAME)
    doc = build(preset)
    check(doc)
    doc.saveAs(FCSTD)
    print(f"saved {FCSTD} (preset {preset})")
    return doc


if __name__ == "__main__":
    main()
