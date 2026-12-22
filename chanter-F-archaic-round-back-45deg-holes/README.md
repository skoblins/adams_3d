# F archaic round-back chanter — 45-degree drilled holes

Sibling of [chanter-F-archaic-round-back](../chanter-F-archaic-round-back/README.md), built from its v0.16.0 CAD without changing the bore, hole positions, hole sizes, tuning vent, horn or collar.

The five playing holes 1–5, numbered from the top (zero-based), are **drilled at 45 degrees inward toward the reed**. The drill axes pass through the original bore-axis hole stations, preserving their design z positions; the exterior openings consequently sit toward the bell from those stations. The F tonic's old radial undercut is removed so its bore is angled like the other four. Holes **0, 6 and 7 remain straight**; the countersink previously applied to hole 0 is removed.

| Top-down hole | Note | CAD hole | Geometry |
|---:|---|---:|---|
| 0 | D' | 7 | Straight; no countersink |
| 1 | C' | 6 | 45-degree bore toward reed |
| 2 | A# | 5 | 45-degree bore toward reed |
| 3 | G# | 4 | 45-degree bore toward reed |
| 4 | G | 3 | 45-degree bore toward reed |
| 5 | F (tonic) | 2 | 45-degree bore toward reed |
| 6 | E | 1 | Straight |
| 7 | D | 0 | Straight |

The tuning hole remains 2.5 mm through both walls. This is a geometry experiment; play-test it against the original before judging the effect on tuning.

## Files and commands

- [chanter-F-archaic-round-back-45deg-holes.FCStd](chanter-F-archaic-round-back-45deg-holes.FCStd): native expression-driven CAD.
- [reference-F-v0.16.0.FCStd](reference-F-v0.16.0.FCStd): preserved input CAD; the generator verifies its SHA-256 fingerprint.
- `chanter-whole (Meshed).stl`, `chanter-collar-filler (Meshed).stl`, and `horn (Meshed).stl`: print-ready binary STLs.

```bash
./chanter-45deg-holes.sh build [--force]
./chanter-45deg-holes.sh check
./chanter-45deg-holes.sh export
```

FreeCAD runs headless through the Flatpak. Build refuses to overwrite an existing CAD file unless `--force` is supplied. Export uses 0.025 mm linear and 2-degree angular mesh deflection.
