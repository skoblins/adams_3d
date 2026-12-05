"""Pitch engraving helpers shared by the drone generators."""
import math

import FreeCAD as App
import Part


def load(doc, action, source):
    obj = doc.getObject("PitchLabelGenerator")
    if action == "build":
        if obj is None:
            obj = doc.addObject("App::TextDocument", "PitchLabelGenerator")
            obj.Label = "generator (pitch_labels.py)"
        obj.Text = source
    if obj is None or obj.Text != source:
        raise ValueError("Embedded pitch label generator is missing or stale; run build.")
    ns = {"__name__": "pitch_label_library"}
    exec(compile(obj.Text, "embedded pitch_labels.py", "exec"), ns)
    return ns


def top_pitch(part, note, faces, z, center, radius, avoid=None):
    """Engrave upright text on a top face with at least 0.8 mm of backing."""
    v = App.Vector
    face = Part.makeCompound([f.mirror(v(), v(1, 0, 0)) for f in faces([note])])
    area = face.Area
    for r in range(14, int(radius)-4, 3):
        for i in range(24):
            angle = 2*math.pi*i/24
            x, y = center[0]+r*math.cos(angle), center[1]+r*math.sin(angle)
            profile = face.translated(v(x, y, z+0.01))
            if any(math.hypot(vertex.X-center[0], vertex.Y-center[1]) > radius-3.5
                   for vertex in profile.Vertexes):
                continue
            backing = Part.makeCompound([f.extrude(v(0, 0, -1.21)) for f in profile.Faces])
            if abs(part.common(backing).Volume-area*1.2) > 1e-3:
                continue
            cutter = Part.makeCompound([f.extrude(v(0, 0, -0.41)) for f in profile.Faces])
            if avoid is not None and cutter.distToShape(avoid)[0] < 0.8:
                continue
            result = part.cut(cutter).removeSplitter()
            if not result.isValid() or len(result.Solids) != 1:
                continue
            if abs(part.Volume-result.Volume-area*0.4) > 1e-3:
                continue
            print(f"PASS top pitch '{note}': 0.4 mm deep, at least 0.8 mm backing")
            return result
    raise ValueError(f"No safe top-face position for pitch label '{note}'.")
