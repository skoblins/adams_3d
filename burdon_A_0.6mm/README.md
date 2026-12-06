# Compact round A drone prototype

Paired with the preserved [0.6 mm A reed](../burdon_reed_A_0.6mm/README.md), this drone targets a
**pure fifth (frequency ratio 3:2)** above the hardware-tested
[876.09593 mm D drone](../burdon_D_876mm/README.md).
For a D at 73.416 Hz, the target is 110.124 Hz. The saved projects do not
contain a measured playing frequency; the model uses a relative target,
not a guarantee of absolute A pitch.

## Current design

| Feature | Value |
|---|---:|
| Reed-seat face to outlet centreline length | **400.440374 mm** |
| Main bore, linear diameter taper (90% profile) | **6.915636 -> 7.684040 mm** |
| Spiral layout | Two folded turns |
| Disc diameter / thickness | **65.220 / 19.126 mm** |
| Total print height | **69.126 mm** |
| Minimum validated inter-channel wall | **1.4324 mm** |
| Reed seat | 10 mm diameter x 15 mm deep |
| Seat transition | 45-degree cone, 1.542182 mm long |
| Standard bag-socket spigot | 20.1 mm diameter x 50 mm insertion |

The main taper begins after the reed seat and its transition and continues
through the bends to the outlet. Its inlet diameter is **90%** of the outlet
diameter; this gentle widening keeps the pitch steady as blowing pressure
rises. The unchanged reed's occupied tail retains
its 8 mm bore; it is not scaled down to the A channel diameter.

The two-turn arrangement has a smaller disc than the feasible one-turn
arrangement. Three or more turns require a larger minimum radius in the shared
folded-layout family. The disc is sized by the airway, not enlarged to the D
disc's 101.2 mm diameter.

The bed face has automatically generated **24 pt DejaVu Sans Condensed Bold**
labels (about 6.2 mm capital height), **0.4 mm deep**, readable from below:

```
L: 400mm
d: 6.92 ->
7.68 mm
```

`L` is the full centreline length; `d` describes the main bore profile.
Displayed dimensions are rounded for readability; the geometry retains the
precision shown in the table. Labels preserve at least 0.8 mm to the airway;
the current placement has **1.011 mm** clearance, without floor thickening.
The upper disc face is also engraved **`A`**, upright, in 24 pt text
0.4 mm deep, with at least 0.8 mm of backing.

## Pressure and airflow design rationale

The A reed preserves the **actual saved D geometry and setup**:
0.6 x 8 x 38 mm tongue, **24 mm actual vibrating span**, plug face
**12.5 mm beyond the table end**, and approximately **1.146 mm actual tip
opening**. Nominal reference parameters (`free_len_nom=26 mm` and a 1.3 mm
lay gap at the table's endpoint) are not substituted for these actual positions.

The generator jointly solves:

1. A **3:2 fundamental frequency ratio**, including reed compliance, chamber,
   plug cavity, occupied tail, conical seat transition, tapered bore and outlet
   end correction.
2. Equal **steady laminar channel resistance proxy**, proportional to
   `integral(ds / diameter^4)`, including the tail and transition.

The reed itself is unchanged, preserving its opening and static stiffness.
Its cantilever closing-pressure proxy is **19.274 cmH2O** for this actual
setup, equal for the D and A pair. This is **not measured operating pressure**.

Verification gives a frequency ratio of 1.500000 and resistance ratio of
1.000000. Model refinement from 1,024 to 4,096 main-bore segments changes the
ratio by less than 0.0001 cent. The uncalibrated model coordinates are
89.171 Hz for D and 133.756 Hz for A; they are not claimed hardware pitches.
The D reed's empirical absolute pitch offset is not applied to promise A tuning.

**Equal actual airflow and playing pressure remain hardware-test goals.**
The acoustic model is linear and lossless; the resistance estimate is steady
and laminar. Neither models self-oscillating mean flow, turbulence, all bend
losses, onset pressure or choking. The A frequency is closer to the reed's
205.822 Hz resonance, so dynamic reed behaviour differs despite equal static
closing-pressure proxies.

## Files and regeneration

- [Burdon.FCStd](Burdon.FCStd): body, parameters, hidden spine, print mesh,
  reference snapshots and embedded generators.
- [burdon_gen.py](burdon_gen.py): geometry, label placement, saving and export.
- [acoustics.py](acoustics.py): relative pitch/resistance solve and checks.
- [test_acoustics.py](test_acoustics.py): focused solver regressions.
- [pitch_labels.py](../burdon_D/pitch_labels.py): shared, embedded pitch engraving.
- `burdon (Meshed).stl`: binary, print-ready STL (git-ignored).

The A document embeds its D geometry/reed source and parameter snapshots.
Existing A builds use those snapshots, so later D experiments do not silently
change this prototype. Geometry parameters in `VarSet` are read-only generated
values. Build updates the A wrapper and acoustic source from their local files.
The independently saved A reed retains its matching drone snapshot; when
changing the A design, keep both projects' reference and drone snapshots
consistent before regenerating the pair.

Save and close the document in the GUI before headless regeneration.
From this directory:

```bash
# Solve, build, validate, export and save the A drone
flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/burdon_gen.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"

# Validate persisted geometry, sources, acoustic targets and STL; do not save
flatpak run --env=FOLDED_ACTION=check --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/burdon_gen.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"

# Focused acoustic regressions
flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/test_acoustics.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
```

`FOLDED_ACTION=export` validates the saved solid and exports its STL/mesh.
Geometry checks cover round monotonic bore sections, centreline length, open
ports, walls, label depth/clearance and the actual inserted spigot diameter.
Acoustic checks require pitch agreement/refinement within 0.1 cent and the
resistance proxy within 0.1%.

## Printing, assembly and hardware comparison

Print the rigid body **disc-down, spigot-up**, airtight in PETG, using the same
profile as the reference D hardware. Mesh settings are **0.025 mm linear /
2-degree angular deflection**, `Relative=False`; the binary STL is on Z=0.
Preview internal crowns and bends for bridging; keep supports out of the airway.

Fit the A reed into the 10 mm seat with the usual sealing wrap and fit the
20.1 mm spigot in the standard bag socket. Only the spigot and reed pass through
the bag/socket opening, not the 65.22 mm exterior disc.

Compare against the 876.09593 mm D:

1. Use the same temperature, airtight print profile, tongue material/print
   orientation and saved reed setup.
2. At low, normal and high shared pressures, measure both pitches and their
   ratio, starting behaviour, drift and choking.
3. Measure mean airflow at equal pressures if a flow meter is available.
4. Adjust A channel length for pitch using measured evidence. Use the plug
   for hardware fine tuning; moving the ligature also changes pressure behaviour.
   Revise bore/opening/reed parameters only with measured evidence.

No pressure/airflow percentage claim is established until this comparison.
