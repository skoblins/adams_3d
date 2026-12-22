# F-sharp archaic round-back chanter

The tested one-piece, 8 mm bore chanter was reported to play **every note 100 cents above the intended scale**, with an F# tonic. [tested-reference.FCStd](tested-reference.FCStd) preserves that tested source document byte-for-byte, including its original labels. The previous model enlarged the F# tonic hole from 6 to 7 mm to match the hole above it. Version 0.1.0 retained that diameter and scaled the fingered bore length and every hole's distance from the reed by **2^(80/1200) = 1.047294**, aiming for 80 cents lower with the more economical reed. It added a 1 mm front tuning hole 3 mm above the horn-plug shoulder. Version 0.2.0 keeps that vent and moves holes 2 and 3 from the top (A# and G#, counting the thumb hole as 0) **1 mm toward the reed**, half the change on the F sibling. [reference-v0.1.0.FCStd](reference-v0.1.0.FCStd) preserves the prior version.

Version 0.3.0 restores top hole 3 to its v0.1.0 position, shifts top hole 2 by 1.5 mm and top hole 5 by 1 mm toward the reed, relative to v0.1.0, and enlarges the tuning hole to 1.5 mm. Top hole 5 (the tonic) has a 45-degree internal undercut with an unchanged 7 mm front opening. The chosen undercut is 1 mm deep radially from the bore surface, with 0.01 mm overlap into the bore for a reliable cut.

The vent affects tuning, especially the lowest notes; the new hole positions are an untested hypothesis, not a measured correction for this F-sharp instrument. Actual pitches and intervals require a playing test with the new reed. The chanter has seven front finger holes and one top thumb hole, with closed (archaic) fingering: all finger holes closed for the lowest note, then only the indicated finger hole open for each subsequent note.

The note names in [design.json](design.json) and the table below are the **intended labels**, not the sounding labels of this instrument. The reported F# tonic corresponds to hole 2. The report applies to the whole scale; individual frequencies, octave numbers, uncertainties and playing conditions were not supplied.

The uncalibrated bore model estimates changes of roughly -27 to -61 cents across the fingerings for the proportional lengthening alone, without the new vent. It does not model this reed, so neither that range nor a uniform -80 cents is a measured result.

| Hole | Nominal label | z (mm) | Diameter (mm) | Side |
|---|---|---:|---:|---|
| all closed | C | | | |
| 0 | D | 17.50 | 8 | front, azimuth -20 degrees |
| 1 | E | 57.93 | 8 | front |
| 2 | F (reported sounding tonic: F#) | 85.77 | 7 | front, internal undercut |
| 3 | G | 114.25 | 7 | front |
| 4 | G# | 137.71 | 7 | front |
| 5 | A# | 162.06 | 6 | front |
| 6 | C' | 185.47 | 6 | front |
| 7 | D' | 201.39 | 6 | back, countersunk |

Fingered bore length: **211.01 mm**. The preserved design record describes the original 201.48 mm instrument with the 6 mm tonic hole and uses the uncalibrated [D-chanter acoustic model](../acoustics/d_chanter/README.md); its frequencies are predictions for that reference, not the current model. The grouped report is saved in [playing-feedback.json](playing-feedback.json). The tonic was also reported to drop about 80 cents at normal pressure, while the low pressure needed for tuning leaves the reed and drone underblown.

## Print and assembly

| Part | Orientation | Size (mm) |
|---|---|---|
| [chanter-whole (Meshed).stl](<chanter-whole (Meshed).stl>) | flat back down, rotated 38 degrees | 221.9 x 179.5 x 25.0 |
| [chanter-collar-filler (Meshed).stl](<chanter-collar-filler (Meshed).stl>) | stopper face down | 30.0 x 14.7 x 15.4 |
| [horn (Meshed).stl](<horn (Meshed).stl>) | socket end down | 89.5 x 68.0 x 119.8 |

The body fits a 250 x 210 x 220 mm MK4 bed; allow for brim and the printer's usable area. The curved rear and filler pass the 45-degree overhang check. The bore, reed seat and holes need bridging; the plugs and barbs retain their overhangs. A brim helps the plugs; the horn needs its own support settings.

The flat back of the current STL is engraved `archaic F#, v0.3.0`, 0.4 mm deep. The lettering needs short bridges; the surrounding bed-contact surface remains flat. The preserved slicer project [chanter-whole (Meshed).3mf](<chanter-whole (Meshed).3mf>) contains older geometry; import the current STL.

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

FreeCAD commands use the headless Flatpak. Design and build refuse to overwrite without `--force`. The design command reproduces the original nominal reference targets, not the current model. The build applies the tonic-hole enlargement, 80-cent axial scaling, hole shifts and internal undercut to that reference. Check validates the exact shifts against v0.1.0, other hole dimensions, undercut, tuning vent, preserved reference fingerprint and print layout. The cylindrical-hole model does not model the undercut. Export verifies closed binary meshes at 0.025 mm linear and 2-degree angular deflection.

Set `RELEASE_VERSION` in `chanter_f_archaic_build.py` to `MAJOR.MINOR.PATCH`, then rebuild and export to change the release label. Text outlines and the shared label generator are embedded in the model; the engraving uses native geometry.
