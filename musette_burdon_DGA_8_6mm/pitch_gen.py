"""Rebuild the pitch-marked musette head and export its print-layout meshes."""
import ast
import math
import os
import struct

import FreeCAD as App
import Mesh
import MeshPart
import Part

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = os.getcwd()

PATH = os.path.join(HERE, "musette_burdon_DGA_8_6mm.FCStd")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sources():
    with open(os.path.join(HERE, "musette_gen.py"), encoding="utf-8") as handle:
        generator = handle.read()
    with open(os.path.join(HERE, "..", "burdon_D", "pitch_labels.py"), encoding="utf-8") as handle:
        pitch = handle.read()
    with open(os.path.join(HERE, "..", "burdon_D", "burdon_gen.py"), encoding="utf-8") as handle:
        folded = handle.read()
    tree = ast.parse(folded)
    names = {"LABEL_FONT", "LABEL_CAP", "LABEL_PITCH"}
    nodes = [node for node in tree.body
             if (isinstance(node, ast.Assign)
                 and any(isinstance(target, ast.Name) and target.id in names for target in node.targets))
             or (isinstance(node, ast.FunctionDef) and node.name == "label_faces")]
    require(len(nodes) == 4, "Folded pitch font definitions are missing.")
    font = "\n\n".join(ast.get_source_segment(folded, node) for node in nodes)+"\n"
    with open(os.path.join(HERE, "pitch_gen.py"), encoding="utf-8") as handle:
        wrapper = handle.read()
    return dict(Generator=generator, PitchLabelGenerator=pitch,
                PitchFontGenerator=font, PitchBuildGenerator=wrapper)


def text_snapshots(doc, action):
    for name, source in sources().items():
        obj = doc.getObject(name)
        if action == "build":
            if obj is None:
                obj = doc.addObject("App::TextDocument", name)
            obj.Text = source
        else:
            require(obj is not None and obj.Text == source, f"{name} is missing or stale; run build.")


def build_shape(doc):
    tree = ast.parse(doc.Generator.Text)
    require(isinstance(tree.body[-1], ast.If), "Unrecognised musette generator.")
    tree.body.pop()
    ns = {"__name__": "musette_library", "__file__": os.path.join(HERE, "musette_gen.py")}
    exec(compile(tree, "embedded musette generator", "exec"), ns)
    result = ns["build"](ns["P"], with_pitch=False)
    info = result["info"]
    require(all(info["valid"].values()) and all(value == 1 for value in info["solids"].values()),
            "The musette generator returned invalid geometry.")
    require(info["clearance"]["passage_overlap"] < 1e-6
            and info["clearance"]["passage_wall"] >= 1.0,
            "The musette airways overlap or have insufficient separation.")
    base = result["body"]
    marked = ns["mark_pitch"](base, result["P"], result["pipes"], result["airways"])
    return base, marked


def export_meshes(doc):
    count = 0
    for obj in doc.Objects:
        if obj.TypeId != "Mesh::Feature" or not obj.Label.endswith(" (Meshed)"):
            continue
        count += 1
        mesh = obj.Mesh
        require(mesh.isSolid(), f"{obj.Label}: saved print mesh is not closed.")
        path = os.path.join(HERE, obj.Label+".stl")
        mesh.write(path, "STL")
        print("EXPORTED", path, mesh.CountFacets)
    require(count == 14, f"Expected 14 musette print meshes, found {count}.")


def check_stls(doc):
    count = 0
    for obj in doc.Objects:
        if obj.TypeId != "Mesh::Feature" or not obj.Label.endswith(" (Meshed)"):
            continue
        count += 1
        mesh = obj.Mesh
        path = os.path.join(HERE, obj.Label+".stl")
        with open(path, "rb") as handle:
            handle.seek(80)
            facets = struct.unpack("<I", handle.read(4))[0]
        require(os.path.getsize(path) == 84+50*facets, f"{obj.Label}: STL is not binary.")
        loaded = Mesh.Mesh(path)
        require(loaded.isSolid() and loaded.CountFacets == mesh.CountFacets,
                f"{obj.Label}: exported STL failed reload.")
        require(abs(loaded.BoundBox.ZMin) < 1e-5, f"{obj.Label}: STL is not on the bed.")
    require(count == 14, f"Expected 14 musette print meshes, found {count}.")
    print("PASS 14 closed binary print-layout STLs")


def check(doc, marked):
    actual = Part.getShape(doc.Body)
    require(actual.isValid() and len(actual.Solids) == 1, "Saved musette body is invalid.")
    require(actual.cut(marked).Volume+marked.cut(actual).Volume < 0.01,
            "Saved musette body or pitch engraving is stale.")
    require(doc.Mesh.Mesh.isSolid(), "Musette body print mesh is not closed.")
    require(abs(doc.Mesh.Mesh.Volume-marked.Volume)/marked.Volume < 0.001,
            "Musette body print mesh does not match the saved body.")
    require(abs(doc.Mesh.Mesh.BoundBox.ZMin) < 1e-5, "Musette body print mesh is not on the bed.")
    print("PASS saved musette body, embedded generators and print mesh")


def main():
    action = os.environ.get("MUSETTE_ACTION", "build")
    require(action in ("build", "check", "export"), "Unknown MUSETTE_ACTION.")
    doc = App.openDocument(PATH)
    try:
        text_snapshots(doc, action)
        base, marked = build_shape(doc)
        if action == "build":
            saved = Part.getShape(doc.Body)
            require(saved.cut(base).Volume < 0.01
                    and base.cut(saved).Volume <= base.Volume-marked.Volume+0.01,
                    "Saved musette body differs from its generator beyond the pitch engraving.")
            doc.Body.Shape = marked
            printed = marked.copy()
            printed.rotate(App.Vector(), App.Vector(1, 0, 0), 180)
            bb = printed.optimalBoundingBox()
            printed.translate(App.Vector(10-bb.XMin, 10-bb.YMin, -bb.ZMin))
            mesh = MeshPart.meshFromShape(Shape=printed, LinearDeflection=0.025,
                                         AngularDeflection=math.radians(2), Relative=False)
            require(mesh.isSolid(), "Musette body meshing failed.")
            doc.Mesh.Mesh = mesh
            doc.recompute()
            doc.save()
            print("SAVED", PATH)
        check(doc, marked)
        if action in ("build", "export"):
            export_meshes(doc)
        check_stls(doc)
    finally:
        App.closeDocument(doc.Name)


if __name__ == "__main__":
    main()
