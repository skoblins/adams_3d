# bagpipe_socket_D28

[BagPipeSocket](../bagpipe_socket/BagPipeSocket.FCStd) enlarged for a Ø28.1 spigot: a bore of Ø28.4 and an M36 × 2 thread. It takes the [musette_burdon_DGA_8_6mm](../musette_burdon_DGA_8_6mm/README.md), whose twin reed is too wide for the Ø20.4 socket.

The original socket document is the source and is left untouched. [make_variant.py](make_variant.py) opens it read-only and saves the variant, which keeps the same construction and the same thread rules.

## Dimensions

| | Value |
|---|---|
| Bore | Ø28.4 (R14.2 = `r_in` 14 + `eps_loose` 0.2); spigot Ø28.1, radial play 0.15 mm |
| Sleeve | 50 mm long, the same bore depth the spigot expects |
| Thread | M36 × 2 (outer radius `r_out` = `r_in` + 4 = 18), `thread_clearance` 0.2 |
| Flange (base) | Ø65.4, 2 mm thick with a 4° top slope |
| Washer | Ø66 × 2 mm |
| Cap | Ø66 flange, 40.2 mm tall, Ø44.4 wall |

All dimensions follow from the plug radius `r_in` exactly as in the original, and the washer and cap flanges follow the bore (bore radius + 18.8 mm). The spigot gap, the bolt lead-in chamfer and the thread rules are unchanged.

## Thread fit

Scanning the cap axially against the bolt, the flank gap is 0.20 mm when centred, and the thread has 0.46 mm of axial play (2 × 0.2 / cos 30°) before the flanks touch. That is the same fit as the original M28 thread at `thread_clearance` 0.2.

With the musette body seated on the sleeve, the body's underside is 0.66 mm above the top of the cap, and the twin reed passes through the bore with 0.7 mm to spare.

## Parts (`*(Meshed).stl`, each standing on its flat face)

| Part | Size (mm) |
|---|---|
| `socket-base` | Ø65.4 × 50 |
| `socket-washer` | Ø66 × 2 |
| `socket-cap` | Ø66 × 40.2 |

## Scripts

Run each with the FreeCAD Flatpak, for example:

```bash
flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/make_variant.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
```

| Script | Purpose |
|---|---|
| `make_variant.py` | derive `bagpipe_socket_D28.FCStd` from the original |
| `check_variant.py` | bore and thread radii, flange sizes and the cap-to-bolt gap scan |
| `export_variant.py` | write the three STLs (0.025 mm linear, 2° angular deflection) |
