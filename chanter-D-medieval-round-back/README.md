# chanter-D-medieval-round-back

A D chanter with a traditional round front and a flat back for horizontal printing. The circular front and lateral silhouette follow [chanter-D-medieval](../chanter-D-medieval/README.md); the back plane and contact strip follow [chanter-D-medieval-hex](../chanter-D-medieval-hex/README.md). Smooth rear flanks connect the two without extending beyond the round silhouette.

Release `0.1.0` targets a pitch 80 cents lower than the original round-back version. The fingered-bore length and all nine playing-hole centres are scaled by `2^(80/1200)` (`1.04729412282`); their normalized positions, hole diameters, bore diameter and transverse orientation are preserved. A separate 1.0 mm front-facing tuning vent is added 2.5% of the fingered-bore length above the horn plug. It opens directly into the bore and faces upward in the horizontal print orientation.

## Parts

All five binary STL files are already oriented for printing.

| STL | Orientation | Size (mm), default minor preset |
|---|---|---|
| [chanter-whole (Meshed).stl](<chanter-whole (Meshed).stl>) | lying on the flat back, turned 38 degrees on the bed | 220.7 x 178.6 x 25.0 |
| [chanter-bottom (Meshed).stl](<chanter-bottom (Meshed).stl>) | lying on the flat back | 152.4 x 24.0 x 22.0 |
| [chanter-top (Meshed).stl](<chanter-top (Meshed).stl>) | lying on the flat back | 130.1 x 30.0 x 25.0 |
| [chanter-collar-filler (Meshed).stl](<chanter-collar-filler (Meshed).stl>) | stopper face down, glue surfaces up | 30.0 x 14.8 x 16.0 |
| [horn (Meshed).stl](<horn (Meshed).stl>) | socket end down | 89.5 x 68.0 x 119.8 |

Choose **either the whole chanter or the bottom and top pair**, then print the collar filler and horn. The whole chanter fits a 250 x 210 x 220 mm Prusa MK4 bed with 29.3 mm and 31.4 mm footprint margin.

The flat back of the whole chanter and split bottom is recessed with its preset and release, for example `D-flat minor, v0.1.0`. The 0.4 mm-deep lettering leaves the surrounding bed-contact surface intact; the narrow lettering requires short bridges.

The rounded rear exterior and collar filler have no support-requiring surfaces above the 45-degree overhang limit. The horizontal circular bore and reed seat still need normal hole bridging; the round plugs and barbs retain their overhangs. A brim helps the plugs, which touch the bed along a line. The horn needs its own support settings.

## Body and back

Model coordinates are: pipe axis along +z, front towards -y, back towards +y. The fingered pipe starts at z=0; the bag plug ends at z=240 mm in the default preset.

Each body section consists of:

- an exact circular front semicircle, with the original taper/flare radius;
- two smooth degree-five rear curves, tangent to the circular sides;
- the flat back at `back_plane`, normally 10 mm from the bore axis.

The back contact half-width is `(front_radius + back_plane) / (2 * sqrt(3))`. This preserves the hex variant's contact strip while the rear curves stay inside the circular lateral outline. The broad rear sections use a slope margin of 0.98, rather than sitting exactly at the 45-degree print limit.

Front holes open directly through the circular wall. Back holes use the flat wall and the thumb-hole countersink. Hole 3 has a 10.0 mm chimney from the axis; the other chimney lengths match the original round model.

The tuning vent is centered 5.24 mm above the horn-plug shoulder in the default minor preset. Its 1.0 mm diameter through-cut is radial toward the front (-y), reaching from the bore through the wall; after the whole-part print transform it faces the open side rather than the bed.

## Collar filler and assembly

The filler completes the round upper collar and its 30 mm circular rim. It is the circular reference cone minus the body and acoustic voids, with matching glue surfaces. The flat printing support remains behind the narrower lower transition.

The tangent side tips would have zero thickness. `collar_tip_trim=0.25 mm` removes these unprintable feather ends just behind the circular sides. The default assembled surface deviation there is less than 0.008 mm, below the 0.025 mm mesh tolerance.

1. Print the body horizontally and the filler with its stopper face on the bed.
2. Dry-fit the filler on the back of the collar. Its flat end must be flush with the collar shoulder immediately below the bag plug. It starts around z=199 mm, above the thumb hole.
3. Clean the mating surfaces and apply a thin layer of adhesive suitable for the printed material. Keep adhesive away from the reed seat, bore and holes.
4. Hold the filler flush while the adhesive cures. No nominal interference or extra glue clearance is built into the matching surfaces.
5. Fit the horn and reed using their matching interfaces.

## Optional split version

The split version uses a pentagonal dovetail with a 45-degree roof, 60-degree lower flanks, 18 mm tenon, 0.15 mm clearance per side and 0.4 mm extra mortise depth.

`joint_back_half=2.0 mm` (1.5 mm for the 7mm preset) keeps the dovetail within the circular silhouette. In the default preset, the minimum mortise wall is 1.221 mm and the tenon wall around the bore is 1.60 mm. Use the matching top and bottom from this folder; the joint is specific to this sibling.

The one-piece chanter contains no joint and needs no split-part assembly.

## Parametric FreeCAD model

[chanter-D-medieval-round-back.FCStd](chanter-D-medieval-round-back.FCStd) contains native constrained sketches, Part primitives and booleans. Their dimensions are expressions on the `Parameters` VarSet. Change parameters and recompute; no custom Python feature is needed to reopen or update the model.

| Parameters | Purpose |
|---|---|
| `pipe_len`, `pipe_in_d`, `thickness_bottom`, `thickness_top` | proportionally scaled fingered-bore length, bore and circular wall |
| `hole_N_pos`, `hole_N_d`, `hole_N_angle` | nine holes; positions are fractions of pipe length |
| `tuning_hole_pos`, `tuning_hole_d` | tuning vent position as a fraction of pipe length and its 1 mm diameter |
| `back_plane` | horizontal-print contact plane |
| `socket_len`, `socket_stopper_d`, `socket_start_offset`, `collar_tip_trim` | reed socket, collar and printable filler ends |
| `bag_plug_*`, `horn_plug_*` | plug dimensions and barbs |
| `cut_at`, `tenon_len`, `joint_*` | optional split version |
| `horn_*` | horn dimensions, bend and twist |
| `display_*`, `print_gap`, `print_angle` | assembly and print layouts |

The document includes:

- `Parts`: bottom, top, horn and filler in model coordinates;
- `Assembled`: links to the split body, fitted filler and horn;
- `Print`: split parts, horn and filler in print orientation;
- `PrintWhole`: the unsplit chanter in print orientation;
- `generator (chanter_round_back_build.py)`: the embedded build script.
- `generator (chanter_label.py)`: the embedded shared label generator.

The rear profile is fully constrained. Supported presets are `minor` (default), `major` and `7mm`. After changing dimensions, validate the rear slopes, joint walls, collar and bed fit; arbitrary combinations are not guaranteed to remain printable.

## Scripts and validation

```bash
./chanter-round-back.sh build [minor|major|7mm] [--force]
./chanter-round-back.sh export
./chanter-round-back.sh check
./chanter-round-back.sh overhang
```

The scripts run headless through the FreeCAD Flatpak. `build` refuses to overwrite an existing document without `--force`. `export` uses binary STL, 0.025 mm linear deflection, 2-degree angular deflection and `Relative=False`; it rejects non-solid meshes.

Set `RELEASE_VERSION` in `chanter_round_back_build.py` to `MAJOR.MINOR.PATCH`, then rebuild and export to change the release label. `PITCH_LOWERING_CENTS` controls the proportional length scale. The text outlines are generated at build time and stored in the model as native geometry.

`check` validates the saved model without requiring the removed hex reference: release label, exact length factor, all nine absolute hole centres and orientations, tuning-hole diameter and bore connection, constrained profiles, solid parts, print orientation, MK4 fit and embedded generator consistency. It also builds and checks all three presets in memory. `overhang` reports internal arches and plug overhangs and fails if the new curved exterior or filler needs support above the limit.

All three presets retain their normalized hole layouts and apply the same length factor. The default minor preset is additionally compared with its pre-revision absolute hole positions.
