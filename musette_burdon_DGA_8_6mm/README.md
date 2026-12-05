# musette_burdon_DGA_8_6mm

Two-voice musette burdon for the `MusetteSocket` variant in
[BagPipeSocket.FCStd](../bagpipe_socket/BagPipeSocket.FCStd), with a 28.4 mm socket bore and 50 mm sleeve.

| Voice | Bore | Target pitch | Tuning part |
|---|---:|---|---|
| D | 8 mm | D3 (146.83 Hz) | D3 outlet pipe |
| G/A | 6 mm | A3 (220 Hz) or G3 (196.00 Hz) | Interchangeable A3 or G3 outlet pipe |

These are the intended notes. The compact D3 spiral does **not** reach its named pitch in the current
acoustic model; see below.

## Air paths and tuning

The one-piece head is a circular cylinder, 13 mm thick and 65.6 mm in diameter.
The outside wall is nominally 2 mm thick. Its round spigot is 28.1 mm in diameter
and 40 mm long. That leaves 10 mm of the socket's 50 mm sleeve unused while keeping
the same 28.4 mm bore; the diametral clearance is 0.3 mm.
The sealed head shell is retained; the tuning spirals are exposed.
The upper face is engraved **`D G/A`** in 24 pt text, 0.4 mm deep, with at
least 0.8 mm of backing and clearance from both airways and outlet pipes.
The installed G3 spiral can obscure the marking; it is readable with that
pipe removed.

The D channel follows a 1.4-turn expanding spiral inside the head, from a 9.4 mm to
24 mm centreline radius at z = 5.2 mm. A tangent-matched cubic turn continues the
spiral into the vertical D3 port; the coil and its outlet turn together measure about
159.31 mm. The D3 port is shifted 7 mm along the hex-face tangent to keep at least
1.3 mm of wall after the top chamfer. Both channels leave the reed-seat tapers
through constant-diameter swept bends. The D feed turns tangentially into the
spiral, and the G/A feed expands smoothly below its outlet socket. The passages
do not intersect; their closest wall-to-wall separation is about 1.14 mm.

Each outlet accepts a pipe with an 8 mm insertion depth. A collar rests on the body to set that depth. The
tube-to-cavity diametral clearances are 0.4 mm (D: 9.8 mm tube in a 10.2 mm cavity; G/A: 7.8 mm tube in an
8.2 mm cavity). Both outlets are on the head's top face; the D3 outlet sits near the
perimeter and the G/A outlet is near the centre. The D3 insertion plug has a matching
curved side window so the spiral-to-pipe turn remains open when assembled. Align this
window toward the D spiral (toward the middle of the adjacent hex face) before seating
the D3 pipe.

The D3 and G3 pipes are exposed planar spirals, not enclosed in a can. The D3 coil makes one full
turn and G3 makes 1.457 turns. Only the inlet riser and elbow leave the coil plane; the raised G3
inlet places its spiral above D3, so either tuning pipe can be removed from above without first
removing D3. The starting centreline radius is 5.81 mm and the
subsequent radial pitch is 11.6 mm, with a small smooth local relief at the first return to clear
the inlet elbow. The minimum CAD separation of non-neighboring runs is 1.12 mm between their
10 mm outside diameters; the minimum bend centreline radius is 5.55 mm.

Both spirals have **8 mm bores and 1 mm walls**. D3 stays at 8 mm through its fixed pipe; G3
tapers from its unchanged 6 mm plug bore to 8 mm. A3 remains straight, with a 6 mm bore and
1.2 mm wall above its connector. There are no sleeves in the model or print plate.

| Pipe | Spiral centreline | Coil enclosing diameter | Complete pipe print footprint | Fixed path above head | Covered-hole model |
|---|---:|---:|---:|---:|---:|
| D3 | 76.95 mm | 48.12 mm | 37.44 × 41.76 mm | 93.68 mm | 140.80 Hz, 73 cents flat of D3 |
| A3 | straight | — | 10.80 × 10.80 mm | 11.96 mm | 220.00 Hz |
| G3 | 139.53 mm | 58.72 mm | 50.59 × 48.65 mm | 166.45 mm | 196.00 Hz |

The enclosing diameters are conservative circles around the spiral centreline plus tube radius;
the smaller rectangular footprints reflect the incomplete outer turn. Paths include the riser,
inlet transition, bend, winding and short tip, measured from the head's top face, but not the
8 mm insertion plug. The modeled D3 discrepancy is substantial: tightening the coil cannot
remove it, and adding turns would make the model pitch lower. The current model is about 73 cents
flat of D3.

Each pipe has **one 3 mm diameter side hole**, centered 5 mm back along the pipe from its
open distal tip. The hole opens into the bore through one wall only; the connector plug and its
seal are unchanged. Cover the hole with wax and uncover it gradually for physical tuning, keeping
wax out of the bore and the distal tip open. The estimates above assume the hole is completely
sealed and use the actual fixed paths and G3 taper, with no sleeve. The effect and useful range
of an uncovered hole are **not modeled**; do not assume it can correct D3's modeled pitch error.
Check fit, leakage, reed starting and pitch on the printed instrument.

## Twin reed

The printed twin reed has separate chambers, tables, windows, tongues and snap-on ligatures for the two voices.
Both C-clip ligatures have a **16.8 mm opening gap**.
The D tongue is 9 x 38 mm; the G/A tongue is 6.5 x 33 mm. Both nominal tongue thicknesses are 0.6 mm, with
nominal free lengths of 28 mm and 22 mm. Both lay tips have a 1.2 mm gap, using the normalized stroik
quadratic-Bezier table profile scaled to each voice's lay span. The other reed, plug, socket and pipe
geometry is unchanged. Its two nipples enter the open end of the spigot:
the D entry is 10 mm in diameter and the G/A entry is 8 mm. Their bores taper into the 8 mm and 6 mm airways.

At those nominal settings, the model estimates closing pressures of 10.9 cmH2O (D) and 26.5 cmH2O (G/A).
These are geometry-based estimates, not measured starting pressures; raising the air-column pitches does
not establish that the reeds will start or play reliably. Physical reed, pressure and pitch tests are needed.

The frequency estimates apply a -358.3704 cent offset transferred from the single [Burdon](../burdon_D/Burdon.FCStd).
That calibration is not a measurement of this twin-reed instrument.

## Print files

The `*(Meshed).stl` files are binary STL, already in print orientation, meshed at 0.025 mm linear deflection
and 2° angular deflection.

| Part | Orientation / notes |
|---|---|
| `musette-body` | Hexagonal head lying flat, top face down, spigot upright; 53 mm overall height |
| `tuning-pipe-D3` | Spiral flat; plug pointing up; 19.56 mm print height |
| `tuning-pipe-A3` | Distal tip down, plug pointing up; 19.96 mm print height |
| `tuning-pipe-G3` | Spiral flat; plug pointing up; 29.75 mm print height |
| `twin-reed` | Closed end down, nipples up |
| `ligature-D`, `ligature-GA` | Flat; pad toward the tongue |
| `tongue-D-0.6/0.8/0.9/1.0` | Flat; 0.6 mm is nominal |
| `tongue-GA-0.6/0.7/0.8` | Flat; 0.6 mm is nominal |

Print the body and tubes with airtight walls and joints. The D3/G3 spiral walls are 1 mm; the straight
A3 pipe wall is 1.2 mm. The plate sets a 3 mm brim and build-plate-only supports for the fixed pipes;
use removable exterior support as needed and preview the horizontal bores to keep support out of them.
Check the internal crowns and tuning holes for sag or blockage after printing. Print the tongues at 0.1 mm layers with aligned rectilinear infill running
along their length. PETG and a 0.4 mm nozzle are the starting material and nozzle settings.

The body and pipes are one-piece parts and fit the Prusa MK4's 250 x 210 mm bed without joints. The circular
head footprint is 65.6 x 65.6 mm; its broad face is on the bed with the socket spigot upright.

The former `Body.Face40` (G/A, 14.137 mm²) and `Body.Face48` (D, 25.133 mm²) were planar half-caps
exposed by joining oblique cylinders to vertical risers. The swept feeds remove those caps and the
paired riser caps. The D coil entry, both reed-seat joins and the G/A outlet were also checked:
the rebuilt solid has no planar faces inside either passage. The D blind-end support taper and its
small pointed crown (3.2 mm across at the base) remain. The 8 mm and 6 mm bores, plug clearances,
D plug window and socket exterior are unchanged.

Exact CAD sections at print Z = 7.6, 7.8, 8.0, 8.2 and 8.4 mm each contain two separate closed void
loops. At Z = 8.0 mm their areas are 78.54 and 50.27 mm². Sections immediately below and above the
former feed joins (print Z ≈ 13 mm for G/A and 33 mm for D) also show both passages open; at those
stations the section areas remain about 26.57–27.05 mm² and 50.54–51.31 mm², respectively. The
standalone body STL sliced successfully in PrusaSlicer 2.9.6.

All 14 meshes in `rackett.3mf` are closed and manifold. The reed/tongue meshes are updated and
the D-0.6 tongue is added; the other parts and print overrides are retained. The full project still
reports the same D3/G3 toolpath conflict as the original plate in PrusaSlicer 2.9.6. Preview the
plate, resolve that warning and check the internal support paths before printing. The CAD assemblies
have no corresponding solid interference.

## Assembly

1. Lay each tongue on its table over the window, square end against its stop. Place the D tongue against the
   shoulder-side stop and the G/A tongue against the closed-end stop.
2. Snap on each ligature with its pad over the tongue root. Start at 28 mm D free length and 22 mm G/A free
   length.
3. Seal the reed nipples as needed and push the reed into the spigot tip, matching the larger nipple to the
   larger seat.
4. Insert the D3 outlet pipe and either the A3 or G3 outlet pipe until their collars rest on the body.
   Rotate the D3 pipe so its lower side window faces the D spiral channel before seating it. For G3,
   orient the exposed coil as in the alternative FreeCAD assembly so it clears the D3 outlet.
   Use wax on the side holes as described above.
5. Push the spigot 40 mm into the 28.4 mm bore of the `MusetteSocket` until the body sits on the socket. Use its
   matching M36 base, washer and cap; see the [socket variants and print files](../bagpipe_socket/README.md#bagpipesocket-variants).
   The standalone [bagpipe_socket_D28](../bagpipe_socket_D28/README.md) also has the matching interface.

## Model files

[musette_burdon_DGA_8_6mm.FCStd](musette_burdon_DGA_8_6mm.FCStd) contains the D3/A3 assembly, an alternative
D3/G3 assembly, the print layout, the `VarSet`, and the embedded `musette_gen.py` generator. The generator
stores the channel geometry, pitch targets and acoustic calibration; `build(P)` returns the pipe
shapes, hole positions, compact-coil dimensions and covered-hole model estimates.

The embedded [musette generator](musette_gen.py) and
[pitch-build wrapper](pitch_gen.py) regenerate the head engraving using the
shared [pitch-label generator](../burdon_D/pitch_labels.py). From this directory,
with the GUI document closed:

```bash
# Rebuild the head, save the document and export all print-layout STLs
flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/pitch_gen.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"

# Reopen and verify the saved head and exported STLs
flatpak run --env=MUSETTE_ACTION=check --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/pitch_gen.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
```

`MUSETTE_ACTION=export` verifies the saved head and exports the print-layout
meshes. Reload the regenerated head STL in `rackett.3mf` before slicing; the
slicer project is a snapshot.
