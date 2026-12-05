# A drone reed - 0.6 mm

Dedicated reed for the preserved [compact round A drone](../burdon_A_0.6mm/README.md), targeting
a pure fifth above the [876.09593 mm D drone](../burdon_D_876mm/README.md).
Its body, plug, ligature, tongue and assembled placements match the actual
saved [D reed](../burdon_reed_D/burdon_reed_D.FCStd).

## Geometry and saved setup

- PETG tongue: **0.6 mm thick, 8 mm wide, 38 mm long**.
- Actual vibrating span: **24 mm**, measured from the saved ligature's far
  edge to the tongue tip.
- Ligature: its far edge is **14 mm from the tongue's square root**; its
  near edge is 8 mm from the root. The C-clip opening gap is **11.8 mm**.
- Plug face: **12.5 mm beyond the table end**, equivalent to a **7 mm head
  gap / 3.5 turns out from fully in** on the M16x2 thread.
- Actual tongue-tip lay opening: approximately **1.146 mm**. The nominal
  1.3 mm gap describes the table endpoint, beyond the 38 mm tongue tip.
- Tail: **8 mm bore, 9.7 mm outside diameter, 15 mm long**, fits the A
  drone's 10 mm seat with its usual sealing wrap.
- Chamber: 10 mm diameter; stadium window: 4 mm wide x 18 mm axial extent.
- Minimum table wall: **0.5 mm**. Largest insertion diameter: **19.2 mm**,
  below the standard socket's 20.4 mm bore.

The stored nominal `free_len_nom` is distinct from `ActualFreeLength`;
the acoustic calculation uses the latter. `PlugFaceDistance` and
`ActualTongueTipGap` record the other saved geometric setup measurements.

Keeping the D geometry preserves the same opening and static stiffness.
The cantilever model gives the same **19.274 cmH2O closing-pressure proxy**
for the D and A pair at these settings; it does not predict equal measured
operating pressure or airflow. The A drone's narrower, shorter channel matches
the D channel's steady laminar resistance proxy. See the
[model limitations and hardware comparison](../burdon_A/README.md).

## Print parts and orientation

All STL names end in ` (Meshed).stl`; files are binary and already oriented:

| Part | Orientation / print height |
|---|---|
| `reed-body-A` | Plug/thread end down, tail up / 88.5 mm |
| `tuning-plug-A` | Head down / 24 mm |
| `ligature-A` | Flat / 6 mm |
| `tongue-A-0.6` | Flat / 0.6 mm |

Print in PETG. For the tongue use a 0.4 mm nozzle and 0.1 mm layers, with
aligned rectilinear top/bottom lines running along the tongue's length.
Keep print settings consistent with the tested D reed.

The document has an `Assembled` group and a non-overlapping `Print` mesh layout.
Meshing uses 0.025 mm linear / 2-degree angular deflection, `Relative=False`.

## Assembly and tuning

1. Butt the tongue's square root against the shoulder step and lay it over
   the window.
2. Fit the ligature with its far edge 14 mm from the root (24 mm free span).
3. Seal the plug thread with PTFE tape, screw fully in, then back out
   **3.5 turns** for the saved reference position.
4. Seal the 9.7 mm tail with the usual wrap and seat it in the A drone's
   10 mm x 15 mm reed seat.
5. Tune under the same pressure as the reference D. Plug in raises pitch;
   plug out lowers it. Ligature changes also affect stiffness/pressure response.

The model predicts a plug-only pitch range of about +50 / -36 cents around
the saved A setting, not a calibrated hardware tuning range.

## Sources and regeneration

- [burdon_reed_A.FCStd](burdon_reed_A.FCStd): reed, assembled/print layouts,
  parameter and geometry snapshots, embedded generator.
- [reed_gen.py](reed_gen.py): regenerates the reed and four print STLs.

`GeometryGenerator` embeds the D geometric helpers. `ReferenceLigature`
preserves the exact saved clamp solid; it is hidden and reused on builds.
`Reference`, `DroneParameters` and `AcousticGenerator` keep the independent
matching A/D design snapshots. Builds do not run the D generator's cylindrical
D2 tuning table or infer A pitch from its empirical absolute offset.

Save and close the document in the GUI before a headless build. From this folder:

```bash
# Regenerate, validate, export and save the A reed
flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/reed_gen.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"

# Rebuild in memory and validate persisted parts and STL reloads; do not save
flatpak run --env=REED_ACTION=check --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/reed_gen.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
```

`REED_ACTION=export` validates and refreshes the print meshes/STLs.
Checks cover valid connected solids, thread-generation volume checks, table
wall, tail/socket fit, actual saved placements, the paired acoustic targets and
closed binary STL reload. Both D drone versions and the D reed remain separate.
