# chanter-D-medieval-hex

Sibling of [chanter-D-medieval](../chanter-D-medieval/README.md) with a hexagonal body that prints **lying on its back** without supports, either in two parts or as one piece. The acoustic design is unchanged: bore, reed seat, all nine holes (size, position and chimney length), plug and socket lengths and diameters, split height and the horn are identical to the original, which stays untouched.

The successful PETG reed setup, separate round/hex acoustic geometry and experimental reed-bore model are recorded in the [D-chanter acoustic reference](../acoustics/d_chanter/README.md).

## What changed

| Part | Original | Hex version |
|---|---|---|
| Body and reed-socket flare | round cone | hexagon with flats at the front and the back |
| Joint (tenon / mortise) | round Ø12 pin | pentagonal dovetail ("house" profile), mortise open at the back |
| Holes 0 and 8 | plain holes | a relief so the chimney keeps its original length |
| Plugs, barbs | round | round, clipped by the back plane |
| Horn | | unchanged |

### Hexagon and back plane

The back flat is one plane, `back_plane` = 10 mm from the bore axis (the plug radius), shared by the whole instrument. The taper of the original cone happens only on the front and the sides: the front flat sits at the original wall radius at every height (Ø24 wall at the bell, Ø16 at the reed end, then the socket flare up to Ø30), and the hexagon is regular between the two flats. Two things follow:

- Printed on the back flat the part is level (the axis is parallel to the bed). The lower flanks of the hexagon lean 30° from vertical, so the body needs no support.
- The front chimneys are exactly the original ones. The plugs (r = 10) touch the bed along a line, so the plane is tangent to them, and it clips the horn barbs (r = 10.5) flat.

### Holes

Chimney length is the distance along the hole axis from the bore axis to the outer surface. The hex walls differ from the round ones in three places:

| Hole | Chimney (original → hex) | Handling |
|---|---|---|
| 0 (d, −20°) | 11.67 → 11.67 | a counterbore perpendicular to the hole removes the 0.75 mm the tilted flat would add; its walls lean only 20° |
| 3 (f#, back) | 10.07 → 10.00 | −0.07 mm (0.7 %), left alone |
| 8 (d′, thumb) | 8.20 → 8.20 | a 45° countersink in the back flat removes the extra 1.8 mm; it prints without overhang |

All other holes are on the front flat and match exactly.

### Joint

The lower part carries a tenon of the same length as before (18 mm) and the upper part has the matching mortise, 0.4 mm deeper. The profile is a pentagon: a 7 mm wide flat back in the back plane, 60° lower flanks and a roof of two 45° flanks. It prints lying on the back with no overhang on either part, the lower flanks lock the tenon against leaving through the open back, and the finished joint is flush with the back flat. The bore passes through the tenon with a 1.6 mm wall (the original round tenon had 2 mm: a 45° roof around Ø8 would otherwise come too close to the tapering front). The clearance is 0.15 mm per side; the original round fit was 0.05 mm per side.

### Collar filler

The collar is the flare from the pipe to the reed socket (z ≈ 199–215). Its front flat sits at the wall radius, but its back flat is held at the shared back plane, so the back and sides of the collar are shallower than a full hexagonal cone. The full cone is the regular hexagon centred on the bore axis, with apothem equal to the collar's front radius at each height. `CollarFiller` is that cone minus the body and the bores: a separate solid of about 1686 mm³, 5 mm thick at the back and 2.9 mm at the corners at the stopper, tapering to zero near z = 199. It is glued along its inner faces, which are the body's own faces. Together they form the full hexagonal cone.

It prints lying on its top face (the stopper end, at `socket_top_z`) with the glue faces up. In that position no face is steeper than 45° from vertical.

### Overhangs that remain

Scanning the print layout (`./chanter-hex.sh overhang`, limit 45° from vertical) leaves only what the acoustic design requires or the round plugs bring:

- the round Ø8 bore and the Ø18 reed seat (the top arch is a normal horizontal-hole bridge),
- the round plugs and their barbs.

## Parts (`*(Meshed).stl`, print orientation)

| Part | Print | Size (mm) |
|---|---|---|
| `chanter-bottom` | lying on its back, horn plug towards −X | 147 × 25.4 × 22.0 |
| `chanter-top` | lying on its back, mortise end towards −X | 126 × 28.9 × 25.0 |
| `horn` | socket end down, as before | 89.5 × 68.0 × 119.8 |
| `chanter-collar-filler` | stopper end down, glue faces up | 34.6 × 30.0 × 15.6 |
| `chanter-whole` | the whole chanter as ONE piece (no joint), lying on its back, turned 38° | 213.3 × 172.8 × 25.0 |

For the round plugs a brim helps, as they only touch the bed along a line.

### One-piece print on a Prusa MK4

The whole chanter is 255 mm long (horn plug to bag plug) and 28.9 × 25 mm in section. That is 5 mm more than the 250 mm X travel of the MK4 (bed 250 × 210 × 220 mm), so it is turned about the vertical. It fits at any angle from about 20° to 50°; `chanter-whole` uses `print_angle` = 38°, which gives the largest margin: a 213.3 × 172.8 mm footprint with 37 mm to spare on both axes. At 45° the footprint is 194.5 × 194.5 mm, with 15 mm to spare along Y. The part has no joint, so the tenon and mortise are not needed and its overhangs are the ones listed above (nothing new).

A 255 mm part warps more than two 130 mm halves: use a brim and a clean sheet, and PETG rather than ASA without an enclosure. Both layouts share the same model; `Print` holds the split parts and `PrintWhole` the one-piece version.

## Parametric model

[chanter-D-medieval-hex.FCStd](chanter-D-medieval-hex.FCStd) is built like the original: native Part primitives and booleans (plus a Sketcher profile for the joint), every dimension an expression on the `Parameters` VarSet. All parameters of the original keep their names and values; new ones:

| Group | Parameters |
|---|---|
| Hex | `back_plane` |
| Joint | `joint_back_half`, `joint_flank_angle` (60°), `joint_roof_angle` (45°), `joint_clearance` (0.15 mm per side), `joint_thickness` (3.2, was 4), replacing `joint_d_clearance` |
| Holes | `relief_extra` (counterbore radius added to the hole radius) |
| Display | `print_angle` (rotation of `chanter-whole` on the bed, 38°) |
| Derived | `kink_z`, `r_bottom`, `r_top`, `socket_h`, `socket_top_z`, `joint_r_wall` and the tenon and mortise polygon coordinates |

Which holes get a relief is decided when the document is built; changing hole positions or angles needs a rebuild.

Document tree: `Parts` (`Bottom`, `Top`, `Horn` in model coordinates), `Assembled` (exploded view), `Print` (the split parts and the collar filler in print orientation) and `PrintWhole` (the one-piece chanter in print orientation; both groups are exported to STL), and `generator (chanter_hex_build.py)`.

## Scripts

```bash
./chanter-hex.sh build [minor|major|7mm] [--force]   # create chanter-D-medieval-hex.FCStd
./chanter-hex.sh export                              # write the five "(Meshed).stl" files
./chanter-hex.sh check                               # compare the acoustic dimensions with chanter-D-medieval
./chanter-hex.sh overhang                            # list overhangs of the parts lying on their back
```

All run headless through the FreeCAD Flatpak. The presets (`minor`, `major`, `7mm`) are the original ones and all build.

`check` opens both documents without saving and compares the shared parameters, the bores, 36 bore cross-sections along the instrument, the outer front radius along the instrument, every hole (diameter, position, chimney length), the horn, the joint (gap, walls) and the fit of `chanter-whole` on the MK4 bed. For preset `minor` the result is: every acoustic dimension identical (hole 3 −0.07 mm), `joint_thickness` the only intended parameter difference.
