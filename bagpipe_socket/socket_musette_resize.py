"""Set the combined document's musette socket insertion envelope and export its STLs."""
import math
import os
import struct

import FreeCAD as App
import MeshPart

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = os.getcwd()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def configure(doc):
    part = doc.MusetteSocket
    vs = part.Parameters
    if 'flange_d' not in vs.PropertiesList:
        vs.addProperty('App::PropertyLength', 'flange_d', 'Insertion envelope')
    vs.flange_d = 58
    ref = vs.Name
    for body, constraint, expression in (
        (part.Base, 14, f'{ref}.flange_d / 2 - {ref}.r_in - {ref}.eps_loose'),
        (part.Washer, 8, f'{ref}.flange_d / 2'),
        (part.Cap, 16, f'{ref}.flange_d / 2'),
    ):
        sketch = next(o for o in body.Group if o.TypeId == 'Sketcher::SketchObject')
        require(sketch.Constraints[constraint].Type == 'DistanceX',
                'Unexpected flange constraint in ' + sketch.Name)
        sketch.setExpression(f'Constraints[{constraint}]', expression)
    doc.recompute()
    return part


def validate(doc):
    bad = [o.Name for o in doc.Objects if {'Error', 'Invalid'} & set(o.State)]
    require(not bad, 'Failed objects: ' + str(bad))
    for group in (doc.StandardSocket, doc.MusetteSocket):
        for body in (o for o in group.Group if o.TypeId == 'PartDesign::Body'):
            shape = body.Shape
            require(shape.isValid() and len(shape.Solids) == 1, 'Invalid solid: ' + body.Name)
            box = shape.optimalBoundingBox(False, False)
            diameter = max(box.XLength, box.YLength)
            require(diameter <= 58.00001, 'Insertion target exceeded: ' + body.Name)
            print('DIAMETER', body.Label, diameter, flush=True)
    part = doc.MusetteSocket
    vs = part.Parameters
    require(abs(vs.r_in.Value + vs.eps_loose.Value - 14.2) < 1e-8, 'Wrong bore')
    require(vs.l_in.Value == 50, 'Wrong sleeve length')
    gaps = []
    for k in range(21):
        cap = part.Cap.Shape.copy()
        cap.translate(App.Vector(0, 0, k * vs.thread_pitch.Value / 20))
        gaps.append(part.Base.Shape.distToShape(cap)[0])
    require(abs(max(gaps) - 0.2) < 0.015, 'Thread clearance changed: ' + str(gaps))
    print('THREAD maximum aligned phase gap', max(gaps), flush=True)


def run():
    path = os.path.join(HERE, 'BagPipeSocket.FCStd')
    doc = App.openDocument(path)
    standard = {n: doc.getObject(n).Shape.copy() for n in ('Body', 'Body001', 'Body002')}
    part = configure(doc)
    validate(doc)
    for name, old in standard.items():
        require(abs(doc.getObject(name).Shape.Volume - old.Volume) < 1e-7,
                'Standard socket changed: ' + name)

    # Keep the one-time integration recipe consistent with the insertion envelope.
    generator = doc.SocketVariantGenerator
    anchor = "source.recompute()\nfor name in ('Body', 'Body001', 'Body002'):"
    setup = """source.VarSet.addProperty('App::PropertyLength', 'flange_d', 'Insertion envelope')
source.VarSet.flange_d = 58
source.Sketch.setExpression('Constraints[14]', 'VarSet.flange_d / 2 - VarSet.r_in - VarSet.eps_loose')
source.Sketch001.setExpression('Constraints[8]', 'VarSet.flange_d / 2')
source.Sketch002.setExpression('Constraints[16]', 'VarSet.flange_d / 2')
"""
    if 'source.VarSet.flange_d = 58' not in generator.Text:
        require(anchor in generator.Text, 'Unrecognized integration recipe')
        generator.Text = generator.Text.replace(anchor, setup + anchor, 1)

    for key in ('Base', 'Washer', 'Cap'):
        body = getattr(part, key)
        label = 'socket-musette-' + key.lower()
        shape = body.Shape.copy()
        shape.translate(App.Vector(0, 0, -shape.optimalBoundingBox(False, False).ZMin))
        mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.025,
                                      AngularDeflection=math.radians(2), Relative=False)
        require(mesh.isSolid() and not mesh.hasNonManifolds(), 'Invalid mesh: ' + label)
        require(not mesh.getSelfIntersections(), 'Self-intersections: ' + label)
        target = os.path.join(HERE, label + ' (Meshed).stl')
        mesh.write(target, 'STL')
        with open(target, 'rb') as f:
            f.seek(80)
            count = struct.unpack('<I', f.read(4))[0]
        require(count == mesh.CountFacets and os.path.getsize(target) == 84 + 50 * count,
                'Invalid binary STL: ' + label)
        obj = next(o for o in doc.Objects if o.TypeId == 'Mesh::Feature' and o.Label == label + ' (Meshed)')
        obj.Mesh = mesh
        print('EXPORTED', label, count, flush=True)
    script = doc.getObject('MusetteEnvelopeGenerator')
    if script is None:
        script = doc.addObject('App::TextDocument', 'MusetteEnvelopeGenerator')
    script.Label = 'generator (socket_musette_resize.py)'
    script.Text = open(__file__).read()
    doc.recompute()
    doc.save()
    App.closeDocument(doc.Name)
    doc = App.openDocument(path)
    validate(doc)
    for name, old in standard.items():
        current = doc.getObject(name).Shape
        require(abs(current.Volume - old.Volume) < 1e-7, 'Saved standard changed: ' + name)
        require(old.cut(current).Volume < 1e-6 and current.cut(old).Volume < 1e-6,
                'Saved standard geometry changed: ' + name)
    print('VERIFIED saved variants and preserved standard geometry', flush=True)
    App.closeDocument(doc.Name)


if __name__ == '__main__':
    run()
