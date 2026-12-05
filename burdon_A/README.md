# Compact round A drone

This is the canonical A drone paired with the **scaled 0.4 mm A reed** in
[`burdon_reed_A/`](../burdon_reed_A/README.md). It targets a **3:2
fundamental-frequency ratio** above the fixed **876.09593 mm** D drone in
[`burdon_D_876mm/`](../burdon_D_876mm/README.md). The saved physical D reed
assembly is the acoustic and fit reference; absolute playing pitch is not
claimed because the model is uncalibrated for this A build.

## Current design

| Feature | Value |
|---|---:|
| Reed-seat face to outlet centreline | **536.358741 mm** |
| Main bore, linear diameter taper | **7.055842 -> 8.819803 mm** |
| Spiral layout | Two folded turns |
| Disc diameter | **71.7188 mm** |
| Total print height | **71.2396 mm** |
| Minimum validated inter-channel wall | **1.4651 mm** |
| Reed seat | **10 mm diameter x 15 mm deep** |
| Standard bag-socket spigot | **20.1 mm diameter x 50 mm insertion** |

The seat, tapered channel and outlet are designed together. The saved D reed's
8 mm tail still fits the standard 10 mm seat; the external socket/spigot
interface is unchanged. The body is a single valid solid with open inlet and
outlet. Its underside is engraved **0.4 mm deep** with **24 pt** text:

```
L: 536mm
d: 7.06 ->
8.82 mm
```

The current label clears the airway by **0.841 mm**. The body is generated from
the embedded folded-geometry snapshot and checked for channel dimensions,
wall separation, labels, open ports and socket fit.

## Paired reed and measured reference arrangement

The saved D document, not the nominal `26 mm` label, supplies the reference
positions:

- D tongue root: **z=4.5 mm**; tip: **z=42.5 mm**.
- Ligature's far contact edge: **z=18.5 mm**, giving an actual free span of
  **24 mm**. Its root-to-edge distance is **14 mm**.
- Plug face is **12.5 mm beyond the table end** (saved plug at z=60.5 mm,
  table end z=48 mm).
- The quadratic table profile gives **1.146006 mm** opening at the actual D
  tongue tip; `1.3 mm` is only the profile's farther endpoint value.

The A reed scales the tongue-related dimensions and their supporting lay/window
geometry by **2/3**: tongue **5.333 x 25.333 x 0.400 mm**, free span
**16.000 mm**, actual tip gap **0.764004 mm**; window **2.667 x 12 mm**.
The ligature itself is not scaled; it is repositioned so its far contact edge
is 9.333 mm from the tongue root. The plug position and standard bag socket
remain unchanged. The reed generator checks window coverage, tip opening,
free span, wall thickness and fit rather than only changing the written
dimensions.

## Acoustic and resistance model

The design is re-solved using separate models for the actual saved D reed and
the scaled A reed. Both use the saved plug position. The A channel solves for
the 3:2 fundamental ratio while matching the D channel's steady, laminar
resistance proxy (`integral(ds / diameter^4)`, including the reed seat and
conical transition):

- D modeled fundamental: **89.170975 Hz**; A: **133.756463 Hz**; ratio
  **1.5000000000** (frequency-ratio error below **0.000001 cent**).
- Reed resonances: D **205.821524 Hz**; A **308.732286 Hz**.
- Resistance proxy: D and A each **0.140450786 mm^-3**; their computed ratio
  is **1.0000000000**. This dimensional proxy is comparative, not a measured
  flow resistance.
- Cantilever static closing-pressure proxy: D **19.273791 cmH2O**; A
  **19.273791 cmH2O** (ratio **1.0000000000**).
- Fundamental / reed-resonance ratio: **0.4333** for both modeled reeds. This
  equality is a consequence of the proportional linear model; it is **not** a
  measured stability margin or an onset/choking prediction.
- Refining the acoustic bore discretization from 1,024 to 4,096 segments
  changes the A/D ratio by **-0.000025 cent**.

The model is linear and lossless acoustically and uses a steady laminar
resistance approximation. It does **not** predict measured airflow, operating
pressure, reed onset, self-oscillation, choking, turbulence, bend losses or
pressure-dependent pitch stability. Equal modeled closing pressure and
resistance are design proxies, not evidence that the hardware will consume
the same air or play identically. Compare both drones under the same conditions
at low, normal and high bag pressure.

## Files and regeneration

- [`Burdon.FCStd`](Burdon.FCStd): body, derived parameters, hidden centreline,
  embedded current sources/reference snapshots and print mesh.
- [`burdon_gen.py`](burdon_gen.py): design solve, geometry validation and STL
  export.
- [`acoustics.py`](acoustics.py): coupled pitch/resistance solver and checks.
- [`test_acoustics.py`](test_acoustics.py): acoustic regression tests.
- `burdon (Meshed).stl`: binary print-ready STL, mesh tolerance
  **0.025 mm / 2 degrees**, `Relative=False`.

The previous **0.6 mm-tongue draft** is preserved separately in
[`burdon_A_0.6mm/`](../burdon_A_0.6mm/README.md) and
[`burdon_reed_A_0.6mm/`](../burdon_reed_A_0.6mm/README.md); it is not the
current pairing.

Use the headless FreeCAD 1.1 Flatpak after closing any GUI document:

```bash
flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/burdon_gen.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
flatpak run --env=FOLDED_ACTION=check --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/burdon_gen.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/test_acoustics.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
```

Print disc-down, spigot-up in airtight PETG using the same profile as the D
reference. Keep supports out of the airway. Reload the local STL into any
slicer project after regeneration; existing 3MF projects do not update
automatically.
