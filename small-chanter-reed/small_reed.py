#!/usr/bin/env python3
"""Build, check and export a smaller sibling of the reduced-airflow chanter reed."""

import hashlib
import math
import os
import struct
import sys
import traceback

import FreeCAD as App
import Mesh
import MeshPart
import Part

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = os.path.join(os.getcwd(), "small-chanter-reed")

ROOT = os.path.dirname(HERE)
SOURCE = os.path.join(ROOT, "stroik", "stroik.FCStd")
PROJECT = os.path.join(HERE, "small-chanter-reed.FCStd")
SOURCE_SHA256 = "3650d4dc72317473f7c2b67be41abf3af71c99357b907638f6740f4da7c11319"
LIGATURE_STL = "reed-ligature-PETG (Meshed).stl"


def source_hash():
    with open(SOURCE, "rb") as stream:
        return hashlib.sha256(stream.read()).hexdigest()


def valid_solid(obj):
    shape = obj.Shape
    if shape.isNull() or not shape.isValid() or len(shape.Solids) != 1:
        raise ValueError(f"{obj.Label}: expected one valid solid")
    return shape


def remove_body(doc, name):
    body = doc.getObject(name)
    for obj in reversed(body.Group):
        doc.removeObject(obj.Name)
    doc.removeObject(name)


def ligature_parameters(params):
    for name, value in (("clip_height", 5.0), ("clip_radial_clearance", 0.10),
                        ("clip_wall", 1.5), ("clip_opening", 5.8),
                        ("clip_preload", 0.10)):
        if name not in params.PropertiesList:
            params.addProperty("App::PropertyLength", name, "PETG ligature")
            setattr(params, name, value)


def ligature_shape(doc):
    p = doc.VarSet
    r = p.d_outer.Value
    height = p.clip_height.Value
    inner = r + p.clip_radial_clearance.Value
    outer = inner + p.clip_wall.Value
    opening = p.clip_opening.Value
    preload = p.clip_preload.Value
    z0 = p.leaf_len.Value - height
    if not (0 < height <= p.leaf_len.Value and 0 < opening < 2 * r
            and p.clip_wall.Value > 0 and p.clip_radial_clearance.Value > 0
            and 0 < preload < p.leaf_end_thickness.Value):
        raise ValueError("Invalid PETG ligature dimensions")

    def pad_y(z):
        thickness = (p.leaf_end_thickness.Value +
                     (p.leaf_start_thickness.Value - p.leaf_end_thickness.Value)
                     * z / p.leaf_len.Value)
        return -0.6 * r - thickness + preload

    v = App.Vector
    ring = Part.makeCylinder(outer, height).cut(Part.makeCylinder(inner, height))
    profile = Part.makePolygon([
        v(-outer, -outer, 0), v(-outer, pad_y(z0), 0),
        v(-outer, pad_y(z0 + height), height), v(-outer, -outer, height),
        v(-outer, -outer, 0)])
    pad = Part.Face(profile).extrude(v(2 * outer, 0, 0)).common(
        Part.makeCylinder(inner + 0.05, height))
    slot = Part.makeBox(opening, outer + 1, height,
                        v(-opening / 2, 0, 0))
    shape = ring.fuse(pad).cut(slot).removeSplitter()
    shape.translate(v(0, 0, z0))
    if shape.isNull() or not shape.isValid() or len(shape.Solids) != 1:
        raise ValueError("PETG ligature is not one valid solid")
    return shape


def update_ligature(doc):
    ligature_parameters(doc.VarSet)
    obj = doc.getObject("PETGLigature")
    if obj is None:
        obj = doc.addObject("Part::Feature", "PETGLigature")
    obj.Label = "PETG snap ligature"
    obj.Shape = ligature_shape(doc)
    obj.Visibility = True
    if doc.getObject("Body003"):
        doc.Body003.Visibility = False


def ligature_mesh(shape):
    shape = shape.copy()
    shape.translate(App.Vector(0, 0, -shape.BoundBox.ZMin))
    mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.025,
                                 AngularDeflection=math.radians(2), Relative=False)
    if not mesh.isSolid():
        raise ValueError("PETG ligature mesh is not closed")
    return mesh


def check_ligature(doc, check_stl=True):
    p = doc.VarSet
    clip = valid_solid(doc.PETGLigature)
    expected = ligature_shape(doc)
    difference = clip.cut(expected).Volume + expected.cut(clip).Volume
    if difference > 1e-6:
        raise ValueError(f"PETG ligature is stale: {difference:.8f} mm3 difference")
    z0 = p.leaf_len.Value - p.clip_height.Value
    if (abs(clip.BoundBox.ZMin - z0) > 1e-7 or
            abs(clip.BoundBox.ZMax - p.leaf_len.Value) > 1e-7 or
            doc.Sketch025.Shape.BoundBox.ZMax >= z0):
        raise ValueError("PETG ligature does not clear the air window or plug")
    inner = p.d_outer.Value + p.clip_radial_clearance.Value
    outer = inner + p.clip_wall.Value
    if abs(clip.BoundBox.XLength - 2 * outer) > 1e-6:
        raise ValueError("PETG ligature outside diameter is incorrect")
    half_gap = p.clip_opening.Value / 2
    y = math.sqrt(((inner + outer) / 2)**2 - half_gap**2)
    z = z0 + p.clip_height.Value / 2
    if (clip.isInside(App.Vector(half_gap - 0.01, y, z), 1e-7, True) or
            not clip.isInside(App.Vector(half_gap + 0.01, y, z), 1e-7, True)):
        raise ValueError("PETG ligature snap opening is incorrect")
    overlap = clip.common(doc.Body007.Shape).Volume
    if overlap > 1e-6:
        raise ValueError(f"PETG ligature intersects the reed body: {overlap:.8f} mm3")
    tongue = doc.Body002.Shape.copy()
    tongue.translate(App.Vector(0, -0.6 * p.d_outer.Value - tongue.BoundBox.YMax, 0))
    tongue_overlap = clip.common(tongue).Volume
    if tongue_overlap <= 0.1:
        raise ValueError("PETG ligature does not preload the assembled tongue")
    for fraction in (0.1, 0.5, 0.9):
        z = z0 + fraction * p.clip_height.Value
        thickness = (p.leaf_end_thickness.Value +
                     (p.leaf_start_thickness.Value - p.leaf_end_thickness.Value)
                     * z / p.leaf_len.Value)
        surface = -0.6 * p.d_outer.Value - thickness + p.clip_preload.Value
        if (not clip.isInside(App.Vector(0, surface - 0.01, z), 1e-7, True) or
                clip.isInside(App.Vector(0, surface + 0.01, z), 1e-7, True)):
            raise ValueError(f"PETG ligature pad is incorrect at z={z}")
    if check_stl:
        path = os.path.join(HERE, LIGATURE_STL)
        with open(path, "rb") as stream:
            stream.seek(80)
            facets = struct.unpack("<I", stream.read(4))[0]
        mesh = Mesh.Mesh(path)
        if (os.path.getsize(path) != 84 + 50 * facets or
                mesh.CountFacets != facets or not mesh.isSolid() or
                abs(mesh.BoundBox.ZMin) > 1e-5 or
                abs(mesh.Volume - clip.Volume) / clip.Volume > 0.001):
            raise ValueError("PETG ligature STL is invalid, stale or not on the bed")
    print(f"PETG ligature: z={z0:.2f}..{p.leaf_len.Value:.2f} mm, "
          f"opening {p.clip_opening.Value:.2f} mm, "
          f"body interference {overlap:.8f} mm3, "
          f"nominal tongue overlap {tongue_overlap:.4f} mm3")
    print("RESULT: all PETG ligature geometry checks passed")


def refresh_ligature():
    doc = App.openDocument(PROJECT)
    try:
        update_ligature(doc)
        doc.recompute()
        check_ligature(doc, check_stl=False)
        ligature_mesh(doc.PETGLigature.Shape).write(os.path.join(HERE, LIGATURE_STL), "STL")
        check_ligature(doc)
        with open(__file__, encoding="utf-8") as stream:
            doc.Generator.Text = stream.read()
        doc.recompute()
        doc.save()
        print("Saved", PROJECT)
    finally:
        App.closeDocument(doc.Name)


def check_saved_ligature():
    doc = App.openDocument(PROJECT)
    try:
        check_ligature(doc)
        with open(__file__, encoding="utf-8") as stream:
            if doc.Generator.Text != stream.read():
                raise ValueError("Embedded generator is stale")
    finally:
        App.closeDocument(doc.Name)


def build():
    if source_hash() != SOURCE_SHA256:
        raise ValueError("Original reed source differs from the tested baseline; refusing to build")
    if os.path.exists(PROJECT) and os.environ.get("SMALL_REED_FORCE") != "1":
        raise FileExistsError(f"{PROJECT} exists; use build --force")
    doc = App.openDocument(SOURCE)
    try:
        params = doc.VarSet
        params.Label = "Small reed parameters"
        params.d_outer = 3.6
        params.d_inner = 3.0
        params.leaf_len = 21.0
        params.leaf_gap = 0.6
        params.leaf_start_thickness = 0.72
        params.air_window_half_width = 2.1414908329554025 * 0.75
        variant = doc.VarSet001
        variant.Label = "Reduced-airflow parameters"
        for name in ("d_outer", "d_inner", "d_outer_plug", "leaf_end_thickness",
                     "leaf_gap", "leaf_len", "leaf_start_thickness",
                     "plug_inner_start", "plug_len", "plug_outer_start"):
            variant.setExpression(name, f"VarSet.{name}")
        variant.setExpression("air_window_half_width", "VarSet.air_window_half_width * 0.7")
        for sketch, var in ((doc.Sketch006, "VarSet"), (doc.Sketch022, "VarSet001")):
            sketch.setExpression("Constraints[2]", f"{var}.plug_inner_start * 2")
        remove_body(doc, "Body005")
        doc.Body003.setExpression("Placement.Base.z", "VarSet.leaf_len - Pad005.Length")
        doc.Body.Label = "Tongue profile support (not for printing)"
        doc.Body002.Label = "Small reed tongue"
        doc.Body003.Label = "TPU ligature (Ring)"
        doc.Body004.Label = "Original socket"
        doc.Body007.Label = "Small reduced-airflow reed body"
        doc.Label = "small-chanter-reed"
        doc.recompute()
        for name in ("Body", "Body002", "Body003", "Body004", "Body007"):
            valid_solid(doc.getObject(name))
        for obj in doc.Objects:
            if obj.TypeId == "PartDesign::Body":
                obj.Visibility = obj.Name in ("Body002", "Body007")
        update_ligature(doc)
        generator = doc.addObject("App::TextDocument", "Generator")
        generator.Label = "generator (small_reed.py)"
        with open(__file__, encoding="utf-8") as stream:
            generator.Text = stream.read()
        doc.recompute()
        check_ligature(doc, check_stl=False)
        doc.saveAs(PROJECT)
        print("Saved", PROJECT)
    finally:
        App.closeDocument(doc.Name)


def check():
    if source_hash() != SOURCE_SHA256:
        raise ValueError("Original reed source no longer matches the reference")
    old = App.openDocument(SOURCE)
    doc = App.openDocument(PROJECT)
    try:
        for name in ("Body", "Body002", "Body003", "Body004", "Body007"):
            valid_solid(doc.getObject(name))
        check_ligature(doc, check_stl=False)
        p, q = doc.VarSet, old.VarSet001
        for label, actual, expected in (
            ("barrel diameter ratio", p.d_outer.Value / q.d_outer.Value, 0.75),
            ("channel diameter ratio", p.d_inner.Value / q.d_inner.Value, 0.75),
            ("tongue length ratio", p.leaf_len.Value / q.leaf_len.Value, 0.75),
            ("tip thickness", p.leaf_end_thickness.Value, 0.2),
            ("root thickness", p.leaf_start_thickness.Value, 0.72),
            ("window width ratio", doc.VarSet001.air_window_half_width.Value /
             q.air_window_half_width.Value, 0.75),
        ):
            if abs(actual - expected) > 1e-8:
                raise ValueError(f"{label}: got {actual}, expected {expected}")
            print(f"{label}: {actual:.6f}")
        for name in ("d_outer_plug", "plug_inner_start", "plug_outer_start", "plug_len"):
            if abs(getattr(p, name).Value - getattr(q, name).Value) > 1e-8:
                raise ValueError(f"Original plug parameter changed: {name}")
        length_delta = q.leaf_len.Value - p.leaf_len.Value
        new_plug = doc.Body007.Shape.copy()
        new_plug.translate(App.Vector(0, 0, length_delta))
        # At and beyond the full-diameter plug section the complete fitting must match.
        start = q.leaf_len.Value + q.plug_len.Value / 6 + 0.001
        clip = Part.makeBox(30, 30, q.leaf_len.Value + q.plug_len.Value - start + 0.1,
                            App.Vector(-15, -15, start))
        original = old.Body007.Shape.common(clip)
        candidate = new_plug.common(clip)
        plug_difference = original.cut(candidate).Volume + candidate.cut(original).Volume
        if plug_difference > 1e-5:
            raise ValueError(f"Plug fitting changed by {plug_difference:.8f} mm3")
        socket = doc.Body004.Shape.copy()
        socket.translate(App.Vector(0, 0, length_delta))
        socket_difference = (socket.cut(old.Body004.Shape).Volume +
                             old.Body004.Shape.cut(socket).Volume)
        if socket_difference > 1e-5:
            raise ValueError(f"Socket changed by {socket_difference:.8f} mm3")
        print(f"plug symmetric difference: {plug_difference:.8f} mm3; "
              f"socket: {socket_difference:.8f} mm3")
        tongue = doc.Body002.Shape
        old_tongue = old.Body002.Shape
        for fraction in (0.01, 0.25, 0.5, 0.75, 0.99):
            wire = tongue.slice(App.Vector(0, 0, 1), p.leaf_len.Value * fraction)
            original_wire = old_tongue.slice(App.Vector(0, 0, 1), q.leaf_len.Value * fraction)
            if len(wire) != 1 or len(original_wire) != 1:
                raise ValueError(f"Unexpected tongue section at {fraction}")
            box, old_box = wire[0].BoundBox, original_wire[0].BoundBox
            expected_thickness = 0.2 + 0.52 * fraction
            if abs(box.YLength - expected_thickness) > 1e-6:
                raise ValueError(f"Incorrect tongue thickness at {fraction}")
            if abs(box.XLength / old_box.XLength - 0.75) > 1e-6:
                raise ValueError(f"Incorrect tongue width at {fraction}")
        print("Tongue width and tapered thickness verified at five sections.")
        assembled_tongue = tongue.copy()
        assembled_tongue.translate(App.Vector(
            0, -0.6 * p.d_outer.Value - tongue.BoundBox.YMax, 0))
        overlap = assembled_tongue.common(doc.Body007.Shape).Volume
        if overlap > 1e-6:
            raise ValueError(f"Tongue interferes with reed body by {overlap:.8f} mm3")
        print(f"tongue-to-body interference: {overlap:.8f} mm3")
        ring = doc.Body003.Shape
        ring_box = ring.BoundBox
        ring_length = doc.Pad005.Length.Value
        if abs(ring_length - old.Pad005.Length.Value) > 1e-8:
            raise ValueError("Ligature width differs from the original ring")
        if (abs(ring_box.ZMin - (p.leaf_len.Value - ring_length)) > 1e-7 or
                abs(ring_box.ZMax - p.leaf_len.Value) > 1e-7):
            raise ValueError("Ligature is not positioned at the tongue root")
        if doc.Sketch025.Shape.BoundBox.ZMax >= ring_box.ZMin:
            raise ValueError("Ligature covers the reduced-airflow window")
        for i in (10, 11, 12):
            if abs(doc.Sketch017.Constraints[i].Value -
                   old.Sketch017.Constraints[i].Value) > 1e-8:
                raise ValueError("Original ligature profile offsets changed")
        if abs(ring_box.XLength - 2 * (p.d_outer.Value + 0.8)) > 1e-6:
            raise ValueError("Ligature does not follow the reduced barrel diameter")
        ring_body_overlap = ring.common(doc.Body007.Shape).Volume
        ring_tongue_overlap = ring.common(assembled_tongue).Volume
        if ring_body_overlap <= 0 or ring_tongue_overlap <= 0:
            raise ValueError("Ligature does not grip the barrel and tongue")
        print(f"TPU ligature z {ring_box.ZMin:.2f}..{ring_box.ZMax:.2f} mm; "
              f"nominal overlaps: body {ring_body_overlap:.3f}, "
              f"tongue {ring_tongue_overlap:.3f} mm3")
        for z in (0.3 * p.leaf_len.Value, 0.5 * p.leaf_len.Value):
            for y in (-3, -2.5, -2, -1.5, -1, 0, 1, 2):
                if doc.Body007.Shape.isInside(App.Vector(0, y, z), 1e-7, True):
                    raise ValueError(f"Air window or channel is blocked at y={y}, z={z}")
        for i in range(1, 180):
            z = (p.leaf_len.Value + p.plug_len.Value) * i / 180
            if doc.Body007.Shape.isInside(App.Vector(0, 0, z), 1e-7, True):
                raise ValueError(f"Reed channel is blocked at z={z}")
        if not doc.Body007.Shape.isInside(App.Vector(0, 0, -5.5), 1e-7, True):
            raise ValueError("Reed tip cap is not closed")
        print("Air window, outlet and closed tip verified.")
        if not doc.Generator.Text:
            raise ValueError("Embedded generator missing")
        print("RESULT: all small reed geometry checks passed")
    finally:
        App.closeDocument(doc.Name)
        App.closeDocument(old.Name)


def estimate():
    """Compare unloaded bending modes, assuming identical material and root clamps."""
    import numpy as np

    def mode(doc, length, tip, root):
        elements = 24
        step = length / elements
        size = 2 * (elements + 1)
        stiffness = np.zeros((size, size))
        mass = np.zeros((size, size))
        for i in range(elements):
            fraction = (i + 0.5) / elements
            wires = doc.Body002.Shape.slice(App.Vector(0, 0, 1), length * fraction)
            if len(wires) != 1:
                raise ValueError(f"Unexpected tongue section at {fraction}")
            width = wires[0].BoundBox.XLength
            h = tip + (root - tip) * fraction
            l = step
            k = width * h**3 / (12 * l**3) * np.array([
                [12, 6*l, -12, 6*l], [6*l, 4*l*l, -6*l, 2*l*l],
                [-12, -6*l, 12, -6*l], [6*l, 2*l*l, -6*l, 4*l*l]])
            m = width * h * l / 420 * np.array([
                [156, 22*l, 54, -13*l], [22*l, 4*l*l, 13*l, -3*l*l],
                [54, 13*l, 156, -22*l], [-13*l, -3*l*l, -22*l, 4*l*l]])
            indices = np.array([2*i, 2*i+1, 2*i+2, 2*i+3])
            stiffness[np.ix_(indices, indices)] += k
            mass[np.ix_(indices, indices)] += m
        eigenvalues = np.linalg.eigvals(np.linalg.solve(mass[:-2, :-2], stiffness[:-2, :-2]))
        if np.max(np.abs(eigenvalues.imag)) > 1e-5:
            raise ValueError("Beam model produced complex eigenvalues")
        positive = eigenvalues.real[eigenvalues.real > 0]
        if not len(positive):
            raise ValueError("Beam model has no positive bending mode")
        return float(np.sqrt(np.min(positive)))

    old = App.openDocument(SOURCE)
    doc = App.openDocument(PROJECT)
    try:
        p, q = doc.VarSet, old.VarSet
        ratio = mode(doc, p.leaf_len.Value, p.leaf_end_thickness.Value,
                     p.leaf_start_thickness.Value) / mode(
            old, q.leaf_len.Value, q.leaf_end_thickness.Value, q.leaf_start_thickness.Value)
        print(f"Unloaded first bending frequency ratio, small/original: {ratio:.5f}")
        print("Equal material and ideal root clamps assumed; not a sounding-pitch prediction.")
    finally:
        App.closeDocument(doc.Name)
        App.closeDocument(old.Name)


def export():
    doc = App.openDocument(PROJECT)
    try:
        check_ligature(doc, check_stl=False)
        for name, filename, rotation in (
            ("Body007", "reed-body (Meshed).stl", None),
            ("Body002", "reed-tongue (Meshed).stl", App.Rotation(App.Vector(1, 0, 0), -90)),
            ("Body003", "reed-ligature-TPU (Meshed).stl", None),
            ("PETGLigature", LIGATURE_STL, None),
            ("Body004", "reed-socket (Meshed).stl", None),
        ):
            shape = valid_solid(doc.getObject(name)).copy()
            if rotation:
                shape.Placement = App.Placement(App.Vector(), rotation).multiply(shape.Placement)
            shape.translate(App.Vector(0, 0, -shape.BoundBox.ZMin))
            mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.025,
                                          AngularDeflection=2 * 3.141592653589793 / 180,
                                          Relative=False)
            if not mesh.isSolid():
                raise ValueError(f"{filename}: mesh is not solid")
            mesh.write(os.path.join(HERE, filename), "STL")
            print(filename, mesh.CountFacets, "facets", "bounds", mesh.BoundBox)
    finally:
        App.closeDocument(doc.Name)


if __name__ == "__main__":
    try:
        action = os.environ.get("SMALL_REED_ACTION")
        {"build": build, "check": check, "estimate": estimate, "export": export,
         "ligature": refresh_ligature, "check-ligature": check_saved_ligature}[action]()
    except Exception:
        traceback.print_exc()
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(1)
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(0)
