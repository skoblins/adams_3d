# Compact round F drone

This round musette drone is paired with the [compact 0.45 mm F reed](../burdon_reed_F/README.md).
The tested 776.147905 mm version played F-sharp with the current reed. This
version lengthens its channel to target a modeled 100-cent drop to F while
retaining its bore and reed. The player reported a **perfect result** on the
lengthened version; no exact frequency or playing conditions were supplied.
The acoustic calculation uses the D reference snapshot preserved in the
[canonical A drone](../burdon_A/README.md).

## Geometry

| Feature | Value |
|---|---:|
| Reed-seat face to outlet centreline | **832.051504 mm** |
| Main bore, linear taper | **7.838273 mm** inlet to **9.580111 mm** outlet (inlet/outlet 0.90/1.10) |
| Spiral layout | Three folded turns |
| Disc diameter | **102.241 mm** |
| Print height | **72.760 mm** |
| Minimum validated inter-channel wall | **1.705 mm** |
| Reed seat | **10 mm diameter x 15 mm deep** |
| Standard bag-socket spigot | **20.1 mm diameter x 50 mm insertion** |

The inlet and outlet diameters differ by 20 % of their mean (10 % below the
mean at the inlet, 10 % above it at the outlet) so the pitch falls less with
rising blowing pressure. The length-only change increases the modeled channel
resistance. The measured maximum insertion diameter above the disc is
**20.1 mm**.
The airway inlet and outlet are open. The underside has **24 pt**, **0.4 mm
deep** engraved text:

```
L: 832mm
d: 7.84 ->
9.58 mm
```

The engraving clears the airway by **6.92 mm**. The compatible F reed has an
8 mm bore through its tail and a 9.7 mm OD tail for the existing seat.
The upper disc face is also engraved **`F`**, upright, in 24 pt text
0.4 mm deep, with at least 0.8 mm of backing.

## Acoustic design

The calculation uses the current **0.45 mm** tongue and **1.1 mm** tip
opening, and represents the F chamber, transitions, tuning plug and tapered
bore independently of the D reference. At the saved reed settings:

- Tested / lengthened F modeled fundamentals: **103.673735 / 97.854976 Hz**,
  a **100-cent reduction**.
- D / F modeled reed resonances: **205.821524 / 220.287979 Hz**.
- D / lengthened F steady laminar channel-resistance proxies:
  **0.140450786 / 0.150498516 mm^-3**. The tested F proxy was
  **0.140450786 mm^-3**; lengthening raises it by about **7.2%**.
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

The acoustic source records both qualitative hardware observations: F-sharp
at 776.147905 mm and the successful F result at 832.051504 mm, with the
0.45 mm reed. It reports an observation only for matching bore and reed
dimensions; it does not treat the reports as exact frequency measurements.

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
The restored 3MF is a snapshot of the old drone and does not update automatically.
