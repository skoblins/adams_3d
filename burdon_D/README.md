# Burdon drones

[Burdon.FCStd](Burdon.FCStd) contains two single-voice D2 drone layouts: the compact folded Burdon and a straight, shoulder-resting hexagonal pipe. Both use the document's **`VarSet`** for the acoustic channel length, bore, reed seat and bag-socket interface. The matching reed is [burdon_reed_D](../burdon_reed_D/README.md).

## Shared dimensions

| Parameter in `VarSet` | Value | Meaning |
|---|---:|---|
| `channel_len` | 768.4 mm | Folded centreline length; straight pipe's nominal reed-seat-face to outlet distance |
| `bore_d` | 8 mm | Main round bore |
| `reed_seat_d` / `reed_seat_depth` | 10 / 15 mm | Reed seat, followed by a 45-degree transition to the bore |
| `socket_bore_r` | 10.2 mm | Matches the original [BagPipeSocket](../bagpipe_socket/BagPipeSocket.FCStd), not the enlarged D28 socket |
| `fit_clearance` | 0.15 mm | Radial socket clearance: plug diameter is 20.1 mm |
| `spigot_len` | 50 mm | Plug insertion into the bag socket |

These are geometric/acoustic starting parameters, not a guarantee of matching playing pitch. The calibrated folded-Burdon estimate is described with the reed. The straight layout has different bends, an outlet and a wider tuning-slide gap; it needs a physical airtightness and playing test.

## Straight pipe

The bag socket and reed are at the lower end; the open outlet points upwards. The hexagonal body is **24 mm across flats** and can rest against the player's shoulder. A round telescoping joint separates the pipe into two transport assemblies:

| Assembly | Transport length | Contents |
|---|---:|---|
| Lower | 444.2 mm | Socket plug, TPU-sealed body sections, male tuning tube |
| Upper | 374.2 mm | TPU-sealed body sections, female tuning socket |

Neither assembly exceeds 600 mm. At the nominal 20 mm shoulder separation the complete pipe is 768.4 mm long, excluding the reed. The male tube extends 70 mm beyond the lower body's shoulder; engagement is 50 mm nominally and at least 30 mm over the **0–40 mm working pull**. It can be pulled completely apart for transport.

The tuning tube has an 8 mm bore and 12 mm outside diameter. Two 35 mm TPU sections, fitted end-to-end, line the full 70 mm depth of the upper receiving bore. Their free ID is Ø11.7 mm, giving 0.15 mm radial squeeze on the Ø12 mm tube; the body bore is enlarged to Ø16.3 mm for the liners. Each section has a 45-degree internal entry bevel, 1 mm axially and radially, only on the plug-entry end. This replaces PTFE/hemp wrapping at the tuning slide. Insertion torque, airtightness and resistance to slipping must be physically tested. There is no retaining stop: do not exceed the 40 mm working pull while playing.

### Whole pipe sections and joint rails

Each body consists of two whole-tube print sections. Their transverse joint has a 20 mm staggered overlap: one side extends beyond the other, retaining the mating rails and grooves. A full-length TPU-lined connector seals each joint without glue. There is no longitudinal glue seam.

- The overlapping joint carries **two male hexagonal rails**, 2.4 mm across flats, and matching recessed channels, 2.6 mm across flats. Their centers were moved outward from ±9 mm to ±10.9 mm to clear the enlarged seal pockets; rail profile and fit are unchanged.
- The clearance is **0.2 mm total across flats**, or **0.1 mm normal to each mating face**.
- The rails align the section ends but are not part of the airtight seal or the detachable tuning joint. The longitudinal body seams are assembled without glue.
- The round plug and tuning tube are each printed in one piece, upright. Their Ø12 mm stems enter 20 mm into the lower body. Separate TPU liners span each full socket depth; the body bores are Ø16.2 mm and the free liner IDs are Ø11.7 mm.

### Round seam-sealing connectors

Each body assembly contains one **full-round Ø12 mm outside / Ø8 mm inside × 60 mm long connector**. Two 30 mm TPU sections, fitted end-to-end, line the connector's full 60 mm pocket, which is enlarged from Ø12.2 to Ø16.2 mm. Their free ID is Ø11.7 mm, providing 0.15 mm radial squeeze on the connector. The connector extends at least **20 mm beyond each staggered seam** and bridges small end-face gaps without narrowing the acoustic bore or changing the assembled length.

The two connectors and their four matching liner sections print upright. `connector_depth` sets the connector overlap beyond each seam; its length is `seam_stagger + 2 * connector_depth`. The liners seal around the connector; the 2.4 mm rails remain for alignment and are not lined. Each additional staggered seam pair generated for a longer pipe receives its own connector and two liner sections.

The two connector-liner sections replace adhesive at the transverse body seams. Press them into the pocket end-to-end, then fit the connector into their Ø11.7 mm free ID. No glue is used at the section joints. The Ø8 mm acoustic bore remains unchanged.

The liners require the enlarged-pocket body sections; they do not fit the original Ø12.2 mm pockets. Use the matching whole-section STLs and reload them in any existing slicer project.

The whole tube sections print **outer hexagonal flat down**, with the projecting joint half resting on the bed. The two mating sections use opposite flats, as supplied in the print layouts. External flanks and joint rails need no supports; the internal round bore and sleeve-pocket crowns require small bridges. The round plug prints **reed-seat end down, narrow stem up**, 70 mm tall; the tuning tube prints **on either annular end**, 90 mm tall. Their bores are vertical, and the reed-seat transition slopes at 45 degrees. No steep exterior overhangs remain in the supplied print layouts.

### Print parts and plates

The document has two independent MK4 layouts, `StraightPrintLower` and `StraightPrintUpper`, with **eight lower parts and eight upper parts**. Toggle one layout at a time; the two plate layouts occupy the same XY space. Whole body sections lie flat; inserts and seals stand upright. Every part contacts the bed, with at least 4 mm plate-edge clearance on a 250 × 210 mm bed. STL coordinates preserve the plate positions.

| Plate | STL names, all suffixed ` (Meshed).stl` |
|---|---|
| Lower | `straight-lower-section-1`, `straight-lower-section-2`, `straight-plug`, `straight-lower-connector-1`, `straight-lower-plug-seal`, `straight-lower-tenon-seal`, `straight-lower-connector-1-seal-1`, `straight-lower-connector-1-seal-2` |
| Upper | `straight-upper-section-1`, `straight-upper-section-2`, `straight-tenon`, `straight-upper-connector-1`, `straight-upper-slide-seal-1`, `straight-upper-slide-seal-2`, `straight-upper-connector-1-seal-1`, `straight-upper-connector-1-seal-2` |

Print the rigid parts in PETG and the eight Burdon seal sections in flexible TPU with **5% infill**. The two 20 mm stem liners remain whole; the 60 mm connector liners print as two 30 mm sections each, and the 70 mm tuning liner as two 35 mm sections. All liners have a 45-degree internal entry bevel, 1 mm axially and radially, on the plug-entry end only. Fit the paired sections end-to-end to cover each full receiving bore. The 5% infill is a slicer setting; it is not embedded in the STL. A brim can help stabilise the slender upright tuning tube. Check fit and airtightness physically before playing; adjust `seal_radial_interference` if insertion force or tuning-slide torque is unsuitable.

### Assembly

1. Press the two 30 mm liner sections end-to-end into each connector pocket, then fit the 60 mm connector. Bring the staggered section halves together so the rails align. No glue is used at either body seam.
2. Fit the 20 mm plug-stem and tuning-tube-stem liners in the lower body's sockets, then press in the rigid inserts to their shoulders. No glue is used.
3. Fit the two 35 mm TPU sections end-to-end in the upper tuning socket. Slide the upper assembly over the tuning tube; start with **20 mm between the body shoulders**, giving 50 mm engagement. Do not add PTFE/hemp wrapping or grease until the TPU fit has been tested.
4. Fit the existing D reed into the unchanged Ø10 seat with its usual sealing wrap. Follow the [reed setup](../burdon_reed_D/README.md), then tune under playing pressure. Pulling the pipe slide out generally lowers pitch; the reed's tuning plug and ligature remain available.
5. Press the separate full-length liner into the standard bag socket (see [bagpipe_socket](../bagpipe_socket/README.md)), then insert the Ø20.1 bag spigot. The socket liner is 86 mm long, with a Ø19.8 mm free ID.

## Model and scripts

[burdon_standard.py](burdon_standard.py) builds the straight pipe as native Part prisms, cylinders, a cone, clipping boxes and booleans. Geometry is expression-driven by `StraightParameters`, whose shared dimensions reference `VarSet`. `StraightParts` holds the sections, inserts and separate liners; `StraightAssembled` shows their playing positions, and the two `StraightPrint…` groups hold their print orientations. The script is also embedded as `generator (burdon_standard.py)`.

Changing the shared bore, length or seal parameters updates the straight geometry on recompute. Run **build** to regenerate section counts/plate layouts and synchronise the folded Burdon from the same `VarSet`, then export again. The folded generator remains embedded as `generator (burdon_gen.py)` and is unchanged by the straight seal design. Its mesh is not regenerated by the straight-pipe exporter.

Close the document in the GUI before a headless build, or save your edits and reload it afterwards; the build saves the document on disk. If a headless rebuild opens with an empty view, show `StraightAssembled` and its links in the tree.

From this directory:

```bash
# Build, validate and save Burdon.FCStd
flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/burdon_standard.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"

# Validate the saved document without saving it
BURDON_ACTION=check flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/burdon_standard.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"

# Exercise shared bore/length edits, folded regeneration, rail clearances and invalid inputs in memory
BURDON_ACTION=test flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/burdon_standard.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"

# Validate and export all sixteen straight-pipe parts, without saving the document
BURDON_ACTION=export flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/burdon_standard.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
```

Checks cover solid validity, unobstructed bore, TPU interference, glue-free assembly connectivity, actual rail face clearances, shared dimensions, transport lengths, slide engagement at 0/20/40 mm pull, bed contact, plate spacing and overhangs. Connector checks verify the two liner sections cover each pocket and that the connector bridges both staggered seams, including simulated 0.4 mm end-face gaps. Airtightness and insertion torque require physical tests. STL export uses binary format, 0.025 mm linear deflection and 2-degree angular deflection, and checks closed meshes.

## Slicer projects

[burdon (Meshed).3mf](burdon%20%28Meshed%29.3mf) and [burdon-straight.3mf](burdon-straight.3mf) contain their own geometry and print settings. They are snapshots, not regenerated by the exporter. Reload the current straight STLs, including all eight TPU seal sections, before slicing.
