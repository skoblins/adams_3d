# Compact F drone reed — 0.45 mm tongue

This reed is paired with the [round F drone](../burdon_F/README.md). Its
tongue and supporting lay are sized from the measured D reference, with a
**0.45 mm** tongue selected between the tested 0.4 mm and 0.5 mm thicknesses.
The drone and reed geometry are otherwise unchanged. The lay keeps D's
quadratic profile and opens to **0.8 mm** at the tongue tip.
The plug and ligature are specific to this F reed.

## Geometry and assembly

- PETG tongue: **6.697 mm wide x 31.810 mm long x 0.450 mm thick**.
- Actual free vibrating span: **20.091 mm**; tip opening: **0.800 mm**.
- Stadium window: **3.348 mm wide x 15.068 mm long**, fully covered by the
  tongue.
- Body: **68.847 mm** long including the tail. The table section is **15 mm
  OD** around a **9 mm chamber**. The shoulder and thread collar are **16.4 mm
  OD**. Minimum lay wall is **0.893 mm**; full thread collar wall is **2.1 mm**.
- Ligature: **18.2 mm OD**, **11.05 mm** snap opening, **0.10 mm** nominal pad
  preload with the 0.45 mm tongue. Its geometry is unchanged; place its
  tip-facing edge **11.719 mm** from the tongue root.
- Plug: **M12 x 1.25**, **10.5 mm** shank and **3 mm** head. At the nominal
  setting its face is **5.475 mm** beyond the table end. The checked travel
  is **3.20–7.75 mm**, retaining at least three full turns of engagement.
- Tail: **8 mm bore, 9.7 mm OD, 15 mm long**, fitting the drone's **10 x 15 mm**
  seat. The largest reed insertion diameter is **18.2 mm**, inside the standard
  socket's **20.4 mm** bore.

Butt the tongue against the shoulder step and snap on the F ligature at the
position above. Wrap the plug with PTFE tape and start with a **2.475 mm**
gap between the plug head and collar. Keep that gap between **0.20 and
4.75 mm** to retain engagement. Screwing in raises pitch; backing out lowers
it. The modeled plug-only range is approximately **+7.3 / -7.2 cents**.
Seal the tail with the usual wrap and insert it into the drone seat.

The saved assembly checks the wall, backing, open airway and window, free
span, tip gap, clip preload, seat and socket fit, and plug collision and
engagement at nominal and both ends of travel.

## Printing

All ` (Meshed).stl` files are binary and print-oriented:

| Part | Print orientation |
|---|---|
| `reed-body-F` | Plug/thread end down, tail up |
| `tuning-plug-F` | Head down |
| `ligature-F` | Flat |
| `tongue-F-0.45` | Flat, **0.45 mm** high |

Use PETG. Print the tongue with a 0.4 mm nozzle and **three 0.15 mm layers**, aligning
rectilinear top/bottom lines along its length. Mesh export uses **0.025 mm
linear / 2 degree angular deflection**, `Relative=False`; every STL is reloaded
and checked as a closed mesh.

## Model and regeneration

At the same saved free span, tip gap and plug position, the model predicts
**100.080 Hz** for the 0.4 mm tongue and **103.701 Hz** for 0.45 mm: a
**61.5-cent rise**. The closing-pressure proxy rises by **42.4%**, from the
cubic thickness relationship. The 0.45 mm reed's proxy is **11.559 cmH2O**.
These are not measurements of actual pitch, airflow, operating pressure or
stability; hardware testing and possibly tuning adjustments are necessary.
See the [F drone](../burdon_F/README.md) for model limitations.

The [FreeCAD document](burdon_reed_F.FCStd) contains the assembly, parameter
snapshots, embedded source and separated print meshes. Close GUI documents,
build the F drone first, then run these commands from this directory:

```bash
flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/reed_gen.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
flatpak run --env=REED_ACTION=check --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/reed_gen.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
```

`REED_ACTION=export` validates the saved assembly and refreshes the meshes/STLs.
