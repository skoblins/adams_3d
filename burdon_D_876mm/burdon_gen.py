"""Build/check/export the fixed 876.096 mm round musette D sibling."""
import json
import os
import struct

import FreeCAD as App
import Mesh

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = os.getcwd()

CHANNEL_LENGTH = 876.09593
PATH = os.path.join(HERE, "Burdon.FCStd")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pitch_namespace(doc, action):
    path = os.path.join(HERE, "..", "burdon_D", "pitch_labels.py")
    with open(path, encoding="utf-8") as handle:
        source = handle.read()
    ns = {"__name__": "pitch_label_loader"}
    exec(compile(source, path, "exec"), ns)
    return ns["load"](doc, action, source)


def geometry_namespace(source):
    ns = {"__name__": "fixed_folded_geometry",
          "__file__": os.path.join(HERE, "geometry.py")}
    exec(compile(source, "embedded folded geometry", "exec"), ns)
    return ns


def new_document():
    parent = os.path.join(HERE, "..", "burdon_D")
    with open(os.path.join(parent, "burdon_gen.py"), encoding="utf-8") as handle:
        source = handle.read()
    ns = geometry_namespace(source)
    original = App.openDocument(os.path.join(parent, "Burdon.FCStd"))
    try:
        p = {key: ns["number"](getattr(original.VarSet, "folded_channel_len"
                                     if key == "channel_len" else key))
             for key in ns["P"]}
    finally:
        App.closeDocument(original.Name)
    p["channel_len"] = CHANNEL_LENGTH
    require(p["bore_d"] == 8 and p["bore_end_d"] == 10, "Expected the 8 to 10 mm parent taper.")
    doc = App.newDocument("Burdon876")
    doc.Label = "Round musette D - 876.096 mm"
    vs = doc.addObject("App::VarSet", "VarSet")
    vs.Label = "Fixed-length folded drone parameters"
    for key, value in p.items():
        kind = "Integer" if key == "turns" else "Angle" if key.endswith("_deg") else "Length"
        vs.addProperty("App::Property"+kind, key, "Folded")
        setattr(vs, key, int(value) if key == "turns" else value)
    vs.setEditorMode("channel_len", 1)
    doc.addObject("Part::Feature", "Burdon")
    doc.addObject("Part::Feature", "ChannelSpine")
    doc.addObject("Mesh::Feature", "Mesh")
    doc.addObject("App::TextDocument", "Generator")
    geometry = doc.addObject("App::TextDocument", "GeometryGenerator")
    geometry.Label = "geometry source (burdon_D/burdon_gen.py)"
    geometry.Text = source
    return doc


def parameters(doc, ns):
    p = {key: int(doc.VarSet.turns) if key == "turns"
         else ns["number"](getattr(doc.VarSet, key)) for key in ns["P"]}
    require(abs(p["channel_len"]-CHANNEL_LENGTH) < 1e-8,
            "This sibling must retain its fixed 876.09593 mm channel length.")
    return p


def check_saved(doc, p, spine, part, info):
    require(abs(doc.ChannelSpine.Shape.Length-CHANNEL_LENGTH) < 1e-4,
            "Saved sibling channel length is incorrect.")
    require(abs(doc.ChannelSpine.Shape.Length-spine.Length) < 1e-4, "Saved sibling spine is stale.")
    require(doc.Burdon.Shape.isValid() and len(doc.Burdon.Shape.Solids) == 1,
            "Saved sibling body is invalid.")
    require(doc.Burdon.Shape.cut(part).Volume+part.cut(doc.Burdon.Shape).Volume < 0.01,
            "Saved sibling body is stale.")
    require(json.loads(doc.Burdon.BuildParameters) == p, "Saved sibling parameters are stale.")
    require(doc.Burdon.IdentificationLabel == " / ".join(info["label_lines"]), "Saved label text is stale.")
    require(not any(obj.Name.startswith("Straight") for obj in doc.Objects),
            "The sibling must contain only the folded drone.")
    with open(os.path.join(HERE, "burdon_gen.py"), encoding="utf-8") as handle:
        require(doc.Generator.Text == handle.read(), "Embedded sibling generator is stale.")
    path = os.path.join(HERE, "burdon (Meshed).stl")
    with open(path, "rb") as handle:
        handle.seek(80)
        facets = struct.unpack("<I", handle.read(4))[0]
    require(os.path.getsize(path) == 84+50*facets, "Sibling STL is not binary.")
    mesh = Mesh.Mesh(path)
    require(mesh.isSolid() and mesh.CountFacets == facets, "Sibling STL reload failed.")
    require(abs(mesh.BoundBox.ZMin) < 1e-5, "Sibling STL is not on the bed.")
    require(abs(mesh.Volume-part.Volume)/part.Volume < 0.001, "Sibling STL volume does not match the body.")
    require(doc.Mesh.Mesh.isSolid() and doc.Mesh.Mesh.CountFacets == facets, "Saved document mesh is stale.")
    print(f"PASS saved folded-only sibling, embedded generator and binary STL ({facets} facets)")


def main():
    action = os.environ.get("FOLDED_ACTION", "build")
    require(action in ("build", "check", "export"), "Unknown FOLDED_ACTION.")
    require(action == "build" or os.path.isfile(PATH), "Build the sibling before checking/exporting.")
    doc = App.openDocument(PATH) if os.path.isfile(PATH) else new_document()
    try:
        ns = geometry_namespace(doc.GeometryGenerator.Text)
        p = parameters(doc, ns)
        spine, channel, part, info = ns["build"](p)
        ns["validate"](p, spine, channel, part, info)
        pitch = pitch_namespace(doc, action)
        part = pitch["top_pitch"](part, "D", ns["label_faces"], info["zT"],
                                  (0, p["start_arc_r"]), info["Rd"], info["cutter"])
        if action == "build":
            doc.Burdon.Shape = part
            doc.Burdon.Label = "Round musette D - 876.096 mm"
            doc.ChannelSpine.Shape = spine
            for name in ("BuildParameters", "IdentificationLabel"):
                if name not in doc.Burdon.PropertiesList:
                    doc.Burdon.addProperty("App::PropertyString", name, "Generator")
            doc.Burdon.BuildParameters = json.dumps(p, sort_keys=True)
            doc.Burdon.IdentificationLabel = " / ".join(info["label_lines"])
            for key in ("Rd", "Rr", "zT", "ztip", "min_wall", "channel_len"):
                name = "derived_"+key
                if name not in doc.VarSet.PropertiesList:
                    doc.VarSet.addProperty("App::PropertyLength", name, "Derived")
                setattr(doc.VarSet, name, info[key])
                doc.VarSet.setEditorMode(name, 1)
            with open(os.path.join(HERE, "burdon_gen.py"), encoding="utf-8") as handle:
                doc.Generator.Text = handle.read()
            doc.Generator.Label = "generator (burdon_gen.py)"
            doc.Burdon.Visibility = True
            doc.ChannelSpine.Visibility = False
            doc.Mesh.Visibility = False
            doc.recompute()
            ns["export_mesh"](doc)
            doc.saveAs(PATH)
            print("SAVED", PATH)
        elif action == "export":
            require(doc.Burdon.Shape.cut(part).Volume+part.cut(doc.Burdon.Shape).Volume < 0.01,
                    "Saved sibling body is stale; run build before exporting.")
            ns["export_mesh"](doc)
            doc.save()
        check_saved(doc, p, spine, part, info)
    finally:
        App.closeDocument(doc.Name)


if __name__ == "__main__":
    main()
