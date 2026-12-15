# Compact round F drone

This round musette drone is paired with the [compact 0.45 mm F reed](../burdon_reed_F/README.md).
It targets an equal-tempered minor third above the tested
[876.09593 mm D drone](../burdon_D_876mm/README.md): a frequency ratio of
`2^(3/12)` (300 cents). The acoustic calculation uses the D reference snapshot
preserved in the [canonical A drone](../burdon_A/README.md).

## Geometry

| Feature | Value |
|---|---:|
| Reed-seat face to outlet centreline | **717.962466 mm** |
| Main bore, constant diameter | **8.466185 mm** |
| Spiral layout | Three folded turns |
| Disc diameter | **93.329 mm** |
| Print height | **70.532 mm** |
| Minimum validated inter-channel wall | **1.200 mm** |
| Reed seat | **10 mm diameter x 15 mm deep** |
| Standard bag-socket spigot | **20.1 mm diameter x 50 mm insertion** |

The constant bore keeps the pitch steadier with rising blowing pressure than
a widening bore does. The measured maximum insertion diameter above the disc
is **20.1 mm**.
The airway inlet and outlet are open. The underside has **24 pt**, **0.4 mm
deep** engraved text:

```
L: 718mm
d: 8.47 mm
```

The engraving clears the airway by **12.07 mm**. The compatible F reed has an
8 mm bore through its tail and a 9.7 mm OD tail for the existing seat.
The upper disc face is also engraved **`F`**, upright, in 24 pt text
0.4 mm deep, with at least 0.8 mm of backing.

## Acoustic design

The drone remains unchanged after hardware tests with a 0.4 mm tongue; the
paired reed now offers a 0.45 mm tongue for an intermediate stiffness.
The original design calculation used a **0.5 mm** tongue and 0.8 mm tip
opening, and represents the F chamber, transitions, tuning plug and constant
bore independently of the D reference. With that original modeled tongue:

- D / F modeled fundamentals: **89.170975 / 106.042758 Hz**; ratio
  **1.189207115** (300 cents).
- D / F modeled reed resonances: **205.821524 / 244.764421 Hz**.
- D and F steady laminar channel-resistance proxy: **0.140450786 mm^-3**.
- Cantilever closing-pressure proxy: D **19.273791 cmH2O**; F
  **15.856385 cmH2O** (ratio **0.822692**).
- Refining the acoustic bore discretization from 1,024 to 4,096 segments
  changes the ratio by about **0.0001 cent**.

These are comparative, uncalibrated model results, not measured playing pitch,
airflow or pressure. The model omits self-oscillating mean flow, reed onset,
choking, turbulence, bend losses and pressure-dependent tuning. Equal proxy
values do not prove equal air consumption or playing pressure. The model
predicts a 61.5-cent rise when changing the tongue from 0.4 to 0.45 mm at the
same nominal settings; the actual change requires a hardware test. Test the F and D
under the same conditions at low, normal and high bag pressure.

## Printing and regeneration

Print `burdon (Meshed).stl` disc-down, spigot-up in airtight PETG, keeping
supports out of the airway. The binary STL is meshed with **0.025 mm linear /
2 degree angular deflection**, `Relative=False`.

The [FreeCAD document](Burdon.FCStd) contains the body, parameters, hidden
centreline, embedded sources and reference snapshots, and print mesh.
[`burdon_gen.py`](burdon_gen.py) builds and checks geometry and export;
[`acoustics.py`](acoustics.py) and [`test_acoustics.py`](test_acoustics.py)
contain the model and regressions. The shared
[`pitch_labels.py`](../burdon_D/pitch_labels.py) source is embedded in the
document. If creating the document from scratch, the
generator reads the preserved D snapshot from `burdon_A/Burdon.FCStd`; subsequent
builds use the F document's own snapshot.

Close the GUI document and run from this directory using FreeCAD 1.1:

```bash
flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/burdon_gen.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
flatpak run --env=FOLDED_ACTION=check --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/burdon_gen.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/test_acoustics.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
```

Build the drone first if its design changes, then rebuild the
[matched reed](../burdon_reed_F/README.md) to synchronize its snapshot.
Reload regenerated STLs into any slicer project.
