# Draining helical F drone

This vertically hanging musette drone uses the existing
[0.45 mm F reed](../burdon_reed_F/README.md). Mount the spigot **above** the
body, with the outlet at the bottom. The centreline and the lowest point of
each sampled airway cross-section descend toward the outlet.

| Feature | Value |
|---|---:|
| Reed-seat face to outlet, centreline | 859.549701 mm |
| Main bore, linear taper | 7.402813 to 10.015571 mm |
| Taper, difference / mean diameter | 30% |
| Body diameter x height | 81.831 x 80 mm |
| Overall height with spigot | 130 mm |
| Rounded circumferential grooves | 3, 10 mm wide x 1.5 mm deep |
| Groove centres above bottom | 20, 40 and 60 mm |
| Groove maximum overhang from vertical | 33.4 degrees |
| Minimum groove-to-airway clearance | 6.682 mm |
| Coil pitch | 15.362 mm |
| Measured minimum between non-adjacent airway sweeps | 1.708 mm |
| Reed seat | 10 mm diameter x 15 mm deep |
| Spigot | 20.1 mm diameter x 50 mm insertion |

The bore and length match the [folded F drone](../burdon_F/README.md).
The comparative acoustic model therefore gives the same pitch and resistance
proxies, but it does not model bend losses, pressure dependence or the change
in coil geometry. Playing pitch, resistance and water drainage need hardware
tests. Surface tension and print roughness can retain droplets even on a
descending airway.

The FreeCAD file embeds the F reference and acoustic snapshots. Their playing
observations describe the **folded** drone, not this untested helical body.
The underside has 24 pt identification text, engraved 0.4 mm deep, and the top
has an engraved `F`.

## Printing and regeneration

Print `burdon (Meshed).stl` with the bottom on the bed and the spigot up,
in airtight material. The internal bore has unsupported curved roofs; inspect
the slicer and test that the channel is clear and airtight. Keep supports out
of the airway. The binary STL uses 0.025 mm linear and 2 degree angular mesh
deflection.

From the repository root, rebuild or check the saved model and STL with
FreeCAD 1.1:

```bash
bash burdon_F_draining/burdon.sh build
bash burdon_F_draining/burdon.sh check
```

The [generator](burdon_gen.py) uses the document's VarSet and embedded
reference sources; its body height, coil radius, wall and feed drop are defined
in the script, as are the groove dimensions and positions. It checks the airway
length, sampled drainage floor, inter-coil and groove clearances, groove profile
and overhang, obstruction, label clearance, solid, and closed binary mesh.
Reload the STL in the slicer after rebuilding.
