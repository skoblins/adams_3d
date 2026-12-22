# F archaic seven-hole round-back chanter

Experimental sibling of [F chanter v0.9.0](../chanter-F-archaic-round-back/README.md).
The original chanter is unchanged. With the thumb hole counted as 0, this
variant removes **hole 7**, the lowest playing hole (nominal D), and enlarges
**hole 5**, the F tonic, from 6 to **7 mm** without moving it. Its existing
45-degree inward undercut and bore lead-in follow the larger throat. The other
six playing holes and the **2 mm tuning vent** are unchanged.

The original nominal D fingering is no longer available as a separate hole.
The remaining nominal fingerings, pitch and response need playing tests; this
geometry is not a prediction that the new chanter is in tune.

## Layout

The fingered bore is 223.18 mm long and 8 mm in diameter. Locations are
measured from the bell. Top index 0 is the thumb hole.

| Top index | CAD hole | Nominal note | z (mm) | Diameter (mm) |
|---|---:|---|---:|---:|
| 0 | 7 | D' | 213.01 | 6 |
| 1 | 6 | C' | 194.16 | 6 |
| 2 | 5 | A# | 171.82 | 7 |
| 3 | 4 | G# | 145.65 | 7 |
| 4 | 3 | G | 120.84 | 7 |
| 5 | 2 | F (tonic) | 90.66 | 7 |
| 6 | 1 | E | 61.27 | 8 |
| 7 | 0 | D | removed | removed |

## Printing and assembly

- [Chanter](<chanter-whole (Meshed).stl>): flat back down, rotated 38 degrees.
- [Collar filler](<chanter-collar-filler (Meshed).stl>): stopper face down;
  dry-fit, then glue to the flat back of the collar without blocking the bore.
- [Horn](<horn (Meshed).stl>): socket end down; fit it to the horn plug.

The body and horn dimensions, plugs, print orientation and fitting are the
same as the original. The flat back is labelled `archaic F 7H, v0.0.0`.
The original 2 mm tuning vent near the horn plug remains open.

[F-seven-hole-v0.0.0.3mf](F-seven-hole-v0.0.0.3mf) uses the user's v0.9.0
F project settings, placement and auxiliary volumes with the new chanter mesh.
Reslice it before printing; prior F projects still contain the eight-hole model.

## Model and commands

[chanter-F-archaic-seven-hole-round-back.FCStd](chanter-F-archaic-seven-hole-round-back.FCStd)
retains the original native parameter-driven features. The generator is
embedded in the document and builds from the preserved
[F v0.9.0 reference](reference-F-v0.9.0.FCStd).

```bash
bash chanter-seven-hole.sh build [--force]
bash chanter-seven-hole.sh check
bash chanter-seven-hole.sh export
```

The check measures the tonic throat, checks the former lowest hole is filled,
compares the other hole dimensions and geometry to the reference, checks the
undercut, label, horn, collar and print layout. Export validates solid meshes
and uses binary STL, 0.025 mm linear deflection and 2-degree angular deflection.
