# F archaic round-back chanter

Experimental one-piece chanter targeting **F**, with a round front, flat back and 8 mm cylindrical bore. Its closed fingering targets C D E F G G# A# C' D': close all holes for C, or open only the indicated hole for each other note. The top D' hole is on the back; there is no middle back hole.

## Acoustic basis

The user reports that the preserved [v0.0.2 CAD](reference-v0.0.2.FCStd) plays quite well in **F#** with the new, 30%-more-economical reed. This is a qualitative report, not a set of measured note frequencies. Version 0.1.0 lengthened its fingered bore and scaled every hole's distance from the reed by **2^(80/1200) = 1.047294**, aiming for an 80-cent pitch reduction. Version 0.2.0 reduces the lowest playing hole from 8 to 7 mm and moves its centre **1.705 mm toward the reed**; all other playing holes remain unchanged.

The front tuning hole is now **1.5 mm**, 3 mm above the horn-plug shoulder. To estimate the lowest-hole shift, the [uncalibrated acoustic model](../acoustics/d_chanter/README.md) compared the previous 8 mm hole and 1 mm open vent with the new 7 mm hole and 1.5 mm open vent; it estimates no change in that note, subject to its assumptions. The vent also affects other notes. Neither the 80-cent scaling nor the lowest-hole compensation guarantees measured pitch: **the new version requires a playing test.**

Use the same reed and horn as the v0.0.2 test and record every note with a tuner at soft, normal and strong pressure. Note instability and, if possible, air pressure.

## Layout

Fingered bore length: **223.18 mm**; bore diameter: **8 mm**. Hole centres are measured from the bell end; chimney is wall length from the bore surface to the exterior.

| Hole | Target note | z (mm) | Diameter (mm) | Side | Chimney (mm) |
|---|---|---:|---:|---|---:|
| all closed | C | | | | |
| 0 | D | 20.21 | 7 | front, azimuth -20 degrees | 7.638 |
| 1 | E | 61.27 | 8 | front | 6.902 |
| 2 | F (tonic) | 89.66 | 6 | front | 6.393 |
| 3 | G | 120.84 | 7 | front | 5.834 |
| 4 | G# | 145.65 | 7 | front | 5.390 |
| 5 | A# | 169.82 | 6 | front | 4.956 |
| 6 | C' | 196.16 | 5 | front | 4.484 |
| 7 | D' | 213.01 | 6 | back, countersunk | 4.182 |

## Print and assembly

The exported binary STLs are already oriented for printing:

| Part | Orientation | Size (mm) |
|---|---|---|
| [chanter-whole (Meshed).stl](<chanter-whole (Meshed).stl>) | flat back down, rotated 38 degrees | 231.5 x 187.0 x 25.0 |
| [chanter-collar-filler (Meshed).stl](<chanter-collar-filler (Meshed).stl>) | stopper face down | 30.0 x 14.7 x 15.8 |
| [horn (Meshed).stl](<horn (Meshed).stl>) | socket end down | 89.5 x 68.0 x 119.8 |

The chanter fits a 250 x 210 x 220 mm MK4 bed; allow for brim and the printer's usable area. The curved rear and filler pass the 45-degree overhang check. The horizontal bore, reed seat and holes need bridging; the plugs and barbs retain their overhangs. A brim helps the plugs; the horn needs its own support settings.

The flat back is engraved `archaic F, v0.2.0`. The [slicer project](F-chanter.3mf) contains its own mesh; import the current STL for this release.

Dry-fit the filler on the back of the collar, flush with the shoulder below the bag plug. Glue its mating surfaces with a suitable adhesive and keep adhesive out of the reed seat, bore and holes. Then fit the horn and reed. The bag plug is Ø20 mm.

## Model and commands

[chanter-F-archaic-round-back.FCStd](chanter-F-archaic-round-back.FCStd) uses native constrained sketches and expression-driven Part geometry. The `Parameters` VarSet contains the pipe and `hole_N_*` dimensions; `Parts`, `Assembled` and `Print` contain the body, horn and filler. The generator is embedded in the document. The filler cone is inset 0.001 mm to avoid coincident-surface booleans; its trimmed tips deviate less than 0.008 mm from the circular rim.

The build derives dimensions from the preserved [v0.0.2 CAD](reference-v0.0.2.FCStd), not from the historical numerical targets in [design.json](design.json). The latter supplies note descriptions only. The older `design` command explores its own model and does not change the CAD baseline used by `build`; it is not a prediction of the new version's measured pitch.

```bash
./chanter-f-archaic.sh design [--force]
./chanter-f-archaic.sh build [--force]
./chanter-f-archaic.sh check
./chanter-f-archaic.sh export
./chanter-f-archaic.sh overhang
```

FreeCAD commands use the headless Flatpak. Design and build refuse to overwrite without `--force`. The check validates the reference fingerprint, adjusted hole dimensions and modeled differential tuning, tuning hole, bore, horn, collar, print geometry, bed fit and embedded generator. Export verifies closed meshes and uses binary STL, 0.025 mm linear deflection and 2-degree angular deflection.
