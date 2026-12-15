# chanter-D-conical-bore

A one-piece D chanter with the round-front, flat-back body of [chanter-D-medieval-round-back](../chanter-D-medieval-round-back/README.md) and a conical (tapered) fingered bore whose length, diameters and holes are acoustic design variables.

## Parts

All STL files are binary and already oriented for printing. Bore length, bore and holes differ per preset (see [design.json](design.json)); the horn is identical for every preset.

| STL | Orientation | Size (mm) |
|---|---|---|
| [chanter-whole-reverse (Meshed).stl](<chanter-whole-reverse (Meshed).stl>) | lying on the flat back, turned 38 degrees on the bed | 196.6 x 159.8 x 25.0 |
| [chanter-whole-widening (Meshed).stl](<chanter-whole-widening (Meshed).stl>) | lying on the flat back, turned 38 degrees on the bed | 213.3 x 172.8 x 25.0 |
| [chanter-collar-filler-reverse (Meshed).stl](<chanter-collar-filler-reverse (Meshed).stl>) | stopper face down, glue surfaces up | 30.0 x 14.7 x 15.7 |
| [chanter-collar-filler-widening (Meshed).stl](<chanter-collar-filler-widening (Meshed).stl>) | stopper face down, glue surfaces up | 30.0 x 14.7 x 15.7 |
| [horn (Meshed).stl](<horn (Meshed).stl>) | socket end down | 89.5 x 68.0 x 119.8 |

Print one chanter, the collar filler of the same preset and the horn. The filler's lower end follows the outer taper, whose slope depends on `pipe_len`, so the two fillers differ slightly (0.03 % in volume). The export writes a single `chanter-collar-filler (Meshed).stl` instead when all presets give the same filler.

The flat back carries a 0.4 mm-deep release label identifying the preset, such as `D-reverse, v0.0.0` or `D-widening, v0.0.0`. The narrow lettering needs short bridges; the surrounding bed-contact surface remains flat.

The slicer project [chanter-whole-widening (Meshed).3mf](<chanter-whole-widening (Meshed).3mf>) contains its own mesh; import the current widening STL to print the release label.

| Preset | Bore | `pipe_len` | Bed margin (250 x 210 mm) |
|---|---|---|---|
| `reverse` (default) | 7 mm at the bell, widening to 9 mm at the reed | 178.9 mm | 53.4 / 50.2 mm |
| `widening` | 9 mm at the bell, narrowing to 7 mm at the reed | 200.0 mm | 36.7 / 37.2 mm |

## Acoustic design

The cylindrical 8 mm D-chanter, played with the unchanged PETG reed and closed fingering, falls in pitch with more blowing pressure on C, D and E. It is stable on F/F# and rises on the upper notes ([playing-report-002](../acoustics/d_chanter/observations.jsonl)), so the low notes cannot be tuned against the burdon D by pressure. This project tests whether a tapered bore changes that behaviour. The reed, reed seat, bag plug and horn are unchanged.

| Preset | Hypothesis | Layout source |
|---|---|---|
| `reverse` | The [bore model](../acoustics/d_chanter/README.md#bore-profile-model-borepy) predicts that a bore wider at the reed lowers the pressure-pitch fall (reed-compliance indicator about 0.9 × the cylinder on C…G) and aligns the upper resonances better | `bore.py design --reed-d 9 --bell-d 7`: bore length and hole positions solved so every note matches the reference chanter's predicted frequency, with hole diameter = reference hole/bore ratio × local bore |
| `widening` | The traditional two-stage idea: narrow at the reed, wide at the bell. The model predicts a stronger fall on the low notes | Reference hole positions and `pipe_len` = 200 mm with the same ratios. The solver cannot tune this taper within the reference length (hole 8 would lie above the bore), so its pitches are expected to deviate, mostly on the upper notes |

The model is **uncalibrated**: the solved `reverse` layout reproduces the reference *prediction*, not measured pitches. Expect a tuning offset of the whole scale and per-note errors until the model is calibrated on measurements.

### What to measure

Use the same reed, bag and burdon for the reference chanter and each printed preset:

1. For every note (C, D, E, F, F#, G, A, B/H, C′, D′; closed fingering), record the tuner frequency in Hz at soft, normal and strong blowing.
2. Record the burdon D at the same three pressures.
3. Optionally, measure the pressure with a manometer in Pa, and the relative airflow: the bag-emptying time from the same fill at normal pressure.
4. Note any squeals, unstable notes, or the pressure where the reed closes.

These readings are appended as observations to the acoustic model and used to calibrate it before the next design iteration.

## Print notes

- The rounded rear exterior and the collar filler have no support-requiring surfaces above the 45-degree overhang limit.
- The horizontal conical bore, the reed seat and the holes need normal hole bridging; the round plugs and barbs keep their overhangs.
- A brim helps the plugs, which touch the bed along a line. The horn needs its own support settings.
- Glue the filler to the back of the collar, flush with the collar shoulder below the bag plug. Keep adhesive out of the reed seat, bore and holes.

## Body and bore

Model coordinates: chanter axis along +z, front towards -y, back (thumb side, bed side) towards +y. z=0 is the bell end of the fingered bore, z=`pipe_len` its reed end.

- **Exterior:** an exact circular front tapering from `outer_bottom_d` = 24 mm at z=0 to `outer_top_d` = 16 mm at z=`pipe_len`. Smooth degree-five rear blends meet the flat back at `back_plane` = 10 mm. The collar flares over `socket_flare_len` to the 30 mm stopper. The exterior does not depend on the bore. At `pipe_len` = 200 mm, the body, horn and collar filler are identical to round-back's minor preset.
- **Bore (`Bores`):** the cone `Bore` from z=0 (`bore_bell_d`) to exactly z=`pipe_len` (`bore_reed_d`); the cylinder `BellBore` (`bore_bell_d`) through the horn plug, overlapping the cone by 0.01 mm; and the Ø18 reed seat `ReedSeat` from z=`pipe_len` up.
- **Holes:** `hole_N_z` is the centre height in mm above the bell end. The diameter is `hole_N_d = hole_N_ratio * local bore diameter`. Each cutter (`Hole0`..`Hole8`) starts on the axis and passes through one wall. Its seam is turned along the chanter axis, so ratio-1 holes, which touch the cone tangentially, still mesh cleanly. Holes are cut after the bores. There are no chimney reliefs; the acoustic model takes chimney lengths from the geometry.
- **Reed socket, bag plug (Ø20, barbs), horn plug (Ø20, barbs) and horn** are the same for every preset.

## Parametric FreeCAD model

[chanter-D-conical-bore.FCStd](chanter-D-conical-bore.FCStd) is saved with the default preset `reverse`. It contains native constrained sketches, Part primitives and booleans driven by expressions on the `Parameters` VarSet.

| Parameters | Purpose |
|---|---|
| `pipe_len`, `outer_bottom_d`, `outer_top_d` | bore/body length (horn-plug shoulder to reed seat) and circular exterior taper |
| `bore_bell_d`, `bore_reed_d`, `preset` | cone bore diameters at z=0 and z=`pipe_len`; name of the applied design.json preset |
| `hole_N_z`, `hole_N_ratio`, `hole_N_angle` | nine holes: height in mm, diameter / local bore diameter, azimuth (0 = front, 180 = back) |
| `hole_N_d` (read-only) | `hole_N_ratio * (bore_bell_d + (bore_reed_d - bore_bell_d) * hole_N_z / pipe_len)` |
| `back_plane` | horizontal-print contact plane |
| `socket_len`, `socket_stopper_d`, `socket_flare_len`, `collar_tip_trim` | reed socket, collar flare and printable filler ends |
| `bag_plug_*`, `horn_plug_*` | plug dimensions and barbs |
| `horn_*` | horn dimensions, bend and twist |
| `display_*`, `print_gap`, `print_angle` | assembly and print layouts |
| Derived (read-only) | `top_z`, `socket_top_z`, `socket_start_z`, `half_width`, `r_bottom`, `r_top`, `socket_h`, `kink_z` |

Hole angles (-20, 0, 0, 180, 0, 0, 0, 0, 180) are set in the build script. `pipe_len`, the bore diameters, `hole_N_z` and `hole_N_ratio` come from the preset.

Document tree:

- `Parameters` (VarSet)
- `Parts`: `Chanter`, `Horn`, `CollarFiller` in model coordinates
- `Assembled`: links to the chanter, fitted filler and horn
- `Print`: `PrintWhole` (the chanter, `chanter-whole`, lying on its back and turned `print_angle` on the bed), `chanter-collar-filler` and `horn`
- `generator (chanter_conical_build.py)`: the embedded build script
- Feature chain: `RoundBell`/`RoundKink`/`RoundStopper` sketches -> `RoundBody` loft -> `ChanterOuter` (plus plugs and barbs) -> `ChanterClipped` (back plane) -> `ChanterBored` (minus `Bores`) -> `ChanterUnlabelled` (minus `Holes`) -> `Chanter` (minus `LabelTool`); `CollarFull` -> `CollarMissing` -> `CollarCrescent` -> `CollarFiller`; horn lofts through circle + non-uniform `Part::Scale` sections.

## Scripts and validation

```bash
./chanter-conical.sh build [reverse|widening] [--force]   # create the FCStd with a design.json preset (default: default_preset)
./chanter-conical.sh export                               # check every preset and write all STLs
./chanter-conical.sh check                                # check the saved document for every preset
```

The scripts run headless through the FreeCAD 1.1 Flatpak. `build` refuses to overwrite an existing document without `--force`. `export` and `check` load the saved document and apply each preset in memory; the document is never saved. Meshes use binary STL, 0.025 mm linear deflection, 2-degree angular deflection and `Relative=False`.

Set `RELEASE_VERSION` in `chanter_conical_build.py` to `MAJOR.MINOR.PATCH`, then rebuild and export to change the release labels. Native text geometry for each preset and the shared label generator are embedded in the model; applying a preset selects its corresponding label.

For every preset, `check` (also run by `export`) fails with a non-zero exit status unless all of the following pass:

- single valid solids; fully constrained rear profiles with printable slopes;
- `Bore` is a `Part::Cone` from z=0 to z=`pipe_len`; bore diameter measured at both cone ends within 0.01 mm;
- each hole's measured diameter within 0.01 mm of `hole_N_ratio` x local bore diameter;
- hole layout: centres at least 8 mm apart; no hole reaching the horn plug (z<0), the reed seat (z>`pipe_len`) or the collar flare; the filler covering no hole;
- per hole, the axis-to-surface distance and the chimney (bore wall to outer surface along the hole axis) are reported;
- minimum wall of 2.5 mm between the bore and the outer surface and the flat back along the pipe;
- overhangs as in round-back;
- the one-piece chanter fits a 250 x 210 x 220 mm bed; the print layout does not intersect;
- the export meshes are closed and manifold (the chanter and horn also free of self-intersections);
- the embedded generator equals `chanter_conical_build.py`.

The horn must be identical across presets; the export fails otherwise.
