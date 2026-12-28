# Decorated F archaic round-back chanter

**Experimental preview: not verified for printing.** FreeCAD reports possible
mesh self-intersections, and its volume calculations for the full loft are
unreliable. The STL files are for inspecting the decoration; do not use them
as print-ready files.

The [model](chanter-F-archaic-round-back-decorated.FCStd) has seven tactile
grooves across the front finger-hole edges and seven rounded bands between the
holes. Each groove is centered on its hole and spans 1.5 times that hole's
diameter. The surface is raised around the grooves to retain each front hole's
average chimney length. The bands are 2.1 mm high. The grooves and bands
continue down both sides, across
the rounded grips, to the build plate. The back thumb-hole treatment is retained.
The label reads `F decor, v0.35.0`.

## Inspection meshes

- [Chanter preview](<chanter-whole PREVIEW (Meshed).stl>)
- [Collar filler preview](<chanter-collar-filler PREVIEW (Meshed).stl>)
- [Horn preview](<horn PREVIEW (Meshed).stl>)

The meshes are binary STL, oriented as in the document's `Print` group, with
0.025 mm linear deflection and 2-degree angular deflection. They are **not
validated for printing**. Keep the matching filler with this model.

## Model and commands

The generator is embedded in the document and available as
[chanter_f_decorated.py](chanter_f_decorated.py). It uses the preserved
[v0.32.0 reference](reference-v0.32.0.FCStd), the shared `libraries/` modules,
and the station-building helper in the
[undecorated sibling](../chanter-F-archaic-round-back/). The original
[v0.29.0 project](../chanter-F-archaic-round-back/) has its own STL files.

From the repository root:

```bash
flatpak run --env=F_DECOR_ACTION=check --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/chanter-F-archaic-round-back-decorated/chanter_f_decorated.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
flatpak run --env=F_DECOR_ACTION=preview --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/chanter-F-archaic-round-back-decorated/chanter_f_decorated.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
```

`build` constructs the experimental model from its reference and refuses to
overwrite it unless `CHANTER_OVERWRITE=1` is also set. Rebuilding replaces
edits made directly to the experimental document. The grip section locations
are sampled during construction; the check rejects changes to their source
grip bounds until the sampling is rebuilt.
The collar filler is retained from the reference as a fixed shape; the check
verifies its fit and bore clearance against the decorated body.
