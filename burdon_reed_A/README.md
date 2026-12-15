# Compact A drone reed — 0.4 mm tongue

This is the canonical reed paired with the compact round A drone in
[`burdon_A/`](../burdon_A/README.md). The tongue and window are sized at
**2/3** of the measured D reed arrangement; the lay keeps D's quadratic
profile and opens to **0.8 mm** at the tongue tip. The chamber ends just past the
lay and accepts a short tuning plug. The reed fits the existing drone seat
and standard bag socket; the plug and ligature are specific to this A reed.

## Geometry and saved assembly

- PETG tongue: **5.333 mm wide x 25.333 mm long x 0.400 mm thick**.
- Actual free vibrating span: **16.000 mm**.
- Actual opening at the tongue tip: **0.800 mm**.
- Stadium window: **2.667 mm wide x 12.000 mm long**, positioned at
  **z=16.700..28.700 mm** from the tail shoulder face; the tongue covers it fully.
- Body: **62 mm** long, including the tail. The table section is **13 mm OD**
  around an **8.6 mm chamber**. The shoulder and thread collar are **14.4 mm OD**.
  The table plane is **5.85 mm** from the axis and the lay starts at
  **z=15.700 mm**. The minimum wall outside the window at the lay is
  **0.643 mm**; the full collar wall past the thread root is **1.1 mm**.
- Ligature: **16.2 mm OD**, with a **9.55 mm** snap opening and **0.15 mm**
  nominal pad preload. Its far contact edge is **9.333 mm** from the tongue root.
- Tuning plug: **M12×1.25**, with a **10.5 mm shank** and **3 mm head**.
  The plug face is **5.475 mm** beyond the table end at the nominal setting;
  its checked travel is **3.20–7.75 mm**, retaining at least three full
  turns of engagement.
- Reed tail: **8 mm bore, 9.7 mm outside diameter, 15 mm long**; it fits the
  drone's **10 mm x 15 mm** seat. The largest insertion diameter is
  **16.2 mm**, below the standard socket's **20.4 mm** bore.

The actual saved D arrangement was measured from geometry: tongue root
z=4.5 mm, tongue tip z=42.5 mm, and the ligature's far contact edge z=18.5 mm.
That is a **24 mm** D free span and **14 mm** root-to-edge distance; it is not
the nominal `26 mm` note. The nonlinear table profile gives a D tip gap of
**1.146006 mm** at that actual tongue tip, not the profile's nominal 1.3 mm
endpoint gap. Scaling those actual dimensions and the supporting window geometry, and
opening the scaled lay profile to 0.8 mm, yields the A values above.

The body, tongue, regenerated ligature and plug are checked as valid connected
solids. Geometry checks verify the free span and tip gap, open airway and
window, wall thickness, seat fit, socket clearance and plug travel. A hidden `ReferenceLigature`
object retains the D clamp geometry used by this design; the printable A clamp
fits the compact body and scaled tongue.

## Acoustic and pressure proxies

The matched model gives a D/A fundamental of **89.170975 / 126.249289 Hz**
(ratio **1.4158114690**, targeting 100 cents above the tested G-sharp drone)
and a reed resonance of **308.732286 Hz** for A. The cantilever static
closing-pressure proxy is **19.273791 cmH2O** for the saved D reed and
**20.181883 cmH2O** for the A reed. The drone's steady laminar
`integral(ds / diameter^4)` resistance proxy is **0.131656283 mm^-3**,
compared with **0.140450786 mm^-3** for D. Full values and solver checks are embedded in both paired
FreeCAD documents.

These are comparative, uncalibrated model results—not measured pitch,
operating pressure or airflow. The model omits self-oscillating mean flow,
reed onset/choking, turbulence, bend losses and pressure-dependent tuning.
Hardware testing must establish actual pressure/air use and stable operation.
See the [A drone](../burdon_A/README.md) for its model assumptions and comparison procedure.

## Assembly and tuning

1. Butt the tongue against the shoulder step and snap on the A ligature, with
   its tip-facing edge 9.333 mm from the tongue root.
2. Fit the compact plug with its usual PTFE sealing wrap. Start with about
   **2.48 mm** between the plug head and collar. Keep that gap between **0.20
   and 4.75 mm** to retain thread engagement. Screwing in raises pitch; backing
   out lowers it. The modeled plug-only range is about **+9.7 / −9.6 cents**.
3. Seal the tail with the usual wrap and seat it in the 10 × 15 mm drone bore.

## Printing

All files ending ` (Meshed).stl` are binary and are oriented for printing:

| Part | Print orientation |
|---|---|
| `reed-body-A` | Plug/thread end down, tail up; 62 mm high |
| `tuning-plug-A` | Head down; 13.5 mm high |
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
- The alternate **0.6 mm-tongue pairing** is in
  [`burdon_reed_A_0.6mm/`](../burdon_reed_A_0.6mm/README.md).

Close the GUI documents and build the [A drone](../burdon_A/README.md) first;
the reed imports its matching chamber and bore design. Then run from this folder
with the headless FreeCAD 1.1 Flatpak:

```bash
flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/reed_gen.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
flatpak run --env=REED_ACTION=check --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/reed_gen.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
```

`REED_ACTION=export` validates the saved assembly and refreshes the meshes/STLs.
