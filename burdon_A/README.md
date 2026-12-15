# Compact round A drone

This is the canonical A drone paired with the **compact 0.4 mm A reed** in
[`burdon_reed_A/`](../burdon_reed_A/README.md). It is tuned a fifth
above the fixed **876.09593 mm** D drone in
[`burdon_D_876mm/`](../burdon_D_876mm/README.md). The saved physical D reed
assembly is the acoustic and fit reference. The previous **657.892373 mm**
constant-bore version played G-sharp with the 0.4 mm reed. This design retains
its bore and reed and targets a modeled pitch **100 cents higher**; hardware
testing is needed to establish whether it plays A.

## Current design

| Feature | Value |
|---|---:|
| Reed-seat face to outlet centreline | **616.576089 mm** |
| Main bore, constant diameter | **8.278993 mm** |
| Spiral layout | Two folded turns |
| Disc diameter | **74.802 mm** |
| Total print height | **70.158 mm** |
| Minimum validated inter-channel wall | **1.200 mm** |
| Reed seat | **10 mm diameter x 15 mm deep** |
| Standard bag-socket spigot | **20.1 mm diameter x 50 mm insertion** |

The seat, constant-bore channel and outlet are designed together. The constant
bore retains the profile of the tested G-sharp prototype. The compact A reed's
8 mm tail bore leads into the standard 10 mm seat; the external socket/spigot
interface is unchanged. The body is a single valid solid with open inlet and
outlet. Its underside is engraved **0.4 mm deep** with **24 pt** text:

```
L: 617mm
d: 8.28 mm
```

The current label clears the airway by **0.800 mm**. The body is generated from
the embedded folded-geometry snapshot and checked for channel dimensions,
wall separation, labels, open ports and socket fit.
The upper disc face is also engraved **`A`**, upright, in 24 pt text
0.4 mm deep, with at least 0.8 mm of backing.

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

The A reed scales the tongue-related dimensions and their supporting window
geometry by **2/3**: tongue **5.333 x 25.333 x 0.400 mm**, free span
**16.000 mm**; window **2.667 x 12 mm**. The lay keeps D's quadratic profile
but opens to an actual tip gap of **0.800 mm**, a gap that plays reliably on
the hardware drones.
The compact, 62 mm reed body contains an 8.6 mm chamber. Its matching
ligature places the contact edge 9.333 mm from the tongue root, and the
M12×1.25 plug face sits 5.475 mm beyond the table end at the nominal setting.
The standard bag socket and 10 × 15 mm reed seat fit both parts of the pairing.

## Acoustic and resistance model

The design uses separate models for the saved D reed and the compact A reed.
The A model uses its own plug position, effective thread minor bore and chamber
transitions; the D model uses the saved D setting. The A channel length is
solved at the tested bore diameter for a modeled **100-cent increase** over
the G-sharp prototype, giving a modeled ratio of **3:2 x 2^(-1/12)** to D.
The steady laminar resistance proxy (`integral(ds / diameter^4)`, including
the reed seat and conical transition) is reported rather than matched:

- D modeled fundamental: **89.170975 Hz**; A: **126.249289 Hz**; ratio
  **1.4158114690** (frequency-ratio error below **0.000001 cent**).
- Reed resonances: D **205.821524 Hz**; A **308.732286 Hz**.
- Resistance proxy: D **0.140450786 mm^-3**; A **0.131656283 mm^-3**; ratio
  **0.937384**. This dimensional proxy is comparative, not a measured flow
  resistance.
- Cantilever static closing-pressure proxy: D **19.273791 cmH2O**; A
  **20.181883 cmH2O** (ratio **1.047115**, from the 0.8 mm tip gap).
- Fundamental / reed-resonance ratio: D **0.4332**; A **0.4089**. This is
  **not** a measured stability margin or an onset/choking prediction.
- Refining the acoustic bore discretization from 1,024 to 4,096 segments
  changes the A/D ratio by about **0.0001 cent**.

The model is linear and lossless acoustically and uses a steady laminar
resistance approximation. It does **not** predict measured airflow, operating
pressure, reed onset, self-oscillation, choking, turbulence, bend losses or
pressure-dependent pitch stability. Modeled closing pressure and resistance
are design proxies, not measurements of airflow or playing pressure. Compare
both drones under the same conditions
at low, normal and high bag pressure.

## Files and regeneration

- [`Burdon.FCStd`](Burdon.FCStd): body, derived parameters, hidden centreline,
  embedded current sources/reference snapshots and print mesh.
- [`burdon_gen.py`](burdon_gen.py): design solve, geometry validation and STL
  export.
- [`acoustics.py`](acoustics.py): fixed-bore pitch solver and checks.
- [`test_acoustics.py`](test_acoustics.py): acoustic regression tests.
- [`pitch_labels.py`](../burdon_D/pitch_labels.py): shared, embedded pitch engraving.
- `burdon (Meshed).stl`: binary print-ready STL, mesh tolerance
  **0.025 mm / 2 degrees**, `Relative=False`.

The alternate **0.6 mm-tongue pairing** is in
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
reference. Keep supports out of the airway. After building the drone, rebuild
the [matched reed](../burdon_reed_A/README.md) to synchronize the pair. Reload the local STL into any
slicer project after regeneration; existing 3MF projects do not update
automatically.
