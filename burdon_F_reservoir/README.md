# F Burdon inline reservoir

A removable reservoir for the [F Burdon](../burdon_F/README.md) with its
[F reed](../burdon_reed_F/README.md). It plugs into the
[standard BagPipeSocket](../bagpipe_socket/README.md); the unchanged drone and
reed plug into its other end. It does not fit the D28 musette socket.

```text
Bag → standard socket → [optional orifice] → Ø27 chamber around the F reed
                                                       ↑
                                         unchanged drone in TPU-lined socket
```

| Feature | Dimension |
|---|---:|
| Bag-side plug | Ø20.1 × 50 mm |
| Drone-side socket | Ø24.4 × 50 mm liner seat, Ø20.0 mm free liner ID |
| Inlet | Ø10 mm open; optional Ø3, Ø4, Ø5 or Ø6 mm orifice |
| Chamber | Ø27 mm; about 31 mL below the spigot with the reed fitted |
| Clearance beyond the reed's farthest tuning position | 2.9 mm before the inlet taper |
| Body | Ø32 mm maximum, 173 mm total height |
| Added instrument height above the bag socket | 123 mm |

The upper TPU liner seats against a rigid stop. Both ends use the standard
socket's nominal fit, giving 0.05 mm radial squeeze on the F drone's Ø20.1 mm
spigot. The chamber surrounds the reed without touching the tongue, ligature
or tuning plug. Headless checks use the saved drone, reed and standard socket
geometry and include both ends of tuning travel.

## Airflow adjustment

The bag-side plug has a retaining groove for one snap-in TPU orifice. The
insert's flange stops it from sliding into the reservoir and gives you
something to grip. To swap sizes, pull the reservoir out of the bag socket,
pull the insert by its flange, and press the next one in until its flange
sits flush against the plug end. The drone and reed can stay fitted.

Start with **Ø6 mm**. At the bag pressure needed for the melody pipe, test
drone starting and sustain. Step down only if needed. If the drone is slow
to start or cuts out, try a larger hole or run with the Ø10 mm inlet open.
Retune at the chosen setting. The pressure drop depends on airflow; these
inserts are fixed restrictions, not a constant-pressure regulator.

## Print and fit

- [Body STL](f-reservoir-body%20%28Meshed%29.stl): print upright on its
  bag-plug end in airtight PETG. The inlet and liner seat are vertical,
  and the widening exterior is 45 degrees. Use a brim for the tall print
  and keep supports out of the airway. Use this grooved body for the
  snap-in inserts.
- [Liner STL](f-reservoir-liner%20%28Meshed%29.stl): print upright in flexible
  TPU at 5% infill, with the entry bevel up. Press it into the upper socket
  until it seats against the stop.
- Orifice STLs: [Ø3 mm](f-reservoir-orifice-3mm%20%28Meshed%29.stl),
  [Ø4 mm](f-reservoir-orifice-4mm%20%28Meshed%29.stl),
  [Ø5 mm](f-reservoir-orifice-5mm%20%28Meshed%29.stl),
  [Ø6 mm](f-reservoir-orifice-6mm%20%28Meshed%29.stl). Print flange-down in
  solid flexible TPU (95A is a starting point), with no supports. Keep the
  holes clear and mark the sizes on the flange or use different colours.
- Dry-fit the adapter and the reed-equipped drone before pressurizing the
  bag. Check both seals and verify that the taller assembly does not rock
  in the stock. Tug the insert before putting the reservoir in the bag
  socket; do not use it if it seats loosely or pulls out without resistance.
  Support the drone during initial playing tests.

## FreeCAD

[BurdonFReservoir.FCStd](BurdonFReservoir.FCStd) contains the body, liner,
four optional inserts, hidden print meshes and fit references, a dimension
snapshot and the embedded [generator](reservoir.py). Show only one insert
at a time in the assembly. From this directory:

```bash
flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/reservoir.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
flatpak run --env=RESERVOIR_ACTION=check --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/reservoir.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
```

Build regenerates the accessory and its binary STLs (0.025 mm linear,
2-degree angular deflection); it does not save changes to the source models.
Check validates the saved accessory and all six STLs without saving.
