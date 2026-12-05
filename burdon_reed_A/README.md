# Scaled A drone reed — 0.4 mm tongue

This is the canonical reed paired with the compact round A drone in
[`burdon_A/`](../burdon_A/README.md). Its tongue and the dimensions directly
supporting its lay/window are scaled by **2/3** from the actual saved D reed
assembly. The body, plug thread, 10 mm drone-seat interface and standard bag
socket interface remain compatible with the existing hardware.

## Geometry and saved assembly

- PETG tongue: **5.333 mm wide x 25.333 mm long x 0.400 mm thick**.
- Actual free vibrating span: **16.000 mm**.
- Actual opening at the tongue tip: **0.764004 mm**.
- Stadium window: **2.667 mm wide x 12.000 mm long**, positioned at
  **z=17.500..29.500 mm**; the tongue covers it fully.
- The curved lay starts at **z=16.500 mm** and follows the scaled quadratic
  profile. The generated body has a **0.9333 mm** minimum table wall.
- Ligature body is not scaled. It is regenerated for the 0.4 mm tongue and
  placed with its far contact edge **9.333 mm** from the tongue root. Its
  C-clip opening gap is **11.8 mm**.
- Plug remains at **12.500 mm beyond the table end** (z=60.5 mm vs table end
  z=48 mm), the saved D position.
- Reed tail: **8 mm bore, 9.7 mm outside diameter, 15 mm long**; it fits the
  drone's **10 mm x 15 mm** seat. The largest reed/ligature diameter remains
  **19.2 mm**, below the standard socket's **20.4 mm** bore.

The actual saved D arrangement was measured from geometry: tongue root
z=4.5 mm, tongue tip z=42.5 mm, and the ligature's far contact edge z=18.5 mm.
That is a **24 mm** D free span and **14 mm** root-to-edge distance; it is not
the nominal `26 mm` note. The nonlinear table profile gives a D tip gap of
**1.146006 mm** at that actual tongue tip, not the profile's nominal 1.3 mm
endpoint gap. Scaling those actual dimensions and the supporting window/lay
geometry yields the A values above.

The body, tongue, regenerated ligature and plug are checked as valid connected
solids. Geometry checks verify the real free span and tip gap, window coverage,
wall thickness, seat fit and socket clearance. A hidden `ReferenceLigature`
object retains the D clamp geometry used by this design; the printable A clamp
is generated for the scaled tongue thickness.

## Acoustic and pressure proxies

The matched model gives a D/A fundamental of **89.170975 / 133.756463 Hz**
(ratio **1.5000000000**) and a reed resonance of **308.732286 Hz** for A.
The cantilever static closing-pressure proxy is **19.273791 cmH2O** for both
the saved D reed and scaled A reed. The drone solver also matches its defined
steady laminar `integral(ds / diameter^4)` channel-resistance proxy to the D
reference. Full values and solver checks are embedded in both paired
FreeCAD documents.

These are comparative, uncalibrated model results—not measured pitch,
operating pressure or airflow. The model omits self-oscillating mean flow,
reed onset/choking, turbulence, bend losses and pressure-dependent tuning.
Hardware testing must establish actual pressure/air use and stable operation.
See the A drone README for its model assumptions and comparison procedure.

## Printing

All files ending ` (Meshed).stl` are binary and are oriented for printing:

| Part | Print orientation |
|---|---|
| `reed-body-A` | Plug/thread end down, tail up |
| `tuning-plug-A` | Head down |
| `ligature-A` | Flat |
| `tongue-A-0.4` | Flat, **0.4 mm** print height |

Use PETG. Print the tongue with a 0.4 mm nozzle and 0.1 mm layers; align
rectilinear top/bottom lines along its length. Mesh export uses **0.025 mm
linear / 2-degree angular deflection**, `Relative=False`; each STL is checked
as a closed mesh after reload.

## Files and regeneration

- [`burdon_reed_A.FCStd`](burdon_reed_A.FCStd): assembled reed, separated print
  meshes, parameter snapshots, reference ligature and embedded generator.
- [`reed_gen.py`](reed_gen.py): generates the reed and four print STLs.
- The earlier **0.6 mm-tongue draft** is preserved in
  [`burdon_reed_A_0.6mm/`](../burdon_reed_A_0.6mm/README.md).

Close the GUI document before headless FreeCAD 1.1 Flatpak regeneration:

```bash
flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/reed_gen.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
flatpak run --env=REED_ACTION=check --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/reed_gen.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
```

`REED_ACTION=export` validates the saved assembly and refreshes the meshes/STLs.
