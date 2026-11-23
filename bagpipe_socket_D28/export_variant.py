"""Export the three parts of bagpipe_socket_D28.FCStd as binary STL, each standing on its flat face (z = 0).

Mesh settings: LinearDeflection 0.025 mm, AngularDeflection 2 deg, absolute.
"""
import math
import os

import FreeCAD as App
import MeshPart

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = os.getcwd()
doc = App.openDocument(os.path.join(HERE, "bagpipe_socket_D28.FCStd"))
for name, label in (("Body", "socket-base"), ("Body001", "socket-washer"), ("Body002", "socket-cap")):
    shape = doc.getObject(name).Shape.copy()
    shape.translate(App.Vector(0, 0, -shape.optimalBoundingBox(False, False).ZMin))
    mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.025, AngularDeflection=math.radians(2), Relative=False)
    path = os.path.join(HERE, f"{label} (Meshed).stl")
    mesh.write(path, "STL")
    b = mesh.BoundBox
    print(f"{label}: {mesh.CountFacets} facets, solid={mesh.isSolid()}, nonmanifold={mesh.hasNonManifolds()}, "
          f"{b.XLength:.1f} x {b.YLength:.1f} x {b.ZLength:.1f} mm", flush=True)
os._exit(0)
