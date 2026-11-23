"""bagpipe_socket_D28: BagPipeSocket enlarged for a Ø28.1 spigot (bore Ø28.4, thread M36 x 2).

Derives bagpipe_socket_D28.FCStd from ../bagpipe_socket/BagPipeSocket.FCStd, which is opened read-only and
never saved. Everything in that document hangs off `r_in` (the plug radius), so the variant only needs

  * r_in 10 -> 14: bore R14.2 (Ø28.4) as before = r_in + eps_loose; the thread radius r_out follows (r_in + 4 = 18);
  * the two hard-coded flange radii of the washer and the cap (29 mm) follow the bore: bore + 18.8 mm.

Run:  flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '<abs path>/make_variant.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
"""
import os

import FreeCAD as App

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = os.getcwd()
SRC = os.path.join(HERE, "..", "bagpipe_socket", "BagPipeSocket.FCStd")
OUT = os.path.join(HERE, "bagpipe_socket_D28.FCStd")
R_IN = 14.0
FLANGE_EXTRA = "18.8 mm"            # flange radius of washer and cap = bore radius + this (10.2 + 18.8 = 29 in the original)

doc = App.openDocument(SRC)
vs = doc.getObject("VarSet")
vs.r_in = R_IN
bore_plus = f"VarSet.r_in + VarSet.eps_loose + {FLANGE_EXTRA}"
doc.getObject("Sketch001").setExpression("Constraints[8]", bore_plus)      # washer outer radius
doc.getObject("Sketch002").setExpression("Constraints[17]", bore_plus)     # cap flange radius
for o in doc.Objects:
    if "M28" in o.Label:
        o.Label = o.Label.replace("M28", "M36")
doc.recompute()

bad = [o.Name for o in doc.Objects if {"Invalid", "Error"} & set(o.State)]
if bad:
    raise RuntimeError(f"objects failed to recompute: {bad}")
for name in ("Body", "Body001", "Body002"):
    s = doc.getObject(name).Shape
    if not s.isValid() or len(s.Solids) != 1:
        raise RuntimeError(f"{name}: valid={s.isValid()} solids={len(s.Solids)}")
doc.saveAs(OUT)
print("saved", OUT)
os._exit(0)
