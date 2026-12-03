"""Export the print-ready STL files of chanter-D-conical-bore.FCStd for every preset in design.json.

For each preset the values are applied to the VarSet of the loaded document in memory (never saved), the model is
recomputed and checked (chanter_conical_check.check_preset), and the one-piece chanter is written as
"chanter-whole-<preset> (Meshed).stl". The horn does not depend on the preset: after verifying equal volumes it is
written once as "horn (Meshed).stl" (a difference is an error). The collar filler is written once as
"chanter-collar-filler (Meshed).stl" when its volume is equal for all presets, otherwise per preset as
"chanter-collar-filler-<preset> (Meshed).stl" (its lower end follows the outer taper, which depends on pipe_len).
All files are binary STL in print orientation, next to this script.
"""
import os
import sys

import FreeCAD as App

try:
    _SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:
    _SCRIPT_DIR = os.getcwd()
sys.dont_write_bytecode = True
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)
import chanter_conical_build as B  # noqa: E402
import chanter_conical_check as C  # noqa: E402  (mesh settings: 0.025 mm linear, 2 deg angular, Relative=False)

SAME_VOLUME = 1e-6                     # relative


def write(mesh, filename):
    path = os.path.join(_SCRIPT_DIR, filename)
    mesh.write(path, "STL")            # binary STL
    bb = mesh.BoundBox
    print(f"{filename}: {mesh.CountFacets} facets, solid={mesh.isSolid()}, "
          f"{bb.XLength:.1f} x {bb.YLength:.1f} x {bb.ZLength:.1f} mm, z from {bb.ZMin:.2f}, {os.path.getsize(path)} bytes")


def main():
    design = B.load_design()
    doc, opened = C.open_doc()
    try:
        volumes, meshes = {}, {}
        for name in design["presets"]:
            failures, info = C.check_preset(doc, name, design)
            if failures:
                raise RuntimeError(f"preset {name} failed its checks: {failures}")
            volumes[name] = info["volumes"]
            m = info["meshes"]            # validated by check_preset: closed, manifold (chanter and horn: no self-intersections)
            write(m["chanter-whole"], f"chanter-whole-{name} (Meshed).stl")
            meshes[name] = {"CollarFiller": m["chanter-collar-filler"], "Horn": m["horn"]}
        print()
        for part, label in (("CollarFiller", "chanter-collar-filler"), ("Horn", "horn")):
            vals = [v[part] for v in volumes.values()]
            spread = (max(vals) - min(vals)) / max(vals)
            same = spread <= SAME_VOLUME
            print(f"{part}: volumes {', '.join(f'{n} {v[part]:.4f}' for n, v in volumes.items())} mm3, "
                  f"relative spread {spread:.2e}: {'identical' if same else 'DIFFERENT'}")
            if same:
                write(next(iter(meshes.values()))[part], f"{label} (Meshed).stl")
            elif part == "Horn":
                raise RuntimeError("the horn differs between presets")
            else:                    # the collar kink follows the outer taper, whose slope depends on pipe_len
                for name in design["presets"]:
                    write(meshes[name][part], f"{label}-{name} (Meshed).stl")
    finally:
        if opened:
            App.closeDocument(doc.Name)      # never saved: the presets were applied in memory only


try:
    main()
    code = 0
except Exception as e:                     # freecadcmd -c would exit 0 after an uncaught exception
    print(f"EXPORT FAILED: {type(e).__name__}: {e}")
    code = 1
sys.stdout.flush()
os._exit(code)
