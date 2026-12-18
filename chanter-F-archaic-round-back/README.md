# F archaic round-back chanter

Experimental one-piece chanter targeting **F**, with a round front, flat back and 8 mm cylindrical bore. Its closed fingering targets C D E F G G# A# C' D': close all holes for C, or open only the indicated hole for each other note. The top D' hole is on the back; there is no middle back hole.

## Acoustic basis

The [F-sharp sibling](../chanter-F-sharp-archaic-round-back/README.md) was reported to play **every note 100 cents above the intended scale**. This design preserves its hole-position proportions: all axial hole centres and the fingered bore length are multiplied by the same factor, **1.0886**. The original F layout kept the reference hole diameters, angles, bore diameter, reed and horn unchanged. The length targets a **100-cent modeled reduction of the tonic**.

The [playing report](../chanter-F-sharp-archaic-round-back/playing-feedback.json) fits an empirical deviation for each fingering. The [acoustic model](../acoustics/d_chanter/README.md) estimates how those deviations change with geometry. It is uncalibrated: the one grouped report does not determine the geometry response, and comparable reed, horn and playing conditions are assumed. Preserving geometric proportions does **not** guarantee identical musical intervals or a 100-cent shift at every hole: the model predicts shifts ranging from about -51 to -112 cents for the original F layout. These are not measured pitches, and prediction uncertainty is unknown.

The F chanter's second hole from the reed end (hole 6, below the thumb hole) was reported **80 cents sharp**. The [feedback record](playing-feedback.json) assumes the original [v0.0.0 model](reference-v0.0.0.FCStd), since the tested release and playing conditions were not specified. The current model reduces that hole from 6 to **5 mm**. The uncalibrated model estimates a 66-cent drop for 5 mm versus 137 cents for 4 mm, making 5 mm the closer standard size. These are estimates, not measured tuning; the new hole needs a playing test. This separate F report is not yet incorporated into the F-sharp reference fit.

Use the same reed and horn as the F-sharp instrument, and record every note with a tuner at soft, normal and strong pressure. Record the F-sharp reference under the same conditions; note instability and, if possible, air pressure. Use those measurements to assess both absolute F and the intervals.

## Layout

Fingered bore length: **219.34 mm**; bore diameter: **8 mm**. Hole centres are measured from the bell end; chimney is wall length from the bore surface to the exterior.

| Hole | Target note | z (mm) | Diameter (mm) | Side | Chimney (mm) |
|---|---|---:|---:|---|---:|
| all closed | C | | | | |
| 0 | D | 18.19 | 8 | front, azimuth -20 degrees | 7.668 |
| 1 | E | 60.21 | 8 | front | 6.902 |
| 2 | F (tonic) | 88.11 | 6 | front | 6.393 |
| 3 | G | 118.76 | 7 | front | 5.834 |
| 4 | G# | 143.15 | 7 | front | 5.390 |
| 5 | A# | 166.90 | 6 | front | 4.956 |
| 6 | C' | 192.79 | 5 | front | 4.484 |
| 7 | D' | 209.35 | 6 | back, countersunk | 4.182 |

## Print and assembly

The exported binary STLs are already oriented for printing:

| Part | Orientation | Size (mm) |
|---|---|---|
| [chanter-whole (Meshed).stl](<chanter-whole (Meshed).stl>) | flat back down, rotated 38 degrees | 228.5 x 184.7 x 25.0 |
| [chanter-collar-filler (Meshed).stl](<chanter-collar-filler (Meshed).stl>) | stopper face down | 30.0 x 14.7 x 15.7 |
| [horn (Meshed).stl](<horn (Meshed).stl>) | socket end down | 89.5 x 68.0 x 119.8 |

The chanter fits a 250 x 210 x 220 mm MK4 bed; allow for brim and the printer's usable area. The curved rear and filler pass the 45-degree overhang check. The horizontal bore, reed seat and holes need bridging; the plugs and barbs retain their overhangs. A brim helps the plugs; the horn needs its own support settings.

The flat back is engraved `archaic F, v0.0.1`, 0.4 mm deep. The narrow lettering needs short bridges, while the surrounding bed-contact surface remains flat.

The slicer project [F-chanter.3mf](F-chanter.3mf) contains its own older mesh; import the current STL for the new hole and release label.

Dry-fit the filler on the back of the collar, flush with the shoulder below the bag plug. Glue its mating surfaces with a suitable adhesive and keep adhesive out of the reed seat, bore and holes. Then fit the horn and reed. The bag plug is Ø20 mm.

## Model and commands

[chanter-F-archaic-round-back.FCStd](chanter-F-archaic-round-back.FCStd) uses native constrained sketches and expression-driven Part geometry. The `Parameters` VarSet contains the pipe and `hole_N_*` dimensions; `Parts`, `Assembled` and `Print` contain the body, horn and filler. The generator is embedded in the document. The filler cone is inset 0.001 mm to avoid coincident-surface booleans; its trimmed tips deviate less than 0.008 mm from the circular rim.

[design.json](design.json) contains the original experimental layout, fitted baseline deviations and estimated deviations before the hole-6 change; the build applies the 5 mm hole separately without changing positions. The design command uses the F-sharp sibling's [design.json](../chanter-F-sharp-archaic-round-back/design.json), [playing feedback](../chanter-F-sharp-archaic-round-back/playing-feedback.json), tested CAD snapshot and acoustic model; the check verifies their fingerprints. Retain the sibling and acoustic reference when regenerating.

```bash
./chanter-f-archaic.sh design [--force]
./chanter-f-archaic.sh build [--force]
./chanter-f-archaic.sh check
./chanter-f-archaic.sh export
./chanter-f-archaic.sh overhang
python3 -m unittest discover -s . -p test_design.py
```

FreeCAD commands use the headless Flatpak. Design and build refuse to overwrite without `--force`. The check validates the reference fingerprint, proportional hole positions, dimensions, holes, bore, horn, collar, print geometry, bed fit and embedded generator. The acoustic test independently verifies the modeled tonic shift to within 0.2 cents and reports the modeled shifts for the other notes in `design.json`. Export verifies closed meshes and uses binary STL, 0.025 mm linear deflection and 2-degree angular deflection.

Set `RELEASE_VERSION` in `chanter_f_archaic_build.py` to `MAJOR.MINOR.PATCH`, then rebuild and export to change the release label. Text outlines and the shared label generator are embedded in the model; the engraving uses native geometry.
