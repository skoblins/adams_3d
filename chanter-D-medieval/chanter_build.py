"""chanter-D-medieval: parametric FreeCAD model of the printed medieval D chanter.

Builds chanter-D-medieval.FCStd. Every solid is a native Part primitive or boolean whose
dimensions are expressions on the `VarSet` object, so editing a parameter and recomputing
regenerates the whole instrument; no macro is needed to use the model.

Coordinates: chanter axis = +z. z = 0 is the bell end of the fingered bore, z = pipe_len its
reed end, where the reed socket starts. Finger holes face -y ("front"); azimuth 180 deg is the back.

Options (module globals take precedence over environment variables):
  CHANTER_PRESET     minor (default) | major | 7mm  -- initial parameter set
  CHANTER_OVERWRITE  1 to replace an existing chanter-D-medieval.FCStd
"""
import os
import sys

import FreeCAD as App

try:
    _SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:
    _SCRIPT_DIR = os.getcwd()

sys.path.insert(0, os.path.join(_SCRIPT_DIR, "..", "libraries"))
from chanter_label import add_label, check_label

DOC_NAME = "chanter_D_medieval"
FCSTD = os.path.join(_SCRIPT_DIR, "chanter-D-medieval.FCStd")
RELEASE_VERSION = "0.0.0"
LABEL_TITLES = {name: f"D-round {name}" for name in ("minor", "major", "7mm")}
HORN_SECTIONS = 16  # loft intervals per horn surface (fixed topology: edit and rebuild to change)
BARBS = 6           # barbs per plug

COMMON = dict(
    pipe_len=200.0, pipe_in_d=8.0, thickness_bottom=8.0, thickness_top=4.0,
    socket_len=15.0, socket_stopper_d=30.0, socket_start_offset=3.0,
    bag_plug_len=25.0, bag_plug_in_d=18.0, bag_plug_out_d=20.0, bag_plug_barb=1.0,
    horn_plug_len=15.0, horn_plug_out_d=20.0, horn_plug_barb=1.05,
    cut_at=0.57, tenon_len=18.0, joint_thickness=4.0, joint_len_clearance=0.4, joint_d_clearance=0.1,
    horn_len=85.0, horn_bend=80.0, horn_twist=90.0, horn_grow=1.25, horn_ovality=0.15,
    horn_in_ratio=0.95, horn_fit_clearance=0.8,
    hole_angle=(-20.0, 0.0, 0.0, 180.0, 0.0, 0.0, 0.0, 0.0, 180.0),
    display_horn_z=-40.0, display_horn_yaw=-90.0, print_gap=10.0,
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
        socket_start_offset=2.0,
        hole_pos=(0.095, 0.245, 0.37, 0.41, 0.505, 0.66, 0.765, 0.87, 0.95),
        hole_d=tuple(7.0 * x / 8.0 for x in (5, 7, 5, 6, 7, 7, 6, 5, 5)),
    ),
}

# (name, property type, group, doc)
PARAMS = [
    ("pipe_len", "Length", "Pipe", "Fingered bore section: bell end (z=0) to the reed socket."),
    ("pipe_in_d", "Length", "Pipe", "Bore diameter."),
    ("thickness_bottom", "Length", "Pipe", "Wall thickness at the bell end."),
    ("thickness_top", "Length", "Pipe", "Wall thickness at the reed end."),
    ("socket_len", "Length", "Reed socket", "Socket length above pipe_len."),
    ("socket_stopper_d", "Length", "Reed socket", "Outer diameter at the top of the socket taper (stopper)."),
    ("socket_start_offset", "Distance", "Reed socket", "Socket taper starts this far above the top hole centre."),
    ("bag_plug_len", "Length", "Bag plug", "Length of the plug into the bag stock."),
    ("bag_plug_in_d", "Length", "Bag plug", "Plug inner diameter; also the reed seat bore from z=pipe_len up."),
    ("bag_plug_out_d", "Length", "Bag plug", "Plug outer diameter."),
    ("bag_plug_barb", "Float", "Bag plug", "Barb top diameter = bag_plug_out_d * bag_plug_barb (1 = no barbs)."),
    ("horn_plug_len", "Length", "Horn plug", "Length of the plug below z=0 that carries the horn."),
    ("horn_plug_out_d", "Length", "Horn plug", "Plug outer diameter (bore = pipe_in_d)."),
    ("horn_plug_barb", "Float", "Horn plug", "Barb top diameter = horn_plug_out_d * horn_plug_barb (1 = no barbs)."),
    ("cut_at", "Float", "Joint", "Split height as a fraction of pipe_len."),
    ("tenon_len", "Length", "Joint", "Tenon length on the lower part."),
    ("joint_thickness", "Length", "Joint", "Tenon outer diameter = pipe_in_d + joint_thickness."),
    ("joint_len_clearance", "Length", "Joint", "Extra mortise depth in the upper part."),
    ("joint_d_clearance", "Length", "Joint", "Extra mortise diameter in the upper part."),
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
]

# (name, property type, expression, doc) -- read-only, recomputed from the parameters
DERIVED = [
    ("bottom_d", "Length", "$pipe_in_d + 2 * $thickness_bottom", "Outer diameter at the bell end."),
    ("cut_z", "Length", "$pipe_len * $cut_at", "Split height."),
    ("socket_start_z", "Length", "$pipe_len * $hole_8_pos + $socket_start_offset", "Socket taper start height."),
    ("top_z", "Length", "$pipe_len + $socket_len + $bag_plug_len", "Height of the bag plug end."),
]


def _opt(name, default):
    return str(globals().get(name, os.environ.get(name, default)))


def ex(expr):
    return expr.replace("$", "VarSet.")


def at_z(z, x="0 mm"):
    return f"placement(vector({x}; 0 mm; {z}); rotation(0; 0; 0))"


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
    for name, typ, group, doc_str in PARAMS:
        vs.addProperty(f"App::Property{typ}", name, group, doc_str)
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


def make_chanter(doc, n_holes, preset):
    body = cone(doc, "PipeBody", "$pipe_in_d / 2 + $thickness_bottom", "$pipe_in_d / 2 + $thickness_top", "$pipe_len", "0 mm")
    holes = [feat(doc, "Part::Cylinder", f"Hole{i}",
                  Radius=f"$hole_{i}_d / 2", Height="$pipe_in_d + $thickness_bottom",
                  Placement=f"placement(vector(0 mm; 0 mm; $pipe_len * $hole_{i}_pos); rotation($hole_{i}_angle; 0; 90))")
             for i in range(n_holes)]
    holed = boolean(doc, "Part::Cut", "PipeHoled", body, fuse(doc, "Holes", holes))
    socket = cone(doc, "ReedSocket", "$pipe_in_d / 2 + $thickness_top", "$socket_stopper_d / 2",
                  "$pipe_len + $socket_len - $socket_start_z", "$socket_start_z")
    bag = plug_with_barbs(doc, "BagPlug", "$bag_plug_out_d", "$bag_plug_len", "$bag_plug_barb", "($pipe_len + $socket_len)")
    horn = plug_with_barbs(doc, "HornPlug", "$horn_plug_out_d", "$horn_plug_len", "$horn_plug_barb", "(-$horn_plug_len)")
    outer = fuse(doc, "ChanterOuter", [holed, socket] + bag + horn)
    bores = fuse(doc, "Bores", [
        cyl(doc, "Bore", "$pipe_in_d / 2", "$top_z + $horn_plug_len + 2 mm", "-$horn_plug_len - 1 mm"),
        cyl(doc, "ReedSeat", "$bag_plug_in_d / 2", "$socket_len + $bag_plug_len + 1 mm", "$pipe_len"),
    ])
    unlabelled = boolean(doc, "Part::Cut", "ChanterUnlabelled", outer, bores)
    return add_label(doc, unlabelled, LABEL_TITLES[preset], RELEASE_VERSION, curved=True)


def joint_keep(doc, prefix, d, length):
    """Everything below cut_z plus a tenon of diameter d and the given length above it."""
    below = cyl(doc, f"{prefix}Below", "$pipe_len", "$cut_z + $horn_plug_len + 1 mm", "-$horn_plug_len - 1 mm")
    return fuse(doc, f"{prefix}Keep", [below, cyl(doc, prefix, f"({d}) / 2", length, "$cut_z")])


def make_parts(doc, chanter):
    bottom = boolean(doc, "Part::Common", "Bottom", chanter,
                     joint_keep(doc, "Tenon", "$pipe_in_d + $joint_thickness", "$tenon_len"))
    top = boolean(doc, "Part::Cut", "Top", chanter,
                  joint_keep(doc, "Mortise", "$pipe_in_d + $joint_thickness + $joint_d_clearance",
                             "$tenon_len + $joint_len_clearance"))
    return bottom, top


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


def build(preset="minor"):
    p = dict(COMMON, **PRESETS[preset])
    doc = App.newDocument(DOC_NAME)
    doc.Label = "chanter-D-medieval"
    doc.Comment = f"Initial parameters: preset '{preset}'. Generated by chanter_build.py."
    make_varset(doc, p)
    bottom, top = make_parts(doc, make_chanter(doc, len(p["hole_pos"]), preset))
    horn = make_horn(doc)
    parts = group(doc, "Parts", [bottom, top, horn])
    assembled = group(doc, "Assembled", [
        link(doc, "AsmBottom", "asm-bottom", bottom, at_z("0 mm")),
        link(doc, "AsmTop", "asm-top", top, at_z("$display_top_lift")),
        link(doc, "AsmHorn", "asm-horn", horn,
             "placement(vector(0 mm; 0 mm; $display_horn_z); rotation($display_horn_yaw; 0; 180))"),
    ])
    printed = group(doc, "Print", [
        link(doc, "PrintBottom", "chanter-bottom", bottom, at_z("$horn_plug_len")),
        link(doc, "PrintTop", "chanter-top", top, at_z("-$cut_z", "$socket_stopper_d + $print_gap")),
        link(doc, "PrintHorn", "horn", horn, at_z("0 mm", "-($bottom_d * (1 + $horn_grow) + $horn_len + $print_gap)")),
    ])
    gen = doc.addObject("App::TextDocument", "Generator")
    gen.Label = "generator (chanter_build.py)"
    with open(os.path.join(_SCRIPT_DIR, "chanter_build.py")) as f:
        gen.Text = f.read()
    doc.recompute()

    groups = (parts, assembled, printed)
    for o in doc.Objects:
        if o not in groups and hasattr(o, "Visibility"):
            o.Visibility = o in assembled.Group
    if App.GuiUp:
        for o, rgb in ((bottom, (0.80, 0.55, 0.30)), (top, (0.70, 0.45, 0.25)), (horn, (0.85, 0.75, 0.55))):
            o.ViewObject.ShapeAppearance = [App.Material(DiffuseColor=rgb)]
    return doc


def check(doc):
    title = doc.LabelFaces.Text.removesuffix(f", v{RELEASE_VERSION}")
    if title not in LABEL_TITLES.values():
        raise RuntimeError(f"unknown label title {title!r}")
    check_label(doc, title, RELEASE_VERSION, curved=True)
    bad = [o.Name for o in doc.Objects if {"Invalid", "Error"} & set(o.State)]
    if bad:
        raise RuntimeError(f"objects failed to recompute: {bad}")
    for name in ("Bottom", "Top", "Horn"):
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
        raise RuntimeError(f"{FCSTD} exists; pass --force to chanter.sh (CHANTER_OVERWRITE=1) to replace it")
    if DOC_NAME in App.listDocuments():
        App.closeDocument(DOC_NAME)
    doc = build(preset)
    check(doc)
    doc.saveAs(FCSTD)
    print(f"saved {FCSTD} (preset {preset})")
    return doc


main()
