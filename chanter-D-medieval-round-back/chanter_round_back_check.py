"""Validate the saved proportionally retuned D round-back chanter and its print layout.

The check is self-contained: it uses the intended pre-revision preset dimensions,
not the removed chanter-D-medieval-hex reference document.
"""
import math
import importlib.util
import os
import sys

import FreeCAD as App
import Part

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = os.getcwd()
sys.path.insert(0, os.path.join(HERE, "..", "libraries"))
from chanter_label import check_existing_label

FCSTD = os.path.join(HERE, "chanter-D-medieval-round-back.FCStd")
MEASURED_D_HZ = 151.0
TARGET_D_HZ = 146.8323839587038
FACTOR = 2 ** (80 / 1200) * MEASURED_D_HZ / TARGET_D_HZ
BASE_PIPE_LEN = 200.0
BASE_HOLE_POS = (0.082, 0.273, 0.400, 0.483, 0.540, 0.690, 0.786, 0.878, 0.951)
TOL = 1e-6
failures = []
V = App.Vector


def fail(message):
    failures.append(message)
    print("  FAIL:", message)


def number(value):
    return float(getattr(value, "Value", value))


def check(doc):
    doc.recompute()
    try:
        check_existing_label(doc)
    except (AttributeError, RuntimeError) as exc:
        fail(f"release label: {exc}")

    version = "0.3.0"
    label = getattr(doc.getObject("LabelFaces"), "Text", "")
    if not label.endswith(f", v{version}"):
        fail(f"expected release label v{version}, got {label!r}")

    vs = doc.getObject("VarSet")
    expected_pipe_len = BASE_PIPE_LEN * FACTOR
    extra_scale = MEASURED_D_HZ / TARGET_D_HZ
    print(f"== measured D correction: {MEASURED_D_HZ:.3f} -> {TARGET_D_HZ:.12f} Hz")
    print(f"  additional length factor {extra_scale:.12f}; total factor from original {FACTOR:.12f}")
    print(f"  fingered bore {number(vs.pipe_len):.6f} mm (expected {expected_pipe_len:.6f} mm)")
    if abs(number(vs.pipe_len) - expected_pipe_len) > TOL:
        fail("fingered bore length does not match the measured-pitch proportional scale")

    print("== playing-hole positions (fraction of pipe unchanged; absolute centre scaled)")
    for i, original_fraction in enumerate(BASE_HOLE_POS):
        fraction = number(getattr(vs, f"hole_{i}_pos"))
        actual_z = number(vs.pipe_len) * fraction
        expected_z = BASE_PIPE_LEN * original_fraction * FACTOR
        hole = doc.getObject(f"Hole{i}")
        if abs(fraction - original_fraction) > TOL or abs(actual_z - expected_z) > TOL:
            fail(f"hole {i}: z={actual_z:.6f} mm, expected {expected_z:.6f} mm")
        if abs(hole.Placement.Base.z - expected_z) > TOL:
            fail(f"hole {i}: cutter placement is not at the proportionally scaled centre")
        expected_axis = V(math.sin(math.radians(number(getattr(vs, f"hole_{i}_angle")))),
                          -math.cos(math.radians(number(getattr(vs, f"hole_{i}_angle")))), 0)
        actual_axis = hole.Placement.Rotation.multVec(V(0, 0, 1))
        if (actual_axis - expected_axis).Length > 1e-8:
            fail(f"hole {i}: cutter orientation changed")
        print(f"  hole {i}: z={actual_z:8.3f} mm, fraction={fraction:.3f}, d={number(getattr(vs, f'hole_{i}_d')):.1f} mm")

    if doc.getObject("TuningHole") is not None or {"tuning_hole_pos", "tuning_hole_d"} & set(vs.PropertiesList):
        fail("tuning hole must be absent from the model and parameter set")

    bad = [obj.Name for obj in doc.Objects if {"Invalid", "Error"} & set(obj.State)]
    if bad:
        fail(f"objects failed to recompute: {bad}")
    for name in ("RoundBell", "RoundKink", "RoundStopper"):
        if not doc.getObject(name).FullyConstrained:
            fail(f"{name} profile is not fully constrained")
    for name in ("Bottom", "Top", "Horn", "CollarFiller", "Chanter", "Bores"):
        shape = doc.getObject(name).Shape
        if not shape.isValid():
            fail(f"{name} shape is invalid")
        if name != "Bores" and len(shape.Solids) != 1:
            fail(f"{name} must be one solid; found {len(shape.Solids)}")

    print("== print layout and bed fit")
    for group_name in ("Print", "PrintWhole"):
        for link in doc.getObject(group_name).Group:
            shape = Part.getShape(link)
            box = shape.optimalBoundingBox(False, False)
            if not shape.isValid() or len(shape.Solids) != 1:
                fail(f"{link.Label}: invalid/non-solid print shape")
            if abs(box.ZMin) > 0.01:
                fail(f"{link.Label}: does not sit on the bed (zmin={box.ZMin:.4f})")
            print(f"  {link.Label}: {box.XLength:.1f} x {box.YLength:.1f} x {box.ZLength:.1f} mm")
    whole = Part.getShape(doc.getObject("PrintChanter"))
    box = whole.optimalBoundingBox(False, False)
    if box.XLength > 250 or box.YLength > 210 or box.ZLength > 220:
        fail(f"whole chanter exceeds 250 x 210 x 220 mm bed: {box.XLength:.2f} x {box.YLength:.2f} x {box.ZLength:.2f}")
    print(f"  whole chanter bed footprint: {box.XLength:.1f} x {box.YLength:.1f} x {box.ZLength:.1f} mm")

    source_path = os.path.join(HERE, "chanter_round_back_build.py")
    with open(source_path, encoding="utf-8") as source:
        if source.read() != doc.Generator.Text:
            fail("embedded generator differs from source")


def check_all_presets():
    source_path = os.path.join(HERE, "chanter_round_back_build.py")
    spec = importlib.util.spec_from_file_location("chanter_round_back_generator_check", source_path)
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    print("== in-memory preset builds")
    for preset in builder.PRESETS:
        candidate = None
        try:
            candidate = builder.build(preset)
            builder.check(candidate)
            print(f"  {preset}: scaled geometry passed")
        except Exception as exc:
            fail(f"{preset} preset build/check: {type(exc).__name__}: {exc}")
        finally:
            if candidate is not None:
                App.closeDocument(candidate.Name)


doc = None
try:
    doc = App.openDocument(FCSTD)
    check(doc)
finally:
    if doc is not None:
        App.closeDocument(doc.Name)
check_all_presets()

print("RESULT:", "all acoustic and round-back geometry checks passed"
      if not failures else f"{len(failures)} failure(s)")
sys.stdout.flush()
if failures:
    os._exit(1)
