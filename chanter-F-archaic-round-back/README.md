# F archaic round-back chanter

Experimental one-piece chanter targeting **F**, with a round front, locally rounded thumb grip, otherwise flat back and 8 mm cylindrical bore. Its closed fingering targets C D E F G G# A# C' D': close all holes for C, or open only the indicated hole for each other note. The top D' hole is on the back; there is no middle back hole.

The current CAD is **v0.29.0**. Its F tonic hole is 6 mm with a blended internal undercut, and the bore entrance at the reed seat has a 1 mm, 45-degree bevel. Hole numbers in the table below are CAD indices counted from the bell; top-down hole 3 is CAD hole 4 and top-down hole 5 is CAD hole 2. The back has a 10 mm radius around top-down holes 3 to 5, with 12 mm transitions to the flat back. Playing tests are needed to assess the tuning and grip.

## Acoustic basis

The F tonic opening has a 45-degree internal undercut blended into the bore.
Two aligned 2.5 mm tuning vents pass through the front and back near the horn
plug. Use the same reed and horn for comparisons and record every note with a
tuner at soft, normal and strong pressure. Note instability and, if possible,
air pressure. The tuning and pressure response need playing tests.

## Layout

Fingered bore length: **226.18 mm**; bore diameter: **8 mm**. Hole centres are measured from the bell end; chimney is wall length from the bore surface to the exterior.

| Hole | Target note | z (mm) | Diameter (mm) | Side | Chimney (mm) |
|---|---|---:|---:|---|---:|
| all closed | C | | | | |
| 0 | D | 30.21 | 7 | front, azimuth -20 degrees | 7.512 |
| 1 | E | 65.27 | 8 | front | 6.884 |
| 2 | F (tonic) | 93.66 | 6 | front, internal undercut | 6.375 |
| 3 | G | 123.84 | 7 | front | 5.834 |
| 4 | G# | 149.65 | 7 | front | 5.372 |
| 5 | A# | 174.82 | 7 | front | 4.920 |
| 6 | C' | 194.66 | 6 | front | 4.565 |
| 7 | D' | 216.01 | 6 | back, countersunk | 4.182 |

## Print and assembly

The exported binary STLs are already oriented for printing:

| Part | Orientation | Size (mm) |
|---|---|---|
| [chanter-whole (Meshed).stl](<chanter-whole (Meshed).stl>) | flat back down, rotated 38 degrees | 233.9 x 188.9 x 25.0 |
| [chanter-collar-filler (Meshed).stl](<chanter-collar-filler (Meshed).stl>) | stopper face down | 30.0 x 14.7 x 15.8 |
| [horn (Meshed).stl](<horn (Meshed).stl>) | socket end down | 89.5 x 68.0 x 119.8 |

The chanter fits a 250 x 210 x 220 mm MK4 bed; allow for brim and the printer's usable area. The rounded thumb area has underside overhangs steeper than 45 degrees and needs localized support. The horizontal bore, reed seat and holes need bridging; the plugs and barbs retain their overhangs. A brim helps the plugs; the horn needs its own support settings.

The flat back is engraved `archaic F, v0.29.0`. [F-chanter-v0.29.0.3mf](F-chanter-v0.29.0.3mf) contains the current mesh, settings, placement, adhesion discs and a localized support enforcer under the rounded grip. Use the tested FLEXI socket for predictable playing response; socket changes can dominate tuning and stability. Reslice before printing and remove the grip supports afterward.

Dry-fit the filler on the back of the collar, flush with the shoulder below the bag plug. Glue its mating surfaces with a suitable adhesive and keep adhesive out of the reed seat, bore and holes. Then fit the horn and reed. The bag plug is Ø20 mm.

## Model and commands

[chanter-F-archaic-round-back.FCStd](chanter-F-archaic-round-back.FCStd) uses native constrained sketches and expression-driven Part geometry. The `Parameters` VarSet contains the pipe and `hole_N_*` dimensions; `Parts`, `Assembled` and `Print` contain the body, horn and filler. The generator is embedded in the document. The filler cone is inset 0.001 mm to avoid coincident-surface booleans; its trimmed tips deviate less than 0.008 mm from the circular rim.

The current build uses the preserved [v0.28.0 CAD](reference-v0.28.0.FCStd) as its baseline. The `design` command explores its own model and does not change that CAD baseline or predict the current version's measured pitch.

```bash
./chanter-f-archaic.sh design [--force]
./chanter-f-archaic.sh build [--force]
./chanter-f-archaic.sh check
./chanter-f-archaic.sh export
./chanter-f-archaic.sh overhang
```

FreeCAD commands use the headless Flatpak. Design and build refuse to overwrite without `--force`. The current check verifies the baseline fingerprint, hole positions, unchanged grip and bore, localized geometry changes, valid solids, print-bed fit and embedded generator. The overhang scan flags the rounded grip; use the print project's support enforcer. Export verifies closed meshes and uses binary STL, 0.025 mm linear deflection and 2-degree angular deflection.
