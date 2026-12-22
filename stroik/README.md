# Chanter reed snap ligature

The standard `MainPart` and `Chanter reed - 30% less airflow` in
[stroik.FCStd](stroik.FCStd) share the same root and tongue dimensions, so
both use [one PETG snap ligature](<chanter-ligature-PETG (Meshed).stl>).
The [smaller chanter reed](../small-chanter-reed/README.md) has its own clip.
These clips are not for the older reed models in this folder.

Print the clip flat in PETG, with its 5 mm axis vertical, using a 0.4 mm
nozzle and 0.2 mm layers. Use a brim if needed and remove it from the opening
and pad. No supports are needed.

Place the tongue on the reed's flat face with its thick end toward the plug.
Snap the clip on sideways, with its opening opposite the tongue and its tapered
pad pressing the tongue. Start at z=23–28 mm from the tongue tip, just before
the plug and beyond the air window. The clip has a 7.8 mm opening for the
9.6 mm barrel, 0.1 mm radial clearance, 0.1 mm nominal tongue preload and
12.8 mm outside diameter.

The small reed's clip has been reported to work well; this larger size still
needs physical testing. PETG stiffness and print tolerances affect grip:
test gently, do not force the clip or crush the tongue, and check its clearance
in the assembled instrument. Clip position affects reed response and tuning.

## Regeneration

The `PETG chanter reed snap ligature` solid is generated, not automatically
recomputed. Its dimensions are in the `PETG ligature` group of `VarSet`.
After changing reed geometry, recompute it first. To update the clip, activate
`stroik.FCStd` in the FreeCAD GUI and run
[chanter-ligature.FCMacro](chanter-ligature.FCMacro).
The macro saves the document and exports the STL. Use the GUI for builds:
headless FreeCAD cannot preserve the document's existing GUI metadata.
Then check the saved model and mesh:

```bash
bash stroik/chanter-ligature.sh check
```

The generator reuses the [small reed clip geometry](../small-chanter-reed/small_reed.py),
preserves the existing reed solids and exports a closed binary STL. It checks
both current reed bodies, their shared dimensions and window clearances, the
tongue preload, and the saved mesh. If the two reeds are edited to have
different root dimensions, generation stops rather than assuming one clip
fits both.

## Breath vent

[breath_vent.scad](breath_vent.scad) renders the standalone vent for the old
15 mm pipe. It uses the 60 mm breath-pipe length from the minor pipe preset;
the old mouth-pipe adapter is not included in this model.
