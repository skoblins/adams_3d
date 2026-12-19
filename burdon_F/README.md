# Compact round F drone

This round musette drone is paired with the [compact 0.45 mm F reed](../burdon_reed_F/README.md).
The tested 776.147905 mm version played F-sharp with the current reed. Its
832.051504 mm successor, with the same bore and reed, was reported to play
perfectly. This new version widens the taper to **30% of mean diameter** while
retuning channel length to preserve the successful version's modeled pitch.
The player reported that this 30% version with the F reed plays very well;
no exact pitch, pressure or playing conditions were supplied.
The acoustic calculation uses the D reference snapshot preserved in the
[canonical A drone](../burdon_A/README.md).

## Geometry

| Feature | Value |
|---|---:|
| Reed-seat face to outlet centreline | **859.549701 mm** |
| Main bore, linear taper | **7.402813 mm** inlet to **10.015571 mm** outlet |
| Inlet/outlet difference | **30% of mean diameter** |
| Spiral layout | Three folded turns |
| Disc diameter | **105.725 mm** |
| Print height | **73.631 mm** |
| Minimum validated inter-channel wall | **1.967 mm** |
| Reed seat | **10 mm diameter x 15 mm deep** |
| Standard bag-socket spigot | **20.1 mm diameter x 50 mm insertion** |

The inlet and outlet diameters differ by 30 % of their mean (15 % below the
mean at the inlet, 15 % above it at the outlet) to increase the taper. The
channel length is retuned to preserve the successful 832.051504 mm version's
modeled pitch. The outlet is 0.016 mm wider than the 10 mm reed-seat bore;
the geometry checks pass. The measured maximum insertion diameter above the disc is
**20.1 mm**.
The airway inlet and outlet are open. The underside has **24 pt**, **0.4 mm
deep** engraved text:

```
L: 860mm
d: 7.40 ->
10.02 mm
```

The engraving clears the airway by **7.87 mm**. The compatible F reed has an
8 mm bore through its tail and a 9.7 mm OD tail for the existing seat.
The upper disc face is also engraved **`F`**, upright, in 24 pt text
0.4 mm deep, with at least 0.8 mm of backing.

## Acoustic design

The calculation uses the current **0.45 mm** tongue and **1.1 mm** tip
opening, and represents the F chamber, transitions, tuning plug and tapered
bore independently of the D reference. At the saved reed settings:

- F-sharp version / successful F version / new profile modeled fundamentals:
  **103.673735 / 97.854976 / 97.854976 Hz**. The new profile is within
  **0.000001 cent** of the successful F version in the model.
- D / F modeled reed resonances: **205.821524 / 220.287979 Hz**.
- D / successful F / new profile steady laminar channel-resistance proxies:
  **0.140450786 / 0.150498516 / 0.162009316 mm^-3**. The new profile is
  about **7.6%** higher than the successful version.
- Cantilever closing-pressure proxy: D **19.273791 cmH2O**; F
  **15.894044 cmH2O** (ratio **0.824645**).
- Refining the acoustic bore discretization from 1,024 to 4,096 segments
  changes the tested/lengthened frequency ratio by less than **0.0001 cent**.

These are comparative, uncalibrated model results, not measured playing pitch,
airflow or pressure. The model omits self-oscillating mean flow, reed onset,
choking, turbulence, bend losses and pressure-dependent tuning. Proxy
values do not establish real-world air consumption or playing pressure. See the
[reed model](../burdon_reed_F/README.md) for the paired reed's settings.
Test the F and D
under the same conditions at low, normal and high bag pressure.

The acoustic source records qualitative hardware observations: F-sharp at
776.147905 mm, the successful F result at 832.051504 mm, and good playability
at 859.549701 mm with the 30% taper and 0.45 mm reed. It reports an observation
only for matching bore and reed dimensions; it does not treat the reports as
exact frequency measurements.

## Printing and regeneration

Print `burdon (Meshed).stl` disc-down, spigot-up in airtight PETG, keeping
supports out of the airway. The binary STL is meshed with **0.024 mm linear /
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
The 3MF remains a snapshot of the previous profile and does not update
automatically; reload the newly generated STL if using it.
