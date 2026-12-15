# Round musette D - perfect fourth above A

This folded single-voice drone is derived from the current compact A drone and
uses the unchanged compact A reed in [`burdon_reed_A/`](../burdon_reed_A/README.md).
Its modeled fundamental is a perfect fourth above A, and its steady laminar
channel-resistance proxy matches the current A drone. With the saved model
frequencies, this is about 11 semitones above base D rather than an exact
octave above base D. The resistance constraint requires both a shorter
channel and a narrower constant bore; it is not a length-only variant.

| Feature | Value |
|---|---:|
| Reed-seat face to outlet centreline | **423.693823 mm** |
| Main bore, constant diameter | **7.514728 mm** |
| Modeled fundamental | **168.332386 Hz** |
| Base D / A modeled fundamentals | **89.170975 / 126.249289 Hz** |
| Resistance proxy | **0.131656283 mm^-3**; ratio to A **1.000000** |
| Minimum validated inter-channel wall | **1.200 mm** |
| Print bounds | **68.774 x 68.774 x 68.872 mm** |

The acoustic model pairs the A reed model with the saved D reed model for the
base-D pitch reference. The A drone's own saved build parameters are embedded
in this project as the resistance reference. The calculations are comparative
design proxies, not measurements of airflow, playing pressure, pitch stability
or reed onset. Verify pitch and pressure response on the printed hardware.

## Geometry and regeneration

The design retains the A drone's folded layout, seat, bag-socket interface,
reed and print orientation. The channel length and constant bore are solved
for the fourth-above-A pitch and A-resistance targets. The body carries an
engraved length/bore label on its bed face and an upright `D` on its upper face.

- [Burdon.FCStd](Burdon.FCStd): generated body, parameters, embedded source,
  channel spine and print mesh.
- [burdon_gen.py](burdon_gen.py): design solve, geometry validation and STL export.
- [acoustics.py](acoustics.py): relative pitch and equal-resistance solve.
- [test_acoustics.py](test_acoustics.py): focused acoustic regression tests.
- `burdon (Meshed).stl`: binary print-ready mesh using 0.025 mm linear and
  2-degree angular deflection, `Relative=False`.

Run from this directory, with the GUI document closed:

```bash
# Solve, build, validate, export and save Burdon.FCStd
flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/burdon_gen.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"

# Rebuild in memory and validate without saving
flatpak run --env=FOLDED_ACTION=check --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/burdon_gen.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"

# Run focused acoustic regressions
flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/test_acoustics.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
```

Print disc-down, spigot-up in airtight PETG using the same profile as the A
drone. Keep supports out of the airway. Reload this folder's STL into slicer
projects after regeneration; existing 3MF files are snapshots.
