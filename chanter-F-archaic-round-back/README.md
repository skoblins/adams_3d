# F archaic round-back chanter

Experimental one-piece chanter targeting **F**, with a round front, flat back and 8 mm cylindrical bore. Its closed fingering targets C D E F G G# A# C' D': close all holes for C, or open only the indicated hole for each other note. The top D' hole is on the back; there is no middle back hole.

The current release is **v0.17.0**. The F tonic hole is **6 mm**, with its existing blended internal undercut and its centre at z=92.16 mm. The reed-side entry to the 8 mm bore has a **1 mm axial × 1 mm radial, 45-degree bevel**, giving a 10 mm opening into the 18 mm reed seat. This provides clearance for the reed edges at the bore shoulder; the effect on pressure-dependent tuning needs a playing test. The cylindrical bore below the bevel and the remaining hole positions and diameters are retained.

## Acoustic basis

The user reports that the preserved [v0.0.2 CAD](reference-v0.0.2.FCStd) plays quite well in **F#** with the new, 30%-more-economical reed. This is a qualitative report, not a set of measured note frequencies. Version 0.1.0 lengthened its fingered bore and scaled every hole's distance from the reed by **2^(80/1200) = 1.047294**, aiming for an 80-cent pitch reduction. Version 0.2.0 reduced the lowest playing hole from 8 to 7 mm and moved its centre **1.705 mm toward the reed**. Version 0.3.0 moves holes 2 and 3 from the top (the A# and G# holes, counting the thumb hole as 0) another **2 mm toward the reed**, relative to the preserved [v0.2.0 CAD](reference-v0.2.0.FCStd).

After playing v0.2.0 the user corrected the earlier suggestion for top hole 3. Version 0.4.0 restores it to its v0.2.0 position, retains the 2 mm shift of top hole 2, and moves top hole 5 (the F tonic) 1 mm toward the reed. That hole has a 45-degree internal undercut: its front opening remains 6 mm, widening toward the bore. The chosen undercut is 1 mm deep radially from the bore surface, with 0.01 mm overlap into the bore for a reliable cut.

Version 0.5.0 moves top hole 1 (C') **1.5 mm toward the bell** and top hole 7 (the lowest D hole) **1 mm toward the reed** relative to the preserved [v0.4.0 CAD](reference-v0.4.0.FCStd). The remaining holes and the undercut are unchanged.

Version 0.6.0 blends the tonic-hole undercut into the bore below its roof, avoiding the printed-in shelf seen around layers 69-70 in v0.5.0. The outer opening and 45-degree outer taper remain unchanged. The additional internal relief may affect tuning and needs a playing test; [v0.5.0](reference-v0.5.0.FCStd) is preserved for comparison.

Version 0.7.0 enlarges the front tuning hole from 1.5 to **2 mm**, retaining its position 3 mm above the horn-plug shoulder. For v0.2.0, the [uncalibrated acoustic model](../acoustics/d_chanter/README.md) compared the previous 8 mm lowest hole and 1 mm open vent with the 7 mm hole and 1.5 mm open vent; it estimated no change in that note, subject to its assumptions. That historical estimate does not include the additional v0.5.0 shift or the larger vent. The vent also affects other notes. The user reports that [v0.7.0](reference-v0.7.0.FCStd) tunes very well at a precise pressure, but is highly pressure-sensitive and exhausting to play; see the [qualitative pressure report](../acoustics/d_chanter/archaic-f-070-pressure-feedback.json). The experimental [small reed](../small-chanter-reed/README.md) has not yet been playing-tested.

Version 0.8.0 enlarges hole 1 counting from the top (C', CAD hole 6) from **5 to 6 mm**, the next size in the user's 3, 4, 5, 6 mm sequence, and moves its centre **0.5 mm toward the bell**. The other playing holes and the 2 mm tuning vent are unchanged. This adjustment needs a playing test.

Version 0.9.0 also enlarges hole 2 from the top (A#, CAD hole 5) from **6 to 7 mm**, without moving it. The other holes and tuning vent remain unchanged. The new version needs a playing test.

Version 0.10.0 extends the pipe **3 mm below the lowest playing hole** because the closed C was several cents high. It also moves the F tonic hole **1 mm toward the bell**, leaving all other playing holes and the 2 mm tuning vent fixed relative to the reed. The tuning vent is now 6 mm above the horn-plug shoulder. The previous design is preserved as [v0.9.0](reference-v0.9.0.FCStd). The resulting tuning needs a playing test.

Version 0.11.0 moves the 2 mm tuning vent **3 mm toward the bell**, back to 3 mm above the horn-plug shoulder. The playing holes are unchanged from [v0.10.0](reference-v0.10.0.FCStd). The effect on tuning needs a playing test.

The existing [v0.12.0 CAD](reference-v0.12.0.FCStd) adds a matching 2 mm opening through the back wall. Version 0.13.0 enlarges both aligned openings to **2.5 mm**, allowing a needle to pass through the entire pipe. Both openings act as tuning vents, so recheck the tuning by playing.

Version 0.14.0 moves top-down hole 7 (lowest D) **2 mm toward the reed**, enlarges hole 5 (F tonic) from **6 to 7 mm**, and moves hole 1 (C') **1.5 mm toward the bell**. The F hole retains its 45-degree internal undercut. Other playing holes and the through tuning vent are unchanged from [v0.13.0](reference-v0.13.0.FCStd). A playing test is needed.

Version 0.15.0 moves top-down hole 6 (E) **1 mm toward the reed**, with all other holes unchanged from [v0.14.0](reference-v0.14.0.FCStd). A playing test is needed.

Version 0.16.0 moves top-down holes 1 (C') and 5 (F tonic) **0.5 mm toward the bell**. The remaining holes and the 2.5 mm through tuning vent are unchanged from [v0.15.0](reference-v0.15.0.FCStd). A playing test is needed.

Use the same reed and horn as the v0.0.2 test and record every note with a tuner at soft, normal and strong pressure. Note instability and, if possible, air pressure.

## Layout

Fingered bore length: **226.18 mm**; bore diameter: **8 mm**. Hole centres are measured from the bell end; chimney is wall length from the bore surface to the exterior.

| Hole | Target note | z (mm) | Diameter (mm) | Side | Chimney (mm) |
|---|---|---:|---:|---|---:|
| all closed | C | | | | |
| 0 | D | 26.21 | 7 | front, azimuth -20 degrees | 7.584 |
| 1 | E | 65.27 | 8 | front | 6.884 |
| 2 | F (tonic) | 92.16 | 6 | front, internal undercut | 6.402 |
| 3 | G | 123.84 | 7 | front | 5.834 |
| 4 | G# | 148.65 | 7 | front | 5.390 |
| 5 | A# | 174.82 | 7 | front | 4.920 |
| 6 | C' | 195.16 | 6 | front | 4.556 |
| 7 | D' | 216.01 | 6 | back, countersunk | 4.182 |

## Print and assembly

The exported binary STLs are already oriented for printing:

| Part | Orientation | Size (mm) |
|---|---|---|
| [chanter-whole (Meshed).stl](<chanter-whole (Meshed).stl>) | flat back down, rotated 38 degrees | 233.9 x 188.9 x 25.0 |
| [chanter-collar-filler (Meshed).stl](<chanter-collar-filler (Meshed).stl>) | stopper face down | 30.0 x 14.7 x 15.8 |
| [horn (Meshed).stl](<horn (Meshed).stl>) | socket end down | 89.5 x 68.0 x 119.8 |

The chanter fits a 250 x 210 x 220 mm MK4 bed; allow for brim and the printer's usable area. The curved rear and filler pass the 45-degree overhang check. The horizontal bore, reed seat and holes need bridging; the plugs and barbs retain their overhangs. A brim helps the plugs; the horn needs its own support settings.

The flat back is engraved `archaic F, v0.17.0`. [F-chanter-v0.17.0.3mf](F-chanter-v0.17.0.3mf) contains the current meshes with the established slicer settings, placement and adhesion discs. Its bell-end disc clears the rear tuning opening. Reslice before printing; earlier projects contain older meshes.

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

FreeCAD commands use the headless Flatpak. Design and build refuse to overwrite without `--force`. The check validates the reference fingerprint, exact hole dimensions against the preserved references, F undercut, tuning hole, bore, the 45-degree reed-entry bevel and its cross-sections, horn, collar, print geometry, bed fit and embedded generator. Geometry differences against [v0.16.0](reference-v0.16.0.FCStd) must stay within the F-hole cutters and reed-entry bevel. Its cylindrical-hole model does not model the undercut or predict the final tuning. Export verifies closed meshes and uses binary STL, 0.025 mm linear deflection and 2-degree angular deflection.
