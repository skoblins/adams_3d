# Round musette D - fixed 876.096 mm

This folded-only D drone has a **876.09593 mm centreline channel**
(876.096 mm rounded), measured from the reed-seat face to the open outlet.
It is the preferred hardware-tested length with the current
[D drone reed](../burdon_reed_D/README.md). Playing pitch still depends on the
reed setting, pressure and airtightness.

The separate [1017.763 mm experimental drone](../burdon_D/README.md) remains
available independently. This project's generator holds its length fixed and
does not run acoustic compensation or hardware-offset recalibration.

## Geometry and identification

The [compact A drone and scaled 0.4 mm reed](../burdon_A/README.md) use this
drone and its saved reed assembly as the reference for a 3:2 modeled
fundamental ratio, equal steady channel-resistance proxy and equal static
closing-pressure proxy. These are comparative models, not measured airflow or
operating-pressure guarantees; see the A project notes for limitations and
hardware checks. The D geometry and reed remain independent.

- Main bore: linear diameter taper from **8 mm after the reed-seat transition
  to 10 mm at the outlet**, following centreline distance through both spiral
  levels and the bends.
- Reed seat: **10 mm diameter x 15 mm deep**, followed by a 1 mm-long
  45-degree transition.
- Bag-socket spigot: **20.1 mm diameter x 50 mm insertion**, for the standard
  [bag socket](../bagpipe_socket/README.md).
- Round disc: **101.2 mm diameter x 23.6 mm thick**; total print height
  **73.6 mm**. Minimum validated inter-channel wall: **1.504 mm**.
- Bed-face engraving: **`length: 876mm`** and **`d profile: 8 -> 10 mm`**,
  generated from the geometry on every build, readable from below.
  Font: **24 pt DejaVu Sans Condensed Bold** (about 6.2 mm capital height);
  engraving depth: **0.4 mm**.
- Label placement clears the outlet and preserves at least **0.8 mm** to
  the airway. The floor is not thickened for engraving.
- Upper disc face: **`D`**, upright, 24 pt and 0.4 mm deep, with at least
  0.8 mm of backing.

## Files and regeneration

- [Burdon.FCStd](Burdon.FCStd): folded body, parameters, hidden channel spine,
  mesh and embedded generator sources; no straight-drone parts.
- [burdon_gen.py](burdon_gen.py): fixed-length sibling generator.
- `burdon (Meshed).stl`: binary, print-ready STL (git-ignored).

The document's `VarSet` contains the geometry parameters. `channel_len` is
read-only at 876.09593 mm; the generator rejects a different value rather
than silently changing the length.

`Generator` embeds this sibling script. `GeometryGenerator` embeds a snapshot
of the shared [folded geometry and label helpers](../burdon_D/burdon_gen.py).
The [pitch-label generator](../burdon_D/pitch_labels.py) is embedded separately.
Builds of an existing sibling document use that embedded snapshot, not the
experimental drone's current script or the reed's acoustic model. The
experimental project is read only when creating a document from scratch.

Save and close the sibling document in the GUI before a headless build, then
reopen it afterwards. From this directory:

```bash
# Build, validate, export and save this sibling only
flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/burdon_gen.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"

# Rebuild in memory, check the saved document and reload the STL; do not save
flatpak run --env=FOLDED_ACTION=check --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/burdon_gen.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"

# Validate geometry, export the STL and update the saved document mesh
flatpak run --env=FOLDED_ACTION=export --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/burdon_gen.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
```

Checks cover actual centreline length, round monotonic bore sections, open
ports, wall clearance, engraving depth and floor, saved geometry and embedded
generator consistency, and closed binary STL reload.

## Printing

Print **disc-down, spigot-up** in airtight PETG. The STL is already oriented
with its disc bed face at Z=0 and uses **0.025 mm linear / 2-degree angular
mesh deflection**, `Relative=False`. Keep supports out of the airway and
preview the internal crowns and outlet bend for bridging.

Use the same airtight print profile as the tested hardware. Import this
folder's STL into the slicer; the experimental drone's slicer projects contain
their own geometry and do not represent this sibling.
