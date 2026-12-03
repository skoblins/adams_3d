"""Checks of chanter-D-conical-bore for every preset in design.json.

The saved document is opened; each preset is applied to the VarSet in memory and recomputed (the document is
never saved). Per preset it prints and checks:
  * recompute state, constrained rear profiles and single valid solids (chanter, horn, collar filler, print links);
  * the Bore cone (Part::Cone, z = 0 .. pipe_len) and the bore diameter measured at both ends of the cone;
  * hole layout: centres >= MIN_HOLE_SPACING apart along the axis, every hole inside the cone bore section
    (clear of the horn plug below z=0 and the reed seat above z=pipe_len), below the collar flare;
  * every hole: measured diameter against hole_N_ratio * local bore diameter; the distance along the hole axis
    from the bore axis to the outer surface and the chimney (bore wall to outer surface on the same ray, as
    acoustics/d_chanter/capture.py exit_distance); the cutter must reach beyond the outer surface;
  * minimum wall between the bore and the outer surface and the flat back along the pipe (>= MIN_WALL);
  * overhangs of the printed chanter and collar filler (as in round-back: curved exterior or filler above LIMIT fails);
  * the one-piece print fits a 250 x 210 x 220 mm bed, the Print layout does not intersect, the embedded generator
    equals chanter_conical_build.py.
Exit status is non-zero on any failure. Usage: ./chanter-conical.sh check  (LIMIT=45 deg by default)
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
sys.dont_write_bytecode = True
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import chanter_conical_build as B  # noqa: E402

V = App.Vector
BED = (250.0, 210.0, 220.0)
MIN_WALL = 2.5            # mm
MIN_HOLE_SPACING = 8.0    # mm, centre to centre along the axis
D_TOL = 0.01              # mm, bore and hole diameters
LIMIT = float(os.environ.get("LIMIT", "45"))
MIN_AREA = 0.3            # mm2, ignore smaller flagged overhang patches
ANGLE_TOL = 0.5           # deg, so that surfaces at exactly LIMIT are not flagged
LINEAR_DEFLECTION = 0.025              # mm, STL export
ANGULAR_DEFLECTION = math.radians(2)   # rad, STL export

num = lambda q: float(getattr(q, "Value", q))
bb = lambda shape: shape.optimalBoundingBox(False, False)   # the plain box of lofted B-spline faces is loose


def mesh(shape):
    import MeshPart
    return MeshPart.meshFromShape(Shape=shape, LinearDeflection=LINEAR_DEFLECTION,
                                  AngularDeflection=ANGULAR_DEFLECTION, Relative=False)


def exit_distance(shape, origin, direction):
    """Distance along the ray from `origin` (inside `shape`) to where it leaves `shape` (capture.py method)."""
    if not shape.isInside(origin, 1e-8, True):
        raise ValueError("ray does not start inside the solid")
    lo = 0.0
    for i in range(1, 241):
        hi = i * 0.25
        if not shape.isInside(origin + direction * hi, 1e-8, True):
            for _ in range(32):
                mid = (lo + hi) / 2
                if shape.isInside(origin + direction * mid, 1e-8, True):
                    lo = mid
                else:
                    hi = mid
            return (lo + hi) / 2
        lo = hi
    raise ValueError("ray has no exit within 60 mm")


def axis_wires(shape, z):
    """(innermost, outermost) closed wires around the axis in the slice of `shape` at height z."""
    around = []
    for w in shape.slice(V(0, 0, 1), z):
        box = w.BoundBox
        if w.isClosed() and box.XMin < -1e-6 < 1e-6 < box.XMax and box.YMin < 0 < box.YMax:
            around.append(w)
    if not around:
        return None, None
    around.sort(key=lambda w: w.BoundBox.DiagonalLength)
    return around[0], around[-1]


def bore_d(p, z):
    return p["bore_bell_d"] + (p["bore_reed_d"] - p["bore_bell_d"]) * z / p["pipe_len"]


def check_preset(doc, name, design):
    """Apply preset `name` in memory, recompute and check. Returns (failures, info)."""
    failures = []

    def fail(msg):
        failures.append(f"[{name}] {msg}")
        print("  FAIL:", msg)

    B.apply_preset(doc, name, design)
    doc.recompute()
    vs = doc.getObject("VarSet")
    p = dict(pipe_len=num(vs.pipe_len), bore_bell_d=num(vs.bore_bell_d), bore_reed_d=num(vs.bore_reed_d))
    L = p["pipe_len"]
    print(f"==== preset {name}: {design['presets'][name]['description']}")
    print(f"     pipe_len {L:.2f} mm; bore {p['bore_bell_d']:.3f} mm at the bell (z=0) -> {p['bore_reed_d']:.3f} mm at the reed (z={L:.2f})")

    print("== solids")
    try:
        B.check(doc)
    except RuntimeError as e:
        fail(str(e))
        return failures, {}
    chanter, body, bores = doc.Chanter.Shape, doc.RoundBody.Shape, doc.Bores.Shape
    for lk in B.print_links(doc):
        s = Part.getShape(lk)
        if not s.isValid() or len(s.Solids) != 1 or abs(bb(s).ZMin) > 1e-3:
            fail(f"{lk.Label}: invalid shape, several solids or not on the bed")

    print("== bore")
    cone = doc.Bore
    cb = cone.Shape.BoundBox
    if cone.TypeId != "Part::Cone" or abs(cb.ZMin) > 1e-9 or abs(cb.ZMax - L) > 1e-9 \
            or abs(num(cone.Radius1) * 2 - p["bore_bell_d"]) > 1e-9 or abs(num(cone.Radius2) * 2 - p["bore_reed_d"]) > 1e-9:
        fail(f"Bore is not the cone z=0..pipe_len: {cone.TypeId} z {cb.ZMin}..{cb.ZMax} r {cone.Radius1}/{cone.Radius2}")
    print(f"  Bore cone z {cb.ZMin:.4f} .. {cb.ZMax:.4f};  BellBore z {doc.BellBore.Shape.BoundBox.ZMin:.3f} .. "
          f"{doc.BellBore.Shape.BoundBox.ZMax:.3f} (d {2 * num(doc.BellBore.Radius):.3f});  ReedSeat from z {doc.ReedSeat.Shape.BoundBox.ZMin:.3f} (d {2 * num(doc.ReedSeat.Radius):.3f})")
    for z in (0.05, L - 0.05):
        inner, _outer = axis_wires(chanter, z)
        d = 2 * math.sqrt(Part.Face(inner).Area / math.pi) if inner else float("nan")
        want = bore_d(p, z)
        ok = abs(d - want) <= D_TOL
        print(f"  measured bore at z={z:7.2f}: d {d:.4f} mm (expected {want:.4f})  {'ok' if ok else 'MISMATCH'}")
        if not ok:
            fail(f"bore diameter at z={z}: {d:.4f} != {want:.4f}")

    print("== holes (axis = distance along the hole axis from the bore axis to the outer surface;"
          " chimney = bore wall to outer surface)")
    holes = []
    for i in range(B.N_HOLES):
        z, az = num(getattr(vs, f"hole_{i}_z")), num(getattr(vs, f"hole_{i}_angle"))
        ratio, d_param = num(getattr(vs, f"hole_{i}_ratio")), num(getattr(vs, f"hole_{i}_d"))
        a = math.radians(az)
        u = V(math.sin(a), -math.cos(a), 0)
        origin = V(0, 0, z)
        want = ratio * bore_d(p, z)
        axis = exit_distance(body, origin, u)
        r_wall = exit_distance(bores, origin, u)
        chimney = axis - r_wall
        t = (r_wall + axis) / 2
        centre = origin + u * t
        meas = float("nan")
        for w in chanter.slice(u, t):
            pts = w.discretize(720)
            dist = [(q - centre).Length for q in pts]
            if w.isClosed() and max(dist) < want:
                meas = 2 * sum(dist) / len(dist)
                if max(dist) - min(dist) > 1e-3:
                    fail(f"hole {i} section is not round ({min(dist):.4f}..{max(dist):.4f})")
        cutter = num(doc.getObject(f"Hole{i}").Height)
        ok = abs(meas - want) <= D_TOL and abs(d_param - want) <= 1e-9
        print(f"  hole {i}: z {z:6.1f}  azimuth {az:6.1f}  ratio {ratio:5.3f}  local bore {bore_d(p, z):6.3f}  "
              f"d {meas:6.3f} (expected {want:6.3f})  axis {axis:6.3f}  chimney {chimney:6.3f}  {'ok' if ok else 'MISMATCH'}")
        if not ok:
            fail(f"hole {i} diameter {meas:.4f} (parameter {d_param:.4f}) != {want:.4f}")
        if cutter < axis + 1.0:
            fail(f"hole {i} cutter ({cutter:.2f} mm) does not pass through the wall ({axis:.2f} mm)")
        holes.append(dict(i=i, z=z, d=want, angle=az, axis=axis, chimney=chimney))

    print(f"== hole layout (spacing >= {MIN_HOLE_SPACING} mm; inside the cone bore 0 .. {L:.2f}; below the collar flare)")
    flare = num(vs.socket_start_z)
    order = sorted(holes, key=lambda h: h["z"])
    gaps = [(b["z"] - a["z"], a["i"], b["i"]) for a, b in zip(order, order[1:])]
    print("  centre spacing: " + ", ".join(f"{a}-{b} {g:.1f}" for g, a, b in gaps))
    g, a_, b_ = min(gaps)
    print(f"  minimum spacing {g:.2f} mm (holes {a_}-{b_})")
    if g < MIN_HOLE_SPACING - 1e-9:
        fail(f"holes {a_} and {b_} are {g:.2f} mm apart (< {MIN_HOLE_SPACING} mm)")
    lo, hi = order[0], order[-1]
    print(f"  lowest hole edge z {lo['z'] - lo['d'] / 2:.2f} (horn plug ends at 0); highest hole edge z {hi['z'] + hi['d'] / 2:.2f} "
          f"(reed seat starts at {L:.2f}, collar flare at {flare:.2f})")
    for h in holes:
        if h["z"] - h["d"] / 2 <= 0:
            fail(f"hole {h['i']} reaches the horn plug (lower edge z={h['z'] - h['d'] / 2:.2f})")
        if h["z"] + h["d"] / 2 >= L:
            fail(f"hole {h['i']} reaches the reed seat (upper edge z={h['z'] + h['d'] / 2:.2f} >= {L:.2f})")
        if h["z"] + h["d"] / 2 >= flare:
            fail(f"hole {h['i']} reaches the collar flare (upper edge z={h['z'] + h['d'] / 2:.2f} >= {flare:.2f})")
    covered = doc.CollarFiller.Shape.common(doc.Holes.Shape).Volume
    if covered > 1e-6:
        fail(f"collar filler covers a hole ({covered:.4f} mm3)")

    print(f"== minimum wall along the pipe (>= {MIN_WALL} mm)")
    near_hole = lambda z: any(abs(z - h["z"]) < h["d"] / 2 + 1.0 for h in holes)
    outer_min = back_min = (float("inf"), None)
    n = 0
    z = 0.5
    while z <= L - 0.5 + 1e-9:
        if not near_hole(z):            # finished instrument: bore wire to outer wire
            inner, outer = axis_wires(chanter, z)
            if inner is None or inner is outer:
                fail(f"no bore/outer section at z={z:.1f}")
            else:
                w = inner.distToShape(outer)[0]
                back = outer.BoundBox.YMax - inner.BoundBox.YMax
                outer_min = min(outer_min, (w, z))
                back_min = min(back_min, (back, z))
                n += 1
        # unholed exterior over the whole length (including the hole windows) against the nominal cone
        _i, ring = axis_wires(body, z)
        w = ring.distToShape(Part.Vertex(V(0, 0, z)))[0] - bore_d(p, z) / 2
        outer_min = min(outer_min, (w, z))
        back_min = min(back_min, (ring.BoundBox.YMax - bore_d(p, z) / 2, z))
        z += 2.0
    print(f"  {n} finished sections (outside the hole windows) and {int(L / 2)} exterior sections")
    print(f"  minimum wall to the outer surface: {outer_min[0]:.3f} mm at z={outer_min[1]:.1f}")
    print(f"  minimum wall to the flat back:     {back_min[0]:.3f} mm at z={back_min[1]:.1f}")
    for label, (w, zz) in (("outer surface", outer_min), ("flat back", back_min)):
        if w < MIN_WALL:
            fail(f"wall to the {label} {w:.3f} mm < {MIN_WALL} mm at z={zz:.1f}")

    failures += [f"[{name}] {f}" for f in overhang(doc)]

    print("== one-piece print (PrintWhole) on the bed")
    s = Part.getShape(doc.PrintChanter)
    box = bb(s)
    ok = box.XLength <= BED[0] and box.YLength <= BED[1] and box.ZLength <= BED[2] \
        and box.XMin >= -1e-6 and box.YMin >= -1e-6 and abs(box.ZMin) < 1e-3
    print(f"  chanter-whole: footprint {box.XLength:.1f} x {box.YLength:.1f} mm, height {box.ZLength:.1f} mm, "
          f"x from {box.XMin:.1f}, y from {box.YMin:.1f}, z from {box.ZMin:.3f}; bed {BED[0]:.0f} x {BED[1]:.0f} x {BED[2]:.0f}: "
          f"margin {BED[0] - box.XLength:.1f} / {BED[1] - box.YLength:.1f} / {BED[2] - box.ZLength:.1f} mm  {'ok' if ok else 'DOES NOT FIT'}")
    if not ok:
        fail("one-piece print does not fit the bed")
    links = B.print_links(doc)
    for k, a in enumerate(links):
        for b in links[k + 1:]:
            if Part.getShape(a).common(Part.getShape(b)).Volume > 0.01:
                fail(f"print layout intersection: {a.Label} / {b.Label}")
    with open(os.path.join(HERE, "chanter_conical_build.py")) as source:
        if source.read() != doc.Generator.Text:
            fail("embedded generator differs from chanter_conical_build.py")

    print("== export meshes")
    meshes = {}
    for lk in B.print_links(doc):
        m = mesh(Part.getShape(lk))
        # the filler's rim has a few touching facets (as in round-back): closed and manifold is required there
        strict = lk.Label != "chanter-collar-filler"
        ok = m.isSolid() and not m.hasNonManifolds() and not (strict and m.hasSelfIntersections())
        print(f"  {lk.Label}: {m.CountFacets} facets, closed={m.isSolid()}, non-manifold={m.hasNonManifolds()}, "
              f"self-intersections={m.hasSelfIntersections()}  {'ok' if ok else 'BAD'}")
        if not ok:
            fail(f"{lk.Label}: export mesh is not a clean closed solid")
        meshes[lk.Label] = m

    info = dict(meshes=meshes, holes=holes, outer_min=outer_min, back_min=back_min, bed=(box.XLength, box.YLength, box.ZLength),
                volumes={n_: doc.getObject(n_).Shape.Volume for n_ in ("Chanter", "Horn", "CollarFiller")})
    print(f"  preset {name}: {'passed' if not failures else f'{len(failures)} failure(s)'}")
    return failures, info


def overhang(doc):
    """Faces of the printed chanter and filler facing down steeper than LIMIT from vertical (as in round-back)."""
    failures = []
    for lk in B.print_links(doc):
        if lk.Label == "horn":
            continue
        shape = Part.getShape(lk)
        print(f"== overhang: {lk.Label} (lying on its back), faces steeper than {LIMIT:.0f} deg from vertical")
        total = 0.0
        rows = []
        for f in shape.Faces:
            fb = f.optimalBoundingBox(False, False)
            if fb.ZMax < 0.02:
                continue                              # on the bed
            verts, tris = f.tessellate(0.05)
            sign = None
            flagged = worst = 0.0
            for a, b, c in tris:
                pa, pb, pc = verts[a], verts[b], verts[c]
                nrm = (pb - pa).cross(pc - pa)
                ln = nrm.Length
                if ln < 1e-12:
                    continue
                if sign is None:                      # winding is consistent per face: find the outward side once
                    centre = (pa + pb + pc) * (1 / 3.0)
                    sign = -1.0 if shape.isInside(centre + nrm * (0.02 / ln), 1e-7, True) else 1.0
                nz = sign * nrm.z / ln
                if nz < 0:
                    ang = math.degrees(math.asin(min(1.0, -nz)))
                    if ang > LIMIT + ANGLE_TOL:
                        flagged += ln / 2
                        worst = max(worst, ang)
            if flagged > MIN_AREA:
                rows.append((flagged, worst, f.Surface.__class__.__name__, fb, f.Area))
                total += flagged
        for flagged, worst, kind, fb, area in sorted(rows, key=lambda r: -r[0]):
            print(f"  {flagged:7.1f} mm2 of {area:7.1f} (max {worst:4.0f} deg)  {kind:18s} x {fb.XMin:6.1f}..{fb.XMax:6.1f}"
                  f"  y {fb.YMin:6.1f}..{fb.YMax:6.1f}  z {fb.ZMin:5.1f}..{fb.ZMax:5.1f}")
            if kind == "BSplineSurface" or lk.Label == "chanter-collar-filler":
                failures.append(f"{lk.Label}: exterior overhang {flagged:.1f} mm2 at {worst:.1f} deg")
                print("  FAIL:", failures[-1])
        print(f"  total flagged {total:.1f} mm2 (internal arches, plugs and barbs are expected)")
    return failures


def open_doc():
    for doc in App.listDocuments().values():
        if os.path.basename(doc.FileName or "") == os.path.basename(B.FCSTD):
            return doc, False
    return App.openDocument(B.FCSTD), True


def main():
    design = B.load_design()
    doc, opened = open_doc()
    failures = []
    try:
        for name in design["presets"]:
            failures += check_preset(doc, name, design)[0]
    finally:
        if opened:
            App.closeDocument(doc.Name)      # never saved: the presets were applied in memory only
    print()
    for f in failures:
        print("FAIL:", f)
    print("RESULT:", "all checks passed for presets " + ", ".join(design["presets"]) if not failures
          else f"{len(failures)} failure(s)")
    sys.stdout.flush()
    os._exit(1 if failures else 0)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:                 # freecadcmd -c would exit 0 after an uncaught exception
        print(f"CHECK FAILED: {type(e).__name__}: {e}")
        sys.stdout.flush()
        os._exit(1)
