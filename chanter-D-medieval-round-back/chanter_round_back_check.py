"""Compare the acoustic dimensions of chanter-D-medieval-round-back with the original chanter-D-medieval.

Read-only: both documents are opened from disk and closed without saving. Prints
  * parameter differences,
  * the bores (volume, extent) and the bore cross-sections of the finished instrument along z,
  * the outer front radius along z (reed socket, plugs, body), the stopper and all lengths,
  * every hole: diameter, position and chimney length (distance along the hole axis from the bore axis to
    the outer surface, with the reliefs applied),
  * the joint of the round-back chanter: clearance and wall thickness.
Exit status is non-zero if an acoustic dimension differs by more than 1e-3 mm (chimneys: 0.1 mm).
"""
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
failures = []


def fail(msg):
    failures.append(msg)
    print("  MISMATCH:", msg)


orig = App.openDocument(os.path.join(HERE, "..", "chanter-D-medieval", "chanter-D-medieval.FCStd"))
roundd = App.openDocument(os.path.join(HERE, "chanter-D-medieval-round-back.FCStd"))
for checked in (orig, roundd):
    try:
        check_existing_label(checked)
    except (AttributeError, RuntimeError) as e:
        print(f"  MISMATCH: {e}", flush=True)
        os._exit(1)
vo, vh = orig.getObject("VarSet"), roundd.getObject("VarSet")
num = lambda q: float(getattr(q, "Value", q))
bb = lambda shape: shape.optimalBoundingBox(False, False)   # the plain box of lofted B-spline faces is loose

print("== parameters")
common = [p for p in vo.PropertiesList if p in vh.PropertiesList and isinstance(getattr(vo, p), (float, int, App.Units.Quantity))]
diff = [(p, num(getattr(vo, p)), num(getattr(vh, p))) for p in common if abs(num(getattr(vo, p)) - num(getattr(vh, p))) > 1e-9]
print("  identical:", len(common) - len(diff), "of", len(common), "shared numeric parameters (differences listed below)")
EXPECTED = {"joint_thickness": "tenon wall around the bore 1.6 mm so the roof ridge clears the tapering front"}
for p, a, b in diff:
    if p in EXPECTED:
        print(f"  expected difference (joint, not acoustic): {p} original {a} round-back {b}: {EXPECTED[p]}")
    else:
        fail(f"parameter {p}: original {a} round-back {b}")
print("  only in the original:", sorted(p for p in vo.PropertiesList if p not in vh.PropertiesList and p not in ("Label", "Label2", "Visibility", "ExpressionEngine", "Proxy", "Shape")))
print("  only in the round-back model:", sorted(p for p in vh.PropertiesList if p not in vo.PropertiesList and p not in ("Label", "Label2", "Visibility", "ExpressionEngine", "Proxy", "Shape")))

print("== bores")
bo, bh = orig.getObject("Bores").Shape, roundd.getObject("Bores").Shape
print(f"  volume original {bo.Volume:.3f}  round-back {bh.Volume:.3f};  z extent original {bb(bo).ZMin:.2f}..{bb(bo).ZMax:.2f}  round-back {bb(bh).ZMin:.2f}..{bb(bh).ZMax:.2f}")
if abs(bo.Volume - bh.Volume) > TOL * 100:
    fail("bore volume")

L = num(vo.pipe_len)
holes = []
for i in range(9):
    z = num(getattr(vo, f"hole_{i}_pos")) * L
    holes.append((i, z, num(getattr(vo, f"hole_{i}_d")), num(getattr(vo, f"hole_{i}_angle"))))


def near_hole(z):
    return any(abs(z - hz) < hd / 2 + 1.0 for _i, hz, hd, _a in holes)


def inner_area(shape, z):
    """Area of the void contour around the axis in the slice at z (bore, reed seat)."""
    best = None
    for w in shape.slice(V(0, 0, 1), z):
        bb = w.BoundBox
        if bb.XMin < -1e-6 and bb.XMax > 1e-6 and bb.YMin < 0 < bb.YMax and w.isClosed():
            if best is None or bb.DiagonalLength < best.BoundBox.DiagonalLength:
                best = w
    return Part.Face(best).Area if best is not None else None


print("== bore cross-section of the finished instrument (area in mm2, every 5 mm outside the hole windows)")
co, ch = orig.getObject("Chanter").Shape, roundd.getObject("Chanter").Shape
z_lo, z_hi = bb(co).ZMin, bb(co).ZMax
print(f"  instrument z extent original {z_lo:.2f}..{z_hi:.2f}  round-back {bb(ch).ZMin:.2f}..{bb(ch).ZMax:.2f}")
if abs(bb(ch).ZMin - z_lo) > TOL or abs(bb(ch).ZMax - z_hi) > TOL:
    fail("instrument length")
n = bad = 0
z = z_lo + 0.5
while z < z_hi - 0.4:
    if not near_hole(z):
        a, b = inner_area(co, z), inner_area(ch, z)
        n += 1
        if a is None or b is None or abs(a - b) > 0.01:
            bad += 1
            fail(f"bore area at z={z:.1f}: original {a} round-back {b}")
    z += 5.0
print(f"  {n} sections compared, {bad} different")


def exit_distance(shape, origin, direction, step=0.25, limit=60.0):
    """Distance along the ray from `origin` to where it leaves the solid `shape` (origin must be inside)."""
    inside = lambda t: shape.isInside(origin + direction * t, 1e-9, True)
    t = 0.0
    while t < limit:
        if not inside(t + step):
            lo, hi = t, t + step
            for _ in range(24):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if inside(mid) else (lo, mid)
            return (lo + hi) / 2
        t += step
    return None


print("== outer front radius along z (distance from the axis to the outer surface towards -y)")
oo, oh = orig.getObject("ChanterOuter").Shape, roundd.getObject("ChanterClipped").Shape
worst = 0.0
for zz in [-10, -5, 5, 30, 40, 70, 90, 120, 130, 150, 170, 182, 196, 200, 204, 208, 212, 214.5, 220, 235]:
    if near_hole(zz) or not (z_lo < zz < z_hi):
        continue
    o = V(0, 0.0, zz)
    a = exit_distance(oo, o, V(0, -1, 0))
    b = exit_distance(oh, o, V(0, -1, 0))
    back_o = exit_distance(oo, o, V(0, 1, 0))
    back_h = exit_distance(oh, o, V(0, 1, 0))
    flag = "" if (a is not None and b is not None and abs(a - b) < 0.02) else "   <-- front differs (barbs/plugs are round: expected only for the clipped barbs)"
    print(f"  z {zz:7.1f}  front: original {a:7.3f}  round-back {b:7.3f}   back: original {back_o:7.3f}  round-back {back_h:7.3f}{flag}")
    if a is not None and b is not None:
        worst = max(worst, abs(a - b))
print(f"  largest front difference {worst:.4f} mm")
if worst > 0.02:
    fail("front outer radius")

print("== holes (chimney length = distance along the hole axis from the bore axis to the outer surface)")
ref_o = orig.getObject("PipeBody").Shape
reliefs = [o.Shape for o in roundd.Objects if o.Name.startswith("Relief") and hasattr(o, "Shape")]
ref_h = roundd.getObject("RoundBody").Shape
if reliefs:
    tool = reliefs[0].fuse(reliefs[1:]) if len(reliefs) > 1 else reliefs[0]
    ref_h = ref_h.cut(tool)
for i, z, d, az in holes:
    dh = (num(getattr(vh, f"hole_{i}_d")), num(getattr(vh, f"hole_{i}_angle")), num(getattr(vh, f"hole_{i}_pos")) * num(vh.pipe_len))
    if abs(dh[0] - d) > 1e-9 or abs(dh[1] - az) > 1e-9 or abs(dh[2] - z) > 1e-9:
        fail(f"hole {i} geometry parameters differ")
    a = math.radians(az)
    direction = V(math.sin(a) * -1 * -1, -math.cos(a), 0)      # azimuth 0 = front (-y); -20 deg tilts towards -x
    direction = V(math.sin(a), -math.cos(a), 0)
    t_o = exit_distance(ref_o, V(0, 0, z), direction)
    t_h = exit_distance(ref_h, V(0, 0, z), direction)
    delta = t_h - t_o
    print(f"  hole {i}: z {z:6.1f}  d {d:3.0f}  azimuth {az:6.1f}  chimney from the axis: original {t_o:7.3f}  round-back {t_h:7.3f}  difference {delta:+.3f}")
    if abs(delta) > CHIMNEY_TOL:
        fail(f"hole {i} chimney length differs by {delta:+.3f} mm")

print("== horn (must be unchanged)")
ho, hh = orig.getObject("Horn").Shape, roundd.getObject("Horn").Shape
print(f"  volume original {ho.Volume:.3f}  round-back {hh.Volume:.3f};  extent original {bb(ho).XLength:.2f} x {bb(ho).YLength:.2f} x {bb(ho).ZLength:.2f}  round-back {bb(hh).XLength:.2f} x {bb(hh).YLength:.2f} x {bb(hh).ZLength:.2f}")
if abs(ho.Volume - hh.Volume) > 0.01:
    fail("horn volume")

print("== joint (round-back chanter)")
top, bottom = roundd.getObject("Top").Shape, roundd.getObject("Bottom").Shape
cut_z, tenon_len = num(vh.cut_z), num(vh.tenon_len)
tenon = bottom.common(Part.makeBox(400, 400, 400, V(-200, -200, cut_z + 0.01)))
print(f"  Bottom z extent {bb(bottom).ZMin:.2f}..{bb(bottom).ZMax:.2f}  (tenon top should be {cut_z + tenon_len:.2f}),  Top z extent {bb(top).ZMin:.2f}..{bb(top).ZMax:.2f}")
print(f"  interference tenon/top: {tenon.common(top).Volume:.5f} mm3,  gap tenon-top: {tenon.distToShape(top)[0]:.3f} mm "
      f"(side clearance {num(vh.joint_clearance):.2f}, end clearance {num(vh.joint_len_clearance):.2f})")
mort, body = roundd.getObject("Mortise"), roundd.getObject("RoundBody")
horizontal = lambda e, y: abs(e.BoundBox.YMin - y) < 1e-6 and abs(e.BoundBox.YMax - y) < 1e-6
walls = []
for zz in [cut_z + 0.05 + (tenon_len + num(vh.joint_len_clearance) - 0.1) * i / 20 for i in range(21)]:
    mw = mort.Shape.slice(V(0, 0, 1), zz)[0]
    bw = body.Shape.slice(V(0, 0, 1), zz)[0]
    m_back = max(e.BoundBox.YMax for e in mw.Edges)
    b_back = max(e.BoundBox.YMax for e in bw.Edges)
    m_edges = [e for e in mw.Edges if not horizontal(e, m_back)]          # the open back of the mortise
    b_edges = [e for e in bw.Edges if not horizontal(e, b_back)]          # the back flat of the body
    walls.append(min(me.distToShape(be)[0] for me in m_edges for be in b_edges))
print(f"  minimum mortise wall across 21 sections: {min(walls):.3f} mm")
if min(walls) < 1.2:
    fail(f"mortise wall {min(walls):.2f} mm < 1.2 mm")
tw = max(tenon.slice(V(0, 0, 1), cut_z + 5), key=lambda w: w.BoundBox.DiagonalLength)
bore_wall = tw.distToShape(Part.makeCircle(num(vh.pipe_in_d) / 2, V(0, 0, cut_z + 5)))[0]
print(f"  tenon wall around the bore: {bore_wall:.2f} mm (the original round tenon has 2.00 mm)")

print("== print orientation (Print group)")
for lk in roundd.getObject("Print").Group:
    s = Part.getShape(lk)
    box = bb(s)
    print(f"  {lk.Label:15s} {box.XLength:6.1f} x {box.YLength:6.1f} x {box.ZLength:6.1f} mm   z from {box.ZMin:.3f}   valid={s.isValid()} solids={len(s.Solids)}")

print("== one-piece print (PrintWhole) on a Prusa MK4 bed")
BED = (250.0, 210.0, 220.0)
for lk in roundd.getObject("PrintWhole").Group:
    s = Part.getShape(lk)
    box = bb(s)
    ok = box.XLength <= BED[0] and box.YLength <= BED[1] and box.ZLength <= BED[2] and box.XMin >= -1e-6 and box.YMin >= -1e-6
    print(f"  {lk.Label}: footprint {box.XLength:.1f} x {box.YLength:.1f} mm, height {box.ZLength:.1f} mm, x from {box.XMin:.1f}, y from {box.YMin:.1f}, z from {box.ZMin:.3f}; "
          f"bed {BED[0]:.0f} x {BED[1]:.0f} x {BED[2]:.0f}: margin {BED[0] - box.XLength:.1f} / {BED[1] - box.YLength:.1f} mm; valid={s.isValid()} solids={len(s.Solids)}")
    if not ok or not s.isValid() or len(s.Solids) != 1:
        fail("one-piece print does not fit the MK4 bed")

print()
print("== circular front, side silhouette and retained back contact")
hexref = App.openDocument(os.path.join(HERE, "..", "chanter-D-medieval-hex", "chanter-D-medieval-hex.FCStd"))
roundd.recompute()
print("== working hex acoustic baseline")
for name in vh.PropertiesList:
    if vh.getGroupOfProperty(name) in ("Pipe", "Holes", "Reed socket", "Bag plug", "Horn plug", "Horn"):
        if name in hexref.VarSet.PropertiesList and abs(num(getattr(vh, name)) - num(getattr(hexref.VarSet, name))) > TOL:
            fail(f"working hex parameter {name} differs")
hexwall = hexref.HexBody.Shape
hexreliefs = [o.Shape for o in hexref.Objects if o.Name.startswith("Relief") and hasattr(o, "Shape")]
if hexreliefs:
    hexwall = hexwall.cut(hexreliefs[0].fuse(hexreliefs[1:]) if len(hexreliefs) > 1 else hexreliefs[0])
for i, z, diameter, az in holes:
    direction = V(math.sin(math.radians(az)), -math.cos(math.radians(az)), 0)
    delta = exit_distance(ref_h, V(0, 0, z), direction) - exit_distance(hexwall, V(0, 0, z), direction)
    if abs(delta) > TOL:
        fail(f"working hex hole {i} chimney differs by {delta:.6f} mm")
for obj in roundd.Objects:
    if {"Invalid", "Error"} & set(obj.State):
        fail(f"{obj.Name} failed to recompute")
for name in ("RoundBell", "RoundKink", "RoundStopper"):
    if not roundd.getObject(name).FullyConstrained:
        fail(f"{name} is not fully constrained")

def flat_edge(wire, y):
    edges = [e for e in wire.Edges if abs(bb(e).YMin - y) < TOL and abs(bb(e).YMax - y) < TOL]
    if len(edges) != 1:
        raise RuntimeError(f"expected one back contact edge at y={y}, got {len(edges)}")
    return edges[0]

worst_front = worst_back = worst_width = 0.0
back = num(vh.back_plane)
for z in [num(vh.kink_z)] + [num(vh.socket_top_z) * i / 60 for i in range(1, 60)]:
    radius = num(vh.r_bottom) + (num(vh.r_top) - num(vh.r_bottom)) * z / num(vh.pipe_len)
    if z >= num(vh.socket_start_z):
        flare = num(vh.r_top) + (num(vh.socket_stopper_d) / 2 - num(vh.r_top)) * (
            z - num(vh.socket_start_z)) / num(vh.socket_h)
        radius = max(radius, flare)
    wire = roundd.RoundBody.Shape.slice(V(0, 0, 1), z)[0]
    points = wire.discretize(1200)
    worst_front = max(worst_front, max(abs(math.hypot(p.x, p.y) - radius)
                                      for p in points if p.y < -1e-6))
    worst_width = max(worst_width, max(abs(p.x) - radius for p in points))
    oldwire = hexref.HexBody.Shape.slice(V(0, 0, 1), z)[0]
    a, b = flat_edge(wire, back), flat_edge(oldwire, back)
    worst_back = max(worst_back, abs(bb(a).XMin - bb(b).XMin), abs(bb(a).XMax - bb(b).XMax),
                     abs(bb(a).YMin - back))
print(f"  front radial error {worst_front:.6f} mm; side overshoot {worst_width:.6f} mm; "
      f"back contact endpoint error {worst_back:.6f} mm")
if worst_front > 0.025 or worst_width > 0.025 or worst_back > TOL:
    fail("front silhouette or back contact differs")

print("== circular collar filler and glue fit")
filler = roundd.CollarFiller.Shape
body = roundd.ChanterClipped.Shape
start = num(vh.kink_z)
start_r = num(vh.r_bottom) + (num(vh.r_top) - num(vh.r_bottom)) * start / num(vh.pipe_len)
reference = Part.makeCone(start_r, num(vh.socket_stopper_d) / 2,
                          num(vh.socket_top_z) - start, V(0, 0, start))
untrimmed = reference.cut(body).cut(roundd.Bores.Shape)
tip = num(vh.collar_tip_trim)
expected = untrimmed.common(Part.makeBox(400, 400, num(vh.socket_top_z) + 300,
                                       V(-200, tip, -300)))
symdiff = filler.cut(expected).Volume + expected.cut(filler).Volume
overlap = filler.common(body).Volume
blocked = filler.common(roundd.Bores.Shape).Volume
missing = expected.cut(filler).Volume
print(f"  symmetric difference {symdiff:.6f} mm3; overlap {overlap:.6f} mm3; "
      f"bore obstruction {blocked:.6f} mm3; missing collar {missing:.6f} mm3")
if not filler.isValid() or len(filler.Solids) != 1:
    fail("collar filler must be one valid solid")
if max(symdiff, overlap, blocked, missing) > 0.01 or filler.distToShape(body)[0] > TOL:
    fail("collar filler does not meet the circular target or glue surfaces")
assembled = body.fuse(filler)
tip_error = 0.0
for i in range(21):
    z = start + (num(vh.socket_top_z) - start) * i / 20
    r = start_r + (num(vh.socket_stopper_d) / 2 - start_r) * i / 20
    for j in range(11):
        y = tip * j / 10
        x = math.sqrt(max(0, r * r - y * y))
        for sign in (-1, 1):
            point = V(sign * x, y, z)
            if not assembled.isInside(point, 1e-6, True):
                tip_error = max(tip_error, assembled.distToShape(Part.Vertex(point))[0])
print(f"  tangent feather-tip deviation {tip_error:.6f} mm; trimmed volume "
      f"{untrimmed.cut(filler).Volume:.6f} mm3")
if tip_error > 0.025:
    fail("collar feather-tip trim exceeds 0.025 mm deviation")
top_slice = body.fuse(filler).slice(V(0, 0, 1), num(vh.socket_top_z) - 0.01)
if not top_slice:
    fail("missing completed collar top")
else:
    expected_r = start_r + (num(vh.socket_stopper_d) / 2 - start_r) * (
        num(vh.socket_top_z) - 0.01 - start) / (num(vh.socket_top_z) - start)
    if max(abs(math.hypot(p.x, p.y) - expected_r) for w in top_slice for p in w.discretize(500)) > 0.025:
        fail("completed collar rim is not round")

print("== meshes, placement and persistence")
links = list(roundd.Print.Group)
for lk in links + list(roundd.PrintWhole.Group):
    s = Part.getShape(lk)
    if not s.isValid() or len(s.Solids) != 1 or abs(bb(s).ZMin) > TOL:
        fail(f"{lk.Label}: invalid shape or not on the bed")
for i, a in enumerate(links):
    for b in links[i + 1:]:
        if Part.getShape(a).common(Part.getShape(b)).Volume > 0.01:
            fail(f"print layout intersection: {a.Label} / {b.Label}")
with open(os.path.join(HERE, "chanter_round_back_build.py")) as source:
    if source.read() != roundd.Generator.Text:
        fail("embedded generator differs from source")
print("  saved document recomputes; print links and embedded generator checked")

print("RESULT:", "all acoustic and round-back geometry checks passed" if not failures else f"{len(failures)} mismatch(es)")
sys.stdout.flush()
App.closeDocument(orig.Name)
App.closeDocument(roundd.Name)
App.closeDocument(hexref.Name)
os._exit(1 if failures else 0)
