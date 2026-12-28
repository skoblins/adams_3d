# Inward-facing Burdon socket

[BagPipeSocketInward.FCStd](BagPipeSocketInward.FCStd) fits the standard Burdon
socket interface. The rigid sleeve and TPU liner extend into the bag. Two
identical threaded collars clamp the bag wall between washers; the base has no
flange. All parts fit through a Ø58 mm bag opening.

| Interface | Dimension |
|---|---:|
| Base outside diameter | Ø28 mm maximum |
| Base thread | approximately 40 mm long, M28 × 2 |
| Collar and washer outside diameter | Ø58 mm |
| Thread clearance | 0.2 mm |
| Liner seat | Ø24.4 mm |
| Inner liner stop | 2 mm radial lip, Ø20.4 mm opening |
| TPU liner | Ø24.4 mm outside, Ø20 mm free inside, 112.3 mm long |
| TPU mouth seal | Ø24.4 mm outside, Ø20 mm free inside, 1.5 mm long |
| Burdon spigot | Ø20.1 × 50 mm |
| Spigot engagement in liner | 48 mm |

The liner and mouth seal have zero nominal interference with a Ø20.0 mm spigot.
The Ø20.1 mm Burdon spigot gives 0.05 mm nominal radial interference.

## Printing and assembly

- Print one [base](socket-inward-base%20%28Meshed%29.stl) upright, with its
  thread axis vertical and the inner liner stop on the bed, as exported. The
  stop is supported by the bed and has no unsupported overhang. Keep supports
  out of the bore and off the thread.
- Print two [collars](socket-inward-collar%20%28Meshed%29.stl) and two
  [washers](socket-inward-washer%20%28Meshed%29.stl), axes vertical.
- Print one [liner](socket-inward-seal%20%28Meshed%29.stl) upright in TPU at
  5% infill, with its entry bevel at the top. Print one
  [bag gasket](socket-inward-bag-gasket%20%28Meshed%29.stl) and one
  [mouth seal](socket-inward-mouth-seal%20%28Meshed%29.stl) in solid TPU.

Screw the first collar onto the threaded end with its wide face towards the bag
wall. Fit a washer against that face and the bag gasket against the washer.
Place this assembly inside the bag and pass the threaded end through the socket
hole. Fit the other washer and collar from outside, with the collar's wide face
towards its washer, then tighten the collars against the bag wall. Both collars
use the same print; flip the inner one as shown in the model. The illustrated
position corresponds to a nominal 3.52 mm compressed bag wall; adjust the
collars for the actual wall thickness.

Feed the liner into the base from outside, unbeveled end first, past the small
retaining lip, until it reaches the inner stop. Insert the mouth seal behind the
outer retaining lip, above the liner. The TPU parts must flex past the lip;
avoid sharp tools. Insert the Burdon from outside.

Test thread fit, TPU insertion and retention, clamping, insertion force and
airtightness on the printed assembly before use.

## Rebuild and checks

[socket_inward.py](socket_inward.py) derives the variant from
[reference-BagPipeSocket.FCStd](reference-BagPipeSocket.FCStd) without
modifying it. The generator is also embedded in the document. The dimensions
shown in the document are generated snapshots.

```bash
flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/socket_inward.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
SOCKET_INWARD_ACTION=check flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/socket_inward.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
```

The build checks both collar orientations and thread travel, the bag wall,
insertion envelope, bore and seal placement. It exports closed binary STLs with
0.025 mm linear and 2° angular deflection.
