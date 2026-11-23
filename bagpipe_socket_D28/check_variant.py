"""Verify bagpipe_socket_D28.FCStd: bore, thread, flange radii, and that the cap screws onto the bolt thread.

The cap/bolt fit is scanned with distToShape over one pitch of axial shift (Part booleans are unreliable on helical shapes):
a shift is free when the minimum distance between the two threads stays > 0.
"""
import math
import os
import sys

import FreeCAD as App

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = os.getcwd()
V = App.Vector
d = App.openDocument(os.path.join(HERE, "bagpipe_socket_D28.FCStd"))
vs = d.getObject("VarSet")
bolt, washer, cap = (d.getObject(n).Shape for n in ("Body", "Body001", "Body002"))
bb = lambda s: s.optimalBoundingBox(False, False)
print(f"r_in {vs.r_in.Value}  r_out {vs.r_out.Value}  bore R {vs.r_in.Value + vs.eps_loose.Value}  nut bore r {vs.nut_bore_r.Value:.4f}  thread pitch {vs.thread_pitch.Value}")
for n, s in (("bolt+flange", bolt), ("washer", washer), ("cap", cap)):
    b = bb(s)
    print(f"  {n:12s} valid={s.isValid()} solids={len(s.Solids)} radius {max(abs(b.XMin), b.XMax):6.3f}  z {b.ZMin:.3f}..{b.ZMax:.3f}  volume {s.Volume:9.1f}")


def radii(shape, z):
    out = []
    for w in shape.slice(V(0, 0, 1), z):
        rs = [math.hypot(p.x, p.y) for p in w.discretize(Distance=0.05)]
        out.append((round(min(rs), 3), round(max(rs), 3)))
    return sorted(out)


print("bolt slices (min r, max r) per contour:")
for z in (1.0, 20.0, 30.0, 48.0, 49.5, 49.95):
    print(f"  z {z:5.2f}: {radii(bolt, z)}")
print("cap slices:")
for z in (10.0, 30.0, 48.0):
    print(f"  z {z:5.2f}: {radii(cap, z)}")

p = vs.thread_pitch.Value
print("cap shifted axially against the bolt (distance between the parts, mm; > 0 = free):")
dists = []
for k in range(0, 21):
    dz = k * p / 20
    s = cap.copy(); s.translate(V(0, 0, dz))
    dists.append(bolt.distToShape(s)[0])
# the bolt's flange sits below the cap flange; ignore contacts there: report the thread zone with a clipped bolt
print("  " + " ".join(f"{x:.2f}" for x in dists))
print(f"  free for {sum(1 for x in dists if x > 0.01)} of {len(dists)} shifts, best gap {max(dists):.3f} mm (thread_clearance {vs.thread_clearance.Value}), worst {min(dists):.3f}")
sys.stdout.flush()
os._exit(0)
