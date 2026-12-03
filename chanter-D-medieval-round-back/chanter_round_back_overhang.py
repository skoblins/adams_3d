"""Overhang scan of the print layout of chanter-D-medieval-round-back.

For every printed part (lying on its back, including the one-piece chanter) every face is tessellated; the area facing downwards steeper than
LIMIT degrees from vertical is reported per face, with the surface type and where it is. Faces lying on the bed are
skipped. Usage: LIMIT=45 ./chanter-round-back.sh overhang   (also reachable through the wrapper)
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
LIMIT = float(os.environ.get("LIMIT", "45"))
MIN_AREA = 0.3                                   # mm2, ignore smaller flagged patches
TOLERANCE = 0.5                                  # deg, so that surfaces at exactly LIMIT are not flagged

doc = App.openDocument(os.path.join(HERE, "chanter-D-medieval-round-back.FCStd"))
failures = []
for lk in [lk for name in ("Print", "PrintWhole") for lk in doc.getObject(name).Group]:
    if lk.Label == "horn":
        continue
    shape = Part.getShape(lk)
    print(f"== {lk.Label} (lying on its back), faces steeper than {LIMIT:.0f} deg from vertical")
    total = 0.0
    rows = []
    for i, f in enumerate(shape.Faces):
        bb = f.optimalBoundingBox(False, False)
        if bb.ZMax < 0.02:
            continue                              # on the bed
        verts, tris = f.tessellate(0.05)
        sign = None
        flagged = 0.0
        worst = 0.0
        for a, b, c in tris:
            pa, pb, pc = verts[a], verts[b], verts[c]
            n = (pb - pa).cross(pc - pa)
            ln = n.Length
            if ln < 1e-12:
                continue
            if sign is None:                      # winding is consistent per face: find the outward side once
                centre = (pa + pb + pc) * (1 / 3.0)
                sign = -1.0 if shape.isInside(centre + n * (0.02 / ln), 1e-7, True) else 1.0
            nz = sign * n.z / ln
            if nz < 0:
                ang = math.degrees(math.asin(min(1.0, -nz)))
                if ang > LIMIT + TOLERANCE:
                    flagged += ln / 2
                    worst = max(worst, ang)
        if flagged > MIN_AREA:
            rows.append((flagged, worst, f.Surface.__class__.__name__, bb, f.Area))
            total += flagged
    for flagged, worst, kind, bb, area in sorted(rows, key=lambda r: -r[0]):
        print(f"  {flagged:7.1f} mm2 of {area:7.1f} (max {worst:4.0f} deg)  {kind:18s} x {bb.XMin:6.1f}..{bb.XMax:6.1f}  y {bb.YMin:6.1f}..{bb.YMax:6.1f}  z {bb.ZMin:5.1f}..{bb.ZMax:5.1f}")
        if kind == "BSplineSurface" or lk.Label == "chanter-collar-filler":
            failures.append(f"{lk.Label}: exterior overhang {flagged:.1f} mm2 at {worst:.1f} deg")
    print(f"  total flagged {total:.1f} mm2")
for failure in failures:
    print("FAIL:", failure)
sys.stdout.flush()
os._exit(1 if failures else 0)
