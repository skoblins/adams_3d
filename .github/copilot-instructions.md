# adams_3d

3D-printing projects: OpenSCAD sources (`stroik/`, `libraries/`) and FreeCAD projects, one folder per instrument part (e.g. `burdon_reed_D/`, `rackett_drone_DGA/`, `chanter-D-medieval/`).

## FreeCAD projects

- FreeCAD 1.1 runs as a Flatpak: `flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '/abs/script.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"`. Scripts resolve their folder with `try: os.path.dirname(os.path.abspath(__file__)) except NameError:`.
- The running GUI is reachable through the `freecad` MCP server (`.mcp.json`).
- Each project folder holds `<name>.FCStd`, a `README.md` (parts, print orientation, assembly, source), and the print-ready `<part> (Meshed).stl` files (git-ignored).
- Parameters live in an `App::VarSet`. The generator script is embedded in the document as an `App::TextDocument` labelled `generator (<script>.py)`.
- `chanter-D-medieval/` is fully parametric: every Part primitive/boolean is driven by expressions on the VarSet, built by `chanter_build.py` and exported by `chanter_export.py` (wrapper `chanter.sh`).
- `chanter-D-medieval-round-back/` is the horizontal-print sibling: exact circular front, flat back at `back_plane` joined by constrained B-spline rear blends (≤45°), plus a separately printed glue-on collar filler. `chanter-round-back.sh check` must end with "RESULT: all acoustic and round-back geometry checks passed".
- STL export: `MeshPart.meshFromShape(LinearDeflection=0.025, AngularDeflection=2°, Relative=False)`, binary STL.
- OCC lofts through analytic `Part::Ellipse` sections fail at large twists; use circles stretched by a non-uniform `Part::Scale` (B-spline sections) instead.

## Bag socket insertion envelope

- BagPipeSocket sleeves and all flanges/parts that pass through the bag's front opening must target an outside diameter of at most 58 mm; 60 mm is the absolute maximum. Check the largest actual insertion diameter, not only the sleeve barrel. Preserve this limit when resizing bores or creating variants.
