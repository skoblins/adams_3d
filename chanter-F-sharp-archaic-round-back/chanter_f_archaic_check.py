"""Verify chanter-F-sharp-archaic-round-back against design.json and the chanter-D-medieval-round-back body.

Read-only: both documents are opened from disk and closed without saving. Checks
  * the VarSet against the scaled design, with hole 2 enlarged and holes 2 and 5 shifted, and
    every other shared parameter against the round-back document,
  * recompute state, fully constrained stations with printable rear slopes, single valid solids,
  * the bore and reed-seat cross-sections and the instrument length,
  * the circular front, the side silhouette and the flat back contact,
  * every hole: measured diameter, chimney (bore axis to outer surface, reliefs applied) against
    design.json, edge gaps, clearance below the socket flare,
  * the horn (identical to the round-back one), the collar filler and its glue fit,
  * the print layout on a Prusa MK4 bed and the embedded generator.
Exit status is non-zero on any failure.
"""
import hashlib
import json
import math
import os
import sys

import FreeCAD as App
import Part

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = os.getcwd()
sys.path.insert(0, os.path.join(HERE, "..", "libraries"))
from chanter_label import check_existing_label

V = App.Vector
TOL = 1e-3
CHIMNEY_TOL = 0.1
COLLAR_INSET = 0.001                    # the build insets the collar cone by 1 um (see make_collar)
BED = (250.0, 210.0, 220.0)
AXIAL_SCALE = 2 ** (80.0 / 1200.0)
failures = []


def fail(msg):
    failures.append(msg)
    print("  MISMATCH:", msg)


with open(os.path.join(HERE, "design.json")) as f:
    design = json.load(f)
ref = App.openDocument(os.path.join(HERE, "..", "chanter-D-medieval-round-back", "chanter-D-medieval-round-back.FCStd"))
doc = App.openDocument(os.path.join(HERE, "chanter-F-sharp-archaic-round-back.FCStd"))
try:
    check_existing_label(doc)
except (AttributeError, RuntimeError) as e:
    print(f"  MISMATCH: {e}", flush=True)
    os._exit(1)
vr, vh = ref.getObject("VarSet"), doc.getObject("VarSet")
num = lambda q: float(getattr(q, "Value", q))
bb = lambda shape: shape.optimalBoundingBox(False, False)   # the plain box of lofted B-spline faces is loose
L = num(vh.pipe_len)

print("== parameters")
if abs(L - design["pipe_len_mm"] * AXIAL_SCALE) > 1e-9 or abs(num(vh.pipe_in_d) - design["pipe_in_d_mm"]) > 1e-9:
    fail("pipe length or bore differs from design.json")
holes = []
for h in design["holes"]:
    i = h["index"]
    got = (num(getattr(vh, f"hole_{i}_pos")), num(getattr(vh, f"hole_{i}_d")), num(getattr(vh, f"hole_{i}_angle")))
    diameter = design["holes"][3]["diameter_mm"] if i == 2 else h["diameter_mm"]
    hole_shift = 1.0 if i == 2 else 1.5 if i == 5 else 0.0
    expected_pos = h["pos"] + hole_shift / L
    if max(abs(a - b) for a, b in zip(got, (expected_pos, diameter, h["angle_deg"]))) > 1e-9:
        fail(f"hole {i} parameters {got} differ from expected layout")
    chimney = h["chimney_mm"] - 4.0 * hole_shift / L
    holes.append((i, h["note"], got[0] * L, got[1], got[2], chimney))
if any(p.startswith(f"hole_{len(holes)}_") for p in vh.PropertiesList):
    fail("VarSet has more holes than design.json")
DESIGN_DRIVEN = {"pipe_len", "kink_z", "socket_h", "socket_start_z", "socket_top_z", "top_z"}
shared = [p for p in vh.PropertiesList
          if p in vr.PropertiesList and isinstance(getattr(vh, p), (float, int, App.Units.Quantity))
          and not p.startswith("hole_") and p not in DESIGN_DRIVEN]
diff = [p for p in shared if abs(num(getattr(vr, p)) - num(getattr(vh, p))) > 1e-9]
for p in diff:
    fail(f"parameter {p}: round-back {num(getattr(vr, p))} here {num(getattr(vh, p))}")
print(f"  design.json: pipe {L:.2f} mm, bore {num(vh.pipe_in_d):.1f} mm, {len(holes)} holes; "
      f"{len(shared) - len(diff)} of {len(shared)} shared parameters equal the round-back chanter")

print("== changes from v0.1.0")
previous_doc = App.openDocument(os.path.join(HERE, "reference-v0.1.0.FCStd"))
try:
    previous_varset = previous_doc.VarSet
    if abs(L - num(previous_varset.pipe_len)) > 1e-9:
        fail("bore length changed from v0.1.0")
    for i, _note, z, diameter, angle, _chimney in holes:
        old_z = num(previous_varset.pipe_len) * num(getattr(previous_varset, f"hole_{i}_pos"))
        expected_shift = 1.0 if i == 2 else 1.5 if i == 5 else 0.0
        if abs(z - old_z - expected_shift) > 1e-6:
            fail(f"hole {i} shifted {z - old_z:.6f} mm, expected {expected_shift:.1f} mm")
        if (abs(diameter - num(getattr(previous_varset, f"hole_{i}_d"))) > 1e-9
                or abs(angle - num(getattr(previous_varset, f"hole_{i}_angle"))) > 1e-9):
            fail(f"hole {i} diameter or angle changed from v0.1.0")
    if (abs(num(doc.TuningHole.Radius) - 0.75) > 1e-9
            or previous_doc.TuningHole.Placement != doc.TuningHole.Placement):
        fail("tuning hole must remain in place and be enlarged to 1.5 mm")
finally:
    App.closeDocument(previous_doc.Name)

print("== recompute state, stations and solids")
for obj in doc.Objects:
    if {"Invalid", "Error"} & set(obj.State):
        fail(f"{obj.Name} failed to recompute")
for name in ("RoundBell", "RoundKink", "RoundStopper"):
    station = doc.getObject(name)
    if not station.FullyConstrained:
        fail(f"{name} is not fully constrained")
    poles = station.Geometry[0].getPoles()
    slopes = [(a.x - b.x) / (b.y - a.y) for a, b in zip(poles, poles[1:])]
    if min(slopes) < -1e-6 or max(slopes) > 1 + 1e-6:
        fail(f"{name}: rear slope outside 0..1: {slopes}")
for name in ("Chanter", "Horn", "CollarFiller"):
    s = doc.getObject(name).Shape
    print(f"  {name:12s} volume {s.Volume:10.1f} mm3  valid={s.isValid()} solids={len(s.Solids)}")
    if not s.isValid() or len(s.Solids) != 1:
        fail(f"{name} must be one valid solid")


def near_hole(z):
    return abs(z - 3.0) < 1.5 or any(abs(z - hz) < hd / 2 + 1.0 for _i, _n, hz, hd, _a, _c in holes)


def inner_area(shape, z):
    """Area of the void contour around the axis in the slice at z (bore, reed seat)."""
    best = None
    for w in shape.slice(V(0, 0, 1), z):
        box = w.BoundBox
        if box.XMin < -1e-6 and box.XMax > 1e-6 and box.YMin < 0 < box.YMax and w.isClosed():
            if best is None or box.DiagonalLength < best.BoundBox.DiagonalLength:
                best = w
    return Part.Face(best).Area if best is not None else None


print("== bore and reed seat")
ch, chr_ = doc.getObject("Chanter").Shape, ref.getObject("Chanter").Shape
lo, hi = bb(ch).ZMin, bb(ch).ZMax
expect_hi = L + num(vh.socket_len) + num(vh.bag_plug_len)
print(f"  instrument z {lo:.2f}..{hi:.2f} (expected {-num(vh.horn_plug_len):.2f}..{expect_hi:.2f})")
if abs(lo + num(vh.horn_plug_len)) > TOL or abs(hi - expect_hi) > TOL:
    fail("instrument length")
bore_area = math.pi * (num(vh.pipe_in_d) / 2) ** 2
n = bad = 0
z = lo + 0.5
while z < hi - 0.4:
    if not near_hole(z):
        a = inner_area(ch, z)
        # the plugs and reed seat match the round-back chanter at the same distance from the pipe ends
        zr = z if z < L else z - L + num(vr.pipe_len)
        b = bore_area if 0 < z < L - 0.5 else inner_area(chr_, zr)
        n += 1
        if a is None or b is None or abs(a - b) > 0.01:
            bad += 1
            fail(f"bore area at z={z:.1f}: {a} expected {b}")
    z += 2.5
print(f"  {n} sections compared, {bad} different")


def exit_distance(shape, origin, direction, step=0.25, limit=60.0, inside_wanted=True):
    """Distance along the ray from `origin` until `shape.isInside` stops being `inside_wanted`."""
    inside = lambda t: shape.isInside(origin + direction * t, 1e-9, True) == inside_wanted
    t = 0.0
    while t < limit:
        if not inside(t + step):
            a, b = t, t + step
            for _ in range(24):
                mid = (a + b) / 2
                a, b = (mid, b) if inside(mid) else (a, mid)
            return (a + b) / 2
        t += step
    return None


print("== circular front, side silhouette and back contact")
body = doc.RoundBody.Shape
back = num(vh.back_plane)
worst_front = worst_width = worst_back = 0.0
for z in [num(vh.kink_z)] + [num(vh.socket_top_z) * i / 60 for i in range(1, 60)]:
    radius = num(vh.r_bottom) + (num(vh.r_top) - num(vh.r_bottom)) * z / L
    if z >= num(vh.socket_start_z):
        radius = max(radius, num(vh.r_top) + (num(vh.socket_stopper_d) / 2 - num(vh.r_top))
                     * (z - num(vh.socket_start_z)) / num(vh.socket_h))
    wire = body.slice(V(0, 0, 1), z)[0]
    points = wire.discretize(1200)
    worst_front = max(worst_front, max(abs(math.hypot(p.x, p.y) - radius) for p in points if p.y < -1e-6))
    worst_width = max(worst_width, max(abs(p.x) - radius for p in points))
    flats = [e for e in wire.Edges if abs(bb(e).YMin - back) < TOL and abs(bb(e).YMax - back) < TOL]
    half = (radius + back) / (2 * math.sqrt(3))
    if len(flats) != 1:
        fail(f"z {z:.1f}: expected one back contact edge, got {len(flats)}")
        continue
    worst_back = max(worst_back, abs(bb(flats[0]).XMin + half), abs(bb(flats[0]).XMax - half))
print(f"  front radial error {worst_front:.6f} mm; side overshoot {worst_width:.6f} mm; "
      f"back contact half-width error {worst_back:.6f} mm")
if worst_front > 0.025 or worst_width > 0.025 or worst_back > TOL:
    fail("front silhouette or back contact")

print("== holes (chimney = bore axis to outer surface along the hole axis, reliefs applied)")
reliefs = [o.Shape for o in doc.Objects if o.Name.startswith("Relief") and hasattr(o, "Shape")]
wall = body.cut(reliefs[0].fuse(reliefs[1:]) if len(reliefs) > 1 else reliefs[0]) if reliefs else body
r_bore = num(vh.pipe_in_d) / 2
for i, note, z, d, az, chimney in holes:
    a = math.radians(az)
    direction = V(math.sin(a), -math.cos(a), 0)      # azimuth 0 = front (-y); -20 deg tilts towards -x
    t = exit_distance(wall, V(0, 0, z), direction)
    mid = V(0, 0, z) + direction * (r_bore + (t - r_bore) / 2)
    measured = sum(exit_distance(ch, mid, V(0, 0, s), step=0.05, limit=10, inside_wanted=False)
                   for s in (1, -1))
    delta = t - (chimney + r_bore)
    print(f"  hole {i} {note:3s} z {z:7.2f}  azimuth {az:6.1f}  d {measured:6.3f} (design {d:.0f})  "
          f"chimney {t:6.3f} (design {chimney + r_bore:6.3f}, {delta:+.3f})")
    if abs(measured - d) > 0.01:
        fail(f"hole {i} measured diameter {measured:.3f}")
    if abs(delta) > CHIMNEY_TOL:
        fail(f"hole {i} chimney differs by {delta:+.3f} mm")
undercut = doc.Undercut2
inner_radius, outer_radius, depth = map(num, (undercut.Radius1, undercut.Radius2, undercut.Height))
if abs(inner_radius - outer_radius - depth) > 1e-6 or abs(outer_radius * 2 - holes[2][3]) > 1e-6:
    fail("hole 2 undercut must widen inward at 45 degrees from the original throat")
z2, r2 = holes[2][2], holes[2][3] / 2
for radial, offset, solid in ((4.15, 0.6, False), (4.15, 1.05, True), (5.2, 0.2, True)):
    if ch.isInside(V(0, -radial, z2 + r2 + offset), 1e-7, True) != solid:
        fail(f"hole 2 undercut cross-section at radius {radial:.2f} mm, offset {offset:.2f} mm")
print(f"  hole 2 inner undercut: 45 degrees, {depth:.2f} mm deep; exterior throat {2 * outer_radius:.2f} mm")
vent = V(0, -8, 3)
vent_d = sum(exit_distance(ch, vent, V(0, 0, s), step=0.05, limit=2, inside_wanted=False)
             for s in (1, -1))
print(f"  tuning hole z 3.00  d {vent_d:.3f} mm")
if abs(vent_d - 1.5) > 0.01 or any(ch.isInside(V(0, -r, 3), 1e-8, True) for r in (4.1, 6, 8, 10, 12)):
    fail("tuning hole must be 1.5 mm and open from the bore to the outside")
for (i, _n, z0, d0, *_r), (j, _m, z1, d1, *_s) in zip(holes, holes[1:]):
    if z1 - z0 - (d0 + d1) / 2 < 2.0:
        fail(f"holes {i}/{j} edge gap {z1 - z0 - (d0 + d1) / 2:.2f} mm < 2 mm")
_i, _n, z, d, *_r = holes[-1]
if z + d / 2 > num(vh.socket_start_z) + 1e-6:
    fail("top hole reaches into the socket flare")

print("== horn (identical to the round-back chanter)")
ho, hh = ref.getObject("Horn").Shape, doc.getObject("Horn").Shape
print(f"  volume round-back {ho.Volume:.3f}  here {hh.Volume:.3f}")
if abs(ho.Volume - hh.Volume) > 0.01:
    fail("horn volume")

print("== preserved tested instrument")
with open(os.path.join(HERE, "playing-feedback.json")) as f:
    expected_hash = json.load(f)["tested_cad_sha256"]
with open(os.path.join(HERE, "tested-reference.FCStd"), "rb") as f:
    if hashlib.sha256(f.read()).hexdigest() != expected_hash:
        fail("tested reference CAD fingerprint changed")
tested = App.openDocument(os.path.join(HERE, "tested-reference.FCStd"))
old = tested.VarSet
for h in design["holes"]:
    i = h["index"]
    original_distance = num(old.pipe_len) * (1 - num(getattr(old, f"hole_{i}_pos")))
    current_distance = L * (1 - num(getattr(vh, f"hole_{i}_pos")))
    expected_distance = original_distance * AXIAL_SCALE - (1.0 if i == 2 else 1.5 if i == 5 else 0)
    if abs(current_distance - expected_distance) > 1e-6:
        fail(f"hole {i} is not scaled and shifted as expected from the tested reference")
for name in ("Horn",):
    before = tested.getObject(name).Shape
    after = doc.getObject(name).Shape
    difference = before.cut(after).Volume + after.cut(before).Volume
    print(f"  {name}: symmetric difference {difference:.6f} mm3")
    if difference > 0.01:
        fail(f"{name} differs from tested instrument")
for name in ("PrintChanter", "PrintHorn"):
    if tested.getObject(name).Placement != doc.getObject(name).Placement:
        fail(f"{name} placement differs from tested instrument")
App.closeDocument(tested.Name)

print("== circular collar filler and glue fit")
filler, clipped, bores = doc.CollarFiller.Shape, doc.ChanterClipped.Shape, doc.Bores.Shape
start = num(vh.kink_z)
start_r = num(vh.r_bottom) + (num(vh.r_top) - num(vh.r_bottom)) * start / L
top = num(vh.socket_top_z)
target = Part.makeCone(start_r - COLLAR_INSET, num(vh.socket_stopper_d) / 2 - COLLAR_INSET, top - start, V(0, 0, start))
untrimmed = target.cut(clipped).cut(bores)
tip = num(vh.collar_tip_trim)
expected = untrimmed.common(Part.makeBox(400, 400, top + 300, V(-200, tip, -300)))
symdiff = filler.cut(expected).Volume + expected.cut(filler).Volume
overlap, blocked = filler.common(clipped).Volume, filler.common(bores).Volume
print(f"  volume {filler.Volume:.3f} mm3; symmetric difference {symdiff:.6f} mm3; overlap {overlap:.6f} mm3; "
      f"bore obstruction {blocked:.6f} mm3")
if max(symdiff, overlap, blocked) > 0.01 or filler.distToShape(clipped)[0] > TOL:
    fail("collar filler does not meet the circular target or glue surfaces")
assembled = clipped.fuse(filler)
tip_error = 0.0
for i in range(21):
    z = start + (top - start) * i / 20
    r = start_r + (num(vh.socket_stopper_d) / 2 - start_r) * i / 20
    for j in range(11):
        y = tip * j / 10
        x = math.sqrt(max(0, r * r - y * y))
        for sign in (-1, 1):
            point = V(sign * x, y, z)
            if not assembled.isInside(point, 1e-6, True):
                tip_error = max(tip_error, assembled.distToShape(Part.Vertex(point))[0])
print(f"  collar surface deviation (feather tips and inset) {tip_error:.6f} mm")
if tip_error > 0.025:
    fail("collar deviation exceeds 0.025 mm")
rim = assembled.slice(V(0, 0, 1), top - 0.01)
rim_r = start_r + (num(vh.socket_stopper_d) / 2 - start_r) * (top - 0.01 - start) / (top - start)
if not rim or max(abs(math.hypot(p.x, p.y) - rim_r) for w in rim for p in w.discretize(500)) > 0.025:
    fail("completed collar rim is not round")

print("== print layout on a Prusa MK4 bed and persistence")
links = list(doc.Print.Group)
for lk in links:
    s = Part.getShape(lk)
    box = bb(s)
    fits = box.XLength <= BED[0] and box.YLength <= BED[1] and box.ZLength <= BED[2]
    print(f"  {lk.Label:22s} {box.XLength:6.1f} x {box.YLength:6.1f} x {box.ZLength:6.1f} mm  "
          f"from ({box.XMin:6.1f}, {box.YMin:6.1f}, {box.ZMin:6.3f})  valid={s.isValid()} solids={len(s.Solids)}")
    if not s.isValid() or len(s.Solids) != 1 or abs(box.ZMin) > TOL or not fits:
        fail(f"{lk.Label}: invalid, not on the bed or larger than the MK4 bed")
for i, a in enumerate(links):
    for b in links[i + 1:]:
        if Part.getShape(a).common(Part.getShape(b)).Volume > 0.01:
            fail(f"print layout intersection: {a.Label} / {b.Label}")
with open(os.path.join(HERE, "chanter_f_archaic_build.py")) as source:
    if source.read() != doc.Generator.Text:
        fail("embedded generator differs from source")

print("RESULT:", "all design, geometry and print checks passed" if not failures else f"{len(failures)} mismatch(es)")
sys.stdout.flush()
App.closeDocument(ref.Name)
App.closeDocument(doc.Name)
os._exit(1 if failures else 0)
