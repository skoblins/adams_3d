# chanter-D-medieval

Printed medieval bagpipe chanter in D: a conical, fingered pipe with nine holes, a reed socket and a plug into the bag stock at the top, and a bent, twisted oval horn at the bottom. FreeCAD port of [stroik/pipe.scad](../stroik/pipe.scad) (with [libraries/reed/pipe.scad](../libraries/reed/pipe.scad)), parametrised the same way.

The successful PETG reed setup, saved acoustic geometry and experimental reed-bore model are recorded in the [D-chanter acoustic reference](../acoustics/d_chanter/README.md).

## Parts (`*(Meshed).stl`, already in print orientation)

| Part | Print | Notes |
|---|---|---|
| `chanter-bottom` | horn plug down | holes 0–4; Ø12 × 18 mm tenon on top |
| `chanter-top` | mortise end down | holes 5–8, reed socket (Ø18 seat) and bag plug |
| `horn` | socket end down | push-fits over the barbed horn plug |

The pipe is split at 57 % of its length. The upper part's mortise is 0.1 mm wider and 0.4 mm deeper than the tenon.

The lower part has an engraved release label on its curved rear, for example `D-round minor, v0.0.0`. This vertically printed chanter has no flat back. The label is clear of the joint and acoustic openings.

## Holes (preset `minor`)

Holes are numbered from the bell end. Front holes face −y, and azimuth 180° is the back (thumb side).

| # | Note | Position (× pipe_len) | z (mm) | Ø (mm) | Azimuth |
|---|---|---|---|---|---|
| 0 | d | 0.082 | 16.4 | 8 | −20° (little-finger offset) |
| 1 | e | 0.273 | 54.6 | 8 | 0° |
| 2 | f | 0.400 | 80.0 | 6 | 0° |
| 3 | f# | 0.483 | 96.6 | 6 | 180° |
| 4 | g | 0.540 | 108.0 | 7 | 0° |
| 5 | a | 0.690 | 138.0 | 7 | 0° |
| 6 | bb | 0.786 | 157.2 | 6 | 0° |
| 7 | c | 0.878 | 175.6 | 6 | 0° |
| 8 | d' | 0.951 | 190.2 | 6 | 180° (thumb) |

Hole positions are fractions of `pipe_len`, so the holes stay in proportion when the length changes.

## Parametric model

[chanter-D-medieval.FCStd](chanter-D-medieval.FCStd) is built only from native Part primitives and booleans. Every dimension is an expression on the `Parameters` VarSet, so you can change a value, press Recompute, and the whole instrument updates. Using the model needs no macro.

| Group | Parameters |
|---|---|
| Pipe | `pipe_len`, `pipe_in_d`, `thickness_bottom`, `thickness_top` |
| Holes | `hole_N_pos`, `hole_N_d`, `hole_N_angle` for N = 0…8 |
| Reed socket | `socket_len`, `socket_stopper_d`, `socket_start_offset` (taper start above the hole 8 centre) |
| Bag plug | `bag_plug_len`, `bag_plug_in_d` (also the reed seat), `bag_plug_out_d`, `bag_plug_barb` |
| Horn plug | `horn_plug_len`, `horn_plug_out_d`, `horn_plug_barb` (6 barbs, top Ø = out_d × barb) |
| Joint | `cut_at`, `tenon_len`, `joint_thickness` (tenon Ø = `pipe_in_d` + this), `joint_len_clearance`, `joint_d_clearance` |
| Horn | `horn_len`, `horn_bend`, `horn_twist`, `horn_grow`, `horn_ovality`, `horn_in_ratio`, `horn_fit_clearance` |
| Display | `display_top_lift`, `display_horn_z`, `display_horn_yaw`, `print_gap` |
| Derived (read-only) | `bottom_d`, `cut_z`, `socket_start_z`, `top_z` |

Document tree:

- `Parts`: `Bottom`, `Top` and `Horn` in model coordinates. The chanter axis is +z, z = 0 is the bell end of the bore, and z = `pipe_len` is where the reed socket starts. The full chanter is a single solid that `Bottom` keeps below the cut plus the tenon, and `Top` takes everything else.
- `Assembled`: links showing the exploded instrument (visible by default).
- `Print`: links in print orientation; these are what gets exported.
- `generator (chanter_build.py)`: the script that built the document.
- `generator (chanter_label.py)`: the shared label generator; the resulting text outlines and cut are native geometry.

The horn is lofted through 17 oval sections per surface. Each section is a circle stretched by a non-uniform `Part::Scale` into a B-spline ellipse, then bent (`horn_bend`) and twisted (`horn_twist`) along the horn.

## Presets

The build script can initialise the parameters from the variant files of the original project:

| Preset | Source | Differences |
|---|---|---|
| `minor` (default) | `variants-pipe-minor.scad` | hole 6 = bb |
| `major` | `variants-pipe-major.scad` | holes 2, 6, 8 at 0.401, 0.81 (b), 0.955 |
| `7mm` | `variants-pipe-7mm.scad` | Ø7 bore, 198 mm, smaller plugs and holes |

## Scripts

```bash
./chanter.sh build [minor|major|7mm] [--force]   # create chanter-D-medieval.FCStd (--force replaces it)
./chanter.sh export                              # write the three "(Meshed).stl" files
```

Both run headless through the FreeCAD Flatpak. In the FreeCAD GUI, run [chanter_export.py](chanter_export.py) as a macro to export the open document, including unsaved parameter edits. The export uses binary STL with a 0.025 mm linear and 2° angular deflection.

For a release, set `RELEASE_VERSION` in `chanter_build.py` to `MAJOR.MINOR.PATCH`, rebuild and export. The text is generated at build time; changing the version requires a rebuild. The OpenSCAD source uses the three integers in `release_version` and labels the active preset as well.
