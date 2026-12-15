"""Round-front D chanter with a flat back and a conical (tapered) fingered bore, printed in one piece.

The exterior, collar filler and horn match chanter-D-medieval-round-back (minor preset) and do not depend
on the bore: fixed outer diameters at the bell and reed ends replace the bore-relative wall thickness.
The fingered bore is a cone from bore_bell_d (z = 0) to bore_reed_d (z = pipe_len). Hole diameters are
ratios of the local bore diameter. pipe_len, the bore and the holes (absolute heights in mm) come from
design.json in this folder; the outer taper runs from outer_bottom_d to outer_top_d over pipe_len, and the
reed socket, collar, plugs and horn are the same for every pipe_len.

Coordinates: chanter axis = +z. z = 0 is the bell end of the fingered bore, z = pipe_len its reed end.
Finger holes face -y ("front"); azimuth 180 deg is the back (thumb side, the print bed side).

Options (module globals take precedence over environment variables):
  CHANTER_PRESET     preset name from design.json (default: its "default_preset")
  CHANTER_OVERWRITE  1 to replace an existing chanter-D-conical-bore.FCStd
"""
import json
import math
import os
import sys

import FreeCAD as App

try:
    _SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:
    _SCRIPT_DIR = os.getcwd()

sys.path.insert(0, os.path.join(_SCRIPT_DIR, "..", "libraries"))
from chanter_label import add_label, check_label, select_label

DOC_NAME = "chanter_D_conical_bore"
FCSTD = os.path.join(_SCRIPT_DIR, "chanter-D-conical-bore.FCStd")
RELEASE_VERSION = "0.0.0"
DESIGN = os.path.join(_SCRIPT_DIR, "design.json")
HORN_SECTIONS = 16    # loft intervals per horn surface (fixed topology: edit and rebuild to change)
BARBS = 6             # barbs per plug
BORE_OVERLAP = 0.01   # mm: BellBore reaches this far into the cone bore so the fuse is clean
N_HOLES = 9
NOTES = ("d", "e", "f", "f#", "g", "a", "bb", "c", "d'")

COMMON = dict(
    outer_bottom_d=24.0, outer_top_d=16.0,
    socket_len=15.0, socket_stopper_d=30.0, socket_flare_len=21.8,
    bag_plug_len=25.0, bag_plug_in_d=18.0, bag_plug_out_d=20.0, bag_plug_barb=1.0,
    horn_plug_len=15.0, horn_plug_out_d=20.0, horn_plug_barb=1.05,
    horn_len=85.0, horn_bend=80.0, horn_twist=90.0, horn_grow=1.25, horn_ovality=0.15,
    horn_in_ratio=0.95, horn_fit_clearance=0.8,
    hole_angle=(-20.0, 0.0, 0.0, 180.0, 0.0, 0.0, 0.0, 0.0, 180.0),
    display_horn_z=-40.0, display_horn_yaw=-90.0, print_gap=10.0, print_angle=38.0,
    collar_tip_trim=0.25,
)

# (name, property type, group, doc)
PARAMS = [
    ("pipe_len", "Length", "Pipe", "Fingered bore section: bell end (z=0) to the reed socket."),
    ("outer_bottom_d", "Length", "Pipe", "Outer diameter of the circular front at the bell end (z=0)."),
    ("outer_top_d", "Length", "Pipe", "Outer diameter of the circular front at the reed end (z=pipe_len)."),
    ("bore_reed_d", "Length", "Bore", "Cone bore diameter at the reed end (z=pipe_len)."),
    ("bore_bell_d", "Length", "Bore", "Cone bore diameter at the bell end (z=0); also the bore through the horn plug."),
    ("back_plane", "Length", "Back", "Distance from the bore axis to the flat back, the print bed side. Equals the plug radius."),
    ("socket_len", "Length", "Reed socket", "Socket length above pipe_len."),
    ("socket_stopper_d", "Length", "Reed socket", "Circular collar diameter at the stopper."),
    ("socket_flare_len", "Length", "Reed socket", "The collar flare starts this far below the stopper (independent of pipe_len and the holes)."),
    ("collar_tip_trim", "Length", "Reed socket", "Trim unprintable tangent feather edges this far behind the circular sides."),
    ("bag_plug_len", "Length", "Bag plug", "Length of the plug into the bag stock."),
    ("bag_plug_in_d", "Length", "Bag plug", "Plug inner diameter; also the reed seat bore from z=pipe_len up."),
    ("bag_plug_out_d", "Length", "Bag plug", "Plug outer diameter."),
    ("bag_plug_barb", "Float", "Bag plug", "Barb top diameter = bag_plug_out_d * bag_plug_barb (1 = no barbs)."),
    ("horn_plug_len", "Length", "Horn plug", "Length of the plug below z=0 that carries the horn."),
    ("horn_plug_out_d", "Length", "Horn plug", "Plug outer diameter (bore = bore_bell_d)."),
    ("horn_plug_barb", "Float", "Horn plug", "Barb top diameter = horn_plug_out_d * horn_plug_barb (1 = no barbs); clipped by the back plane."),
    ("horn_len", "Length", "Horn", "Horn length along its unbent axis."),
    ("horn_bend", "Angle", "Horn", "Total bend of the horn axis."),
    ("horn_twist", "Angle", "Horn", "Total twist of the oval cross-section."),
    ("horn_grow", "Float", "Horn", "Outer diameter growth: D = outer_bottom_d * (1 + horn_grow * t), t = 0..1."),
    ("horn_ovality", "Float", "Horn", "Cross-section axes scale by (1 +/- horn_ovality * t)."),
    ("horn_in_ratio", "Float", "Horn", "Inner diameter at the mouth as a fraction of the outer one."),
    ("horn_fit_clearance", "Length", "Horn", "Added to the inner diameter along the whole horn (plug fit)."),
    ("display_horn_z", "Distance", "Display", "Horn mouth-socket height in the Assembled view."),
    ("display_horn_yaw", "Angle", "Display", "Horn rotation about the chanter axis in the Assembled view."),
    ("print_gap", "Length", "Display", "Gap between parts in the Print layout."),
    ("print_angle", "Angle", "Display", "Rotation of the one-piece chanter on the bed (PrintWhole). 20 to 50 deg fit a 250 x 210 mm bed; 38 leaves the largest margin."),
]

# (name, property type, expression, doc) -- read-only, recomputed from the parameters; order = dependency order
DERIVED = [
    ("top_z", "Length", "$pipe_len + $socket_len + $bag_plug_len", "Height of the bag plug end."),
    ("socket_top_z", "Length", "$pipe_len + $socket_len", "Height of the stopper."),
    ("socket_start_z", "Length", "$socket_top_z - $socket_flare_len", "Socket flare start height."),
    ("half_width", "Length", "$socket_stopper_d / 2", "Half width at the circular stopper."),
    ("r_bottom", "Length", "$outer_bottom_d / 2", "Circular front radius at the bell end."),
    ("r_top", "Length", "$outer_top_d / 2", "Circular front radius at the reed end."),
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
    for name, p in design["presets"].items():
        missing = {"pipe_len", "bore_reed_d", "bore_bell_d", "hole_z", "hole_ratio"} - set(p)
        if missing:
            raise ValueError(f"design.json preset {name}: missing {sorted(missing)}")
        for key in ("hole_z", "hole_ratio"):
            if len(p[key]) != N_HOLES:
                raise ValueError(f"design.json preset {name}: {key} needs {N_HOLES} values")
    if design["default_preset"] not in design["presets"]:
        raise ValueError("design.json: default_preset is not one of the presets")
    return design


def apply_preset(doc, name, design=None):
    """Write a design.json preset into the VarSet of `doc` (in memory; the caller recomputes)."""
    design = design or load_design()
    if name not in design["presets"]:
        raise ValueError(f"unknown preset {name!r}, choose one of {sorted(design['presets'])}")
    p = design["presets"][name]
    vs = doc.getObject("VarSet")
    vs.pipe_len = float(p["pipe_len"])
    vs.bore_reed_d = float(p["bore_reed_d"])
    vs.bore_bell_d = float(p["bore_bell_d"])
    for i in range(N_HOLES):
        setattr(vs, f"hole_{i}_z", float(p["hole_z"][i]))
        setattr(vs, f"hole_{i}_ratio", float(p["hole_ratio"][i]))
    vs.preset = name
    select_label(doc, f"D-{name}", RELEASE_VERSION)
    return p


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


def make_varset(doc, p, preset):
    vs = doc.addObject("App::VarSet", "VarSet")
    vs.Label = "Parameters"
    for name, typ, group_, doc_str in PARAMS:
        vs.addProperty(f"App::Property{typ}", name, group_, doc_str)
        if name in p:
            setattr(vs, name, p[name])
    vs.addProperty("App::PropertyString", "preset", "Bore", "design.json preset last applied to the bore and hole values.")
    vs.preset = preset
    for i, note in enumerate(NOTES):
        for key, typ, doc_str in (
            ("z", "Length", "centre height above the bell end (z=0)"),
            ("ratio", "Float", "diameter / local bore diameter"),
            ("angle", "Angle", "azimuth around the axis (0 = front, 180 = back/thumb)"),
        ):
            name = f"hole_{i}_{key}"
            vs.addProperty(f"App::Property{typ}", name, "Holes", f"Hole {i} ({note}): {doc_str}.")
            setattr(vs, name, p[f"hole_{key}"][i])
        name = f"hole_{i}_d"
        vs.addProperty("App::PropertyLength", name, "Holes",
                       f"Hole {i} ({note}): diameter = ratio * local bore diameter (derived).")
        vs.setExpression(name, ex(f"$hole_{i}_ratio * ($bore_bell_d + ($bore_reed_d - $bore_bell_d) * $hole_{i}_z / $pipe_len)"))
        vs.setEditorMode(name, 1)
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


def round_back_station(doc, name, radius, z):
    """Circular front and degree-five rear blends, with the hex back-contact width.

    Pole spacing gives a vertical tangent at the circular sides. The broad sections use
    a 0.98 rear slope limit for print margin; delayed blends on narrower sections keep
    material behind the bore. Control-polygon slopes are checked before saving.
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


def make_chanter(doc, preset, design):
    stations = [
        round_back_station(doc, "RoundBell", "$r_bottom", "0 mm"),
        round_back_station(doc, "RoundKink", "($r_bottom + ($r_top - $r_bottom) * $kink_z / $pipe_len)", "$kink_z"),
        round_back_station(doc, "RoundStopper", "$socket_stopper_d / 2", "$socket_top_z"),
    ]
    body = doc.addObject("Part::Loft", "RoundBody")
    body.Sections, body.Solid, body.Ruled, body.Closed = stations, True, True, False

    bag = plug_with_barbs(doc, "BagPlug", "$bag_plug_out_d", "$bag_plug_len", "$bag_plug_barb", "($pipe_len + $socket_len)")
    horn = plug_with_barbs(doc, "HornPlug", "$horn_plug_out_d", "$horn_plug_len", "$horn_plug_barb", "(-$horn_plug_len)")
    outer = fuse(doc, "ChanterOuter", [body] + bag + horn)
    clip = feat(doc, "Part::Box", "BackClip", Length="400 mm", Width="$back_plane + 200 mm", Height="800 mm",
                Placement="placement(vector(-200 mm; -200 mm; -300 mm); rotation(0; 0; 0))")
    clipped = boolean(doc, "Part::Common", "ChanterClipped", outer, clip)
    bores = fuse(doc, "Bores", [
        cone(doc, "Bore", "$bore_bell_d / 2", "$bore_reed_d / 2", "$pipe_len", "0 mm"),
        cyl(doc, "BellBore", "$bore_bell_d / 2", f"$horn_plug_len + 1 mm + {BORE_OVERLAP} mm", "-$horn_plug_len - 1 mm"),
        cyl(doc, "ReedSeat", "$bag_plug_in_d / 2", "$socket_len + $bag_plug_len + 1 mm", "$pipe_len"),
    ])
    make_collar(doc, clipped, bores)
    bored = boolean(doc, "Part::Cut", "ChanterBored", clipped, bores)
    # Cutters start on the axis and end 5 mm beyond the widest exterior radius: they pass through one wall only.
    # A hole as wide as the local cone bore (ratio 1) touches it tangentially at the sides; each cutter is spun
    # 90 deg about its own axis so its seam runs along the chanter axis, away from those tangent points (a seam
    # there tessellates into a non-closed, self-intersecting mesh).
    holes = [feat(doc, "Part::Cylinder", f"Hole{i}",
                  Radius=f"$hole_{i}_d / 2", Height="$outer_bottom_d / 2 + 5 mm",
                  Placement=f"placement(vector(0 mm; 0 mm; $hole_{i}_z); rotation($hole_{i}_angle; 0; 90))"
                            " * placement(vector(0 mm; 0 mm; 0 mm); rotation(90; 0; 0))")
             for i in range(N_HOLES)]
    unlabelled = boolean(doc, "Part::Cut", "ChanterUnlabelled", bored, fuse(doc, "Holes", holes))
    titles = [f"D-{name}" for name in design["presets"]]
    return add_label(doc, unlabelled, f"D-{preset}", RELEASE_VERSION, alternatives=titles)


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


def make_horn(doc):
    """Oval, bent and twisted horn lofted through HORN_SECTIONS + 1 sections per surface (as chanter-D-medieval).

    Each section is a circle stretched by a non-uniform Part::Scale: the result is a B-spline
    ellipse, which OCC lofts reliably at any twist (analytic ellipses fail beyond ~90 deg).
    """
    lofts = {}
    for kind in ("Outer", "Inner"):
        sections = []
        for i in range(HORN_SECTIONS + 1):
            t = f"{i / HORN_SECTIONS:.6g}"
            a, c, z = f"$horn_bend * {t}", f"$horn_twist * {t}", f"$horn_len * {t}"
            d_out = f"$outer_bottom_d * (1 + $horn_grow * {t})"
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


def print_links(doc):
    """Every link in the Print group, including the nested PrintWhole group."""
    out = []
    for o in doc.getObject("Print").Group:
        out += list(o.Group) if o.isDerivedFrom("App::DocumentObjectGroup") else [o]
    return out


def build(preset, design):
    p = dict(COMMON, **design["presets"][preset])
    p["back_plane"] = max(p["horn_plug_out_d"], p["bag_plug_out_d"]) / 2
    doc = App.newDocument(DOC_NAME)
    doc.Label = "chanter-D-conical-bore"
    doc.Comment = f"Initial parameters: design.json preset '{preset}'. Generated by chanter_conical_build.py."
    make_varset(doc, p, preset)
    chanter = make_chanter(doc, preset, design)
    horn = make_horn(doc)
    collar = doc.getObject("CollarFiller")
    parts = group(doc, "Parts", [chanter, horn, collar])
    assembled = group(doc, "Assembled", [
        link(doc, "AsmChanter", "asm-chanter", chanter, at_z("0 mm")),
        link(doc, "AsmHorn", "asm-horn", horn,
             "placement(vector(0 mm; 0 mm; $display_horn_z); rotation($display_horn_yaw; 0; 180))"),
        link(doc, "AsmCollar", "asm-collar-filler", collar, at_z("0 mm")),
    ])
    # the whole chanter lying on its back, turned on the bed; the shift puts the footprint in the +x, +y quadrant
    whole = group(doc, "PrintWhole", [
        link(doc, "PrintChanter", "chanter-whole", chanter,
             "placement(vector($half_width * sin($print_angle); $half_width * cos($print_angle); 0 mm); rotation($print_angle; 0; 0)) * "
             + lying("$horn_plug_len", "0 mm")),
    ])
    printed = group(doc, "Print", [
        whole,
        link(doc, "PrintCollar", "chanter-collar-filler", collar,
             "placement(vector(-20 mm; -45 mm; $socket_top_z); rotation(0; 0; 180))"),
        link(doc, "PrintHorn", "horn", horn,
             at_z("0 mm", "-($outer_bottom_d * (1 + $horn_grow) + $horn_len + $print_gap)")),
    ])
    gen = doc.addObject("App::TextDocument", "Generator")
    gen.Label = "generator (chanter_conical_build.py)"
    with open(os.path.join(_SCRIPT_DIR, "chanter_conical_build.py")) as f:
        gen.Text = f.read()
    doc.recompute()

    groups = (parts, assembled, printed, whole)
    for o in doc.Objects:
        if o not in groups and hasattr(o, "Visibility"):
            o.Visibility = o in assembled.Group
    if App.GuiUp:
        for o, rgb in ((chanter, (0.80, 0.55, 0.30)), (horn, (0.85, 0.75, 0.55)), (collar, (0.70, 0.45, 0.25))):
            o.ViewObject.ShapeAppearance = [App.Material(DiffuseColor=rgb)]
    return doc


def check(doc):
    """Recompute state, sketch slopes and single valid solids."""
    check_label(doc, f"D-{doc.VarSet.preset}", RELEASE_VERSION)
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
    preset = _opt("CHANTER_PRESET", "") or design["default_preset"]
    if preset not in design["presets"]:
        raise ValueError(f"unknown preset {preset!r}, choose one of {sorted(design['presets'])}")
    if os.path.exists(FCSTD) and _opt("CHANTER_OVERWRITE", "0") != "1":
        raise RuntimeError(f"{FCSTD} exists; pass --force to chanter-conical.sh (CHANTER_OVERWRITE=1) to replace it")
    if DOC_NAME in App.listDocuments():
        App.closeDocument(DOC_NAME)
    doc = build(preset, design)
    check(doc)
    doc.saveAs(FCSTD)
    print(f"saved {FCSTD} (preset {preset})")
    return doc


if __name__ == "__main__":
    try:
        main()
    except Exception as e:                 # freecadcmd -c would exit 0 after an uncaught exception
        import sys
        print(f"BUILD FAILED: {type(e).__name__}: {e}")
        sys.stdout.flush()
        os._exit(1)
