# F-sharp archaic round-back chanter

The tested one-piece, 8 mm bore chanter was reported to play **every note 100 cents above the intended scale**, with an F# tonic. [tested-reference.FCStd](tested-reference.FCStd) preserves that tested source document byte-for-byte, including its original labels. The current model enlarges only the F# tonic hole from 6 to 7 mm to match the hole above it. This change has not yet been playing-tested. The chanter has seven front holes and one top thumb hole, with closed (archaic) fingering: all holes closed for the lowest note, then only the indicated hole open for each subsequent note.

The note names in [design.json](design.json) and the table below are the **intended labels**, not the sounding labels of this instrument. The reported F# tonic corresponds to hole 2. The report applies to the whole scale; individual frequencies, octave numbers, uncertainties and playing conditions were not supplied.

| Hole | Nominal label | z (mm) | Diameter (mm) | Side |
|---|---|---:|---:|---|
| all closed | C | | | |
| 0 | D | 16.71 | 8 | front, azimuth -20 degrees |
| 1 | E | 55.31 | 8 | front |
| 2 | F (reported sounding tonic: F#) | 80.94 | 7 | front |
| 3 | G | 109.09 | 7 | front |
| 4 | G# | 131.49 | 7 | front |
| 5 | A# | 153.31 | 6 | front |
| 6 | C' | 177.09 | 6 | front |
| 7 | D' | 192.30 | 6 | back, countersunk |

Fingered bore length: **201.48 mm**. The preserved design record describes the original 6 mm tonic hole and uses the uncalibrated [D-chanter acoustic model](../acoustics/d_chanter/README.md) and its original nominal note IDs; its frequencies are model predictions for the tested reference, not tuner readings or predictions for the enlarged hole. The grouped report is saved in [playing-feedback.json](playing-feedback.json). The tonic was also reported to drop about 80 cents at normal pressure, while the low pressure needed for tuning leaves the reed and drone underblown. A separate [F-target sibling](../chanter-F-archaic-round-back/README.md) preserves the original reference proportions and uses the earlier feedback to target a modeled semitone reduction at the tonic.

## Print and assembly

| Part | Orientation | Size (mm) |
|---|---|---|
| [chanter-whole (Meshed).stl](<chanter-whole (Meshed).stl>) | flat back down, rotated 38 degrees | 214.4 x 173.7 x 25.0 |
| [chanter-collar-filler (Meshed).stl](<chanter-collar-filler (Meshed).stl>) | stopper face down | 30.0 x 14.7 x 15.1 |
| [horn (Meshed).stl](<horn (Meshed).stl>) | socket end down | 89.5 x 68.0 x 119.8 |

The body fits a 250 x 210 x 220 mm MK4 bed; allow for brim and the printer's usable area. The curved rear and filler pass the 45-degree overhang check. The bore, reed seat and holes need bridging; the plugs and barbs retain their overhangs. A brim helps the plugs; the horn needs its own support settings.

The flat back of the current STL is engraved `archaic F#, v0.0.1`, 0.4 mm deep. The lettering needs short bridges; the surrounding bed-contact surface remains flat. The preserved slicer project [chanter-whole (Meshed).3mf](<chanter-whole (Meshed).3mf>) contains the tested, unlabelled geometry and the original 6 mm hole; use the STL for the enlarged hole.

Dry-fit the filler on the back of the collar, flush with the shoulder below the bag plug. Glue its mating surfaces with suitable adhesive, keeping the reed seat, bore and holes clear. Fit the horn and reed. The bag plug is Ø20 mm.

## Model and commands

[chanter-F-sharp-archaic-round-back.FCStd](chanter-F-sharp-archaic-round-back.FCStd) contains native constrained sketches and expression-driven Part geometry. The `Parameters` VarSet controls the body and `hole_N_*` dimensions. `Parts`, `Assembled` and `Print` contain the body, horn and filler; the generator is embedded. The collar cone is inset 0.001 mm to avoid coincident-surface booleans.

```bash
./chanter-f-sharp-archaic.sh check
./chanter-f-sharp-archaic.sh export
./chanter-f-sharp-archaic.sh overhang
./chanter-f-sharp-archaic.sh build [--force]
./chanter-f-sharp-archaic.sh design [--force]
```

FreeCAD commands use the headless Flatpak. Design and build refuse to overwrite without `--force`; the F sibling also verifies the fingerprint of this design record. The design command reproduces the original nominal model targets, not the reported F# pitch as an absolute measured frequency. The build applies the 7 mm tonic-hole change to that reference without moving any holes. Check validates the saved geometry against the tested reference with that enlargement and the print layout. Export verifies closed binary meshes at 0.025 mm linear and 2-degree angular deflection.

Set `RELEASE_VERSION` in `chanter_f_archaic_build.py` to `MAJOR.MINOR.PATCH`, then rebuild and export to change the release label. Text outlines and the shared label generator are embedded in the model; the engraving uses native geometry.
