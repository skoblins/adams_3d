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

The bag socket and reed are at the lower end; the open outlet points upwards. The hexagonal body is **24 mm across flats** and can rest against the player's shoulder. A round telescoping joint separates the pipe into two glued transport assemblies:

| Assembly | Glued length | Contents |
|---|---:|---|
| Lower | 444.2 mm | Socket plug, rail-aligned whole body sections, male tuning tube |
| Upper | 374.2 mm | Rail-aligned whole body sections, female tuning socket |

Neither assembly exceeds 600 mm. At the nominal 20 mm shoulder separation the complete pipe is 768.4 mm long, excluding the reed. The male tube extends 70 mm beyond the lower body's shoulder; engagement is 50 mm nominally and at least 30 mm over the **0–40 mm working pull**. It can be pulled completely apart for transport.

The tuning tube has an 8 mm bore and 12 mm outside diameter; the upper socket is 12.3 mm inside diameter. Use a thin PTFE/hemp seal and suitable grease for an airtight, friction-held slide. Printed fit, sealing and resistance to slipping must be tested before playing. There is no retaining stop: do not exceed the 40 mm working pull while playing.

### Whole pipe sections and joint rails

Each body consists of two whole-tube print sections. The glued joint has a 20 mm staggered overlap: one side extends beyond the other, retaining the existing mating rails and grooves in that overlap. There is no longitudinal glue seam.

- The overlapping joint carries **two male hexagonal rails**, 2.4 mm across flats, and matching recessed channels, 2.6 mm across flats.
- The clearance is **0.2 mm total across flats**, or **0.1 mm normal to each mating face**.
- The rails align the glued section ends; they are **not** the detachable tuning joint. Away from the overlap, the tube wall is solid, without buried rail channels.
- The round plug and tuning tube are each printed in one piece, upright. Their stems enter the lower body by 20 mm, with 0.2 mm total diametral glue clearance.

### Round seam-sealing connectors

Each glued body assembly contains one **full-round Ø12 mm outside / Ø8 mm inside × 60 mm long sleeve**. It sits in a Ø12.2 mm pocket through the two staggered transverse seams, extending at least **20 mm beyond each seam**. The round wall bridges small gaps at the printed end faces without narrowing the acoustic bore or changing the assembled length. The alignment rails remain unchanged.

The two connectors are identical prints, labelled `straight-lower-connector-1` and `straight-upper-connector-1`, and print upright. `connector_depth` sets their overlap beyond the seams; their length is `seam_stagger + 2 * connector_depth`. Outside diameter follows `slide_od`, inside diameter follows the shared `bore_d`, and pocket diameter adds `glue_clearance` (0.2 mm total, 0.1 mm radial). Each additional staggered seam pair generated for a longer pipe receives its own connector.

**Glue each sleeve into its pocket with a continuous seal around both ends and along its outside.** The clearance is adhesive space, not an airtight dry fit: an unsealed annular gap can still leak around the sleeve. Dry-fit and remove end-face residue before applying adhesive; keep the Ø8 bore clear. These connectors are permanent and separate from the detachable tuning slide.

The sleeves require the matching pocketed body sections; they cannot be pushed into the plain Ø8 bore of an already-glued body. Use the matching whole-section STLs and reload them in any existing slicer project.

The whole tube sections print **outer hexagonal flat down**, with the projecting joint half resting on the bed. The two mating sections use opposite flats, as supplied in the print layouts. External flanks and joint rails need no supports; the internal round bore and sleeve-pocket crowns require small bridges. The round plug prints **reed-seat end down, narrow stem up**, 70 mm tall; the tuning tube prints **on either annular end**, 90 mm tall. Their bores are vertical, and the reed-seat transition slopes at 45 degrees. No steep exterior overhangs remain in the supplied print layouts.

### Print parts and plates

The document has two independent MK4 layouts, `StraightPrintLower` and `StraightPrintUpper`, with **four parts per plate**. Toggle one layout at a time; the two plate layouts occupy the same XY space. Whole body sections lie flat; the plug, tuning tube and seam connectors stand upright. Every part contacts the bed, with at least 4 mm plate-edge clearance on a 250 × 210 mm bed. STL coordinates preserve the plate positions. The upright print links are `StraightPlugPrint`, `StraightTenonPrint`, `StraightLowerConnector1Print` and `StraightUpperConnector1Print`.

| Plate | STL names, all suffixed ` (Meshed).stl` |
|---|---|
| Lower | `straight-lower-section-1`, `straight-lower-section-2`, `straight-plug`, `straight-lower-connector-1` |
| Upper | `straight-upper-section-1`, `straight-upper-section-2`, `straight-tenon`, `straight-upper-connector-1` |

Use PETG and a 0.4 mm nozzle as an initial print setup. The channel walls and glue joints must be airtight. A brim can help stabilise the slender upright tuning tube. Dry-fit the rails first and remove elephant-foot/burrs rather than forcing the fit.

### Assembly

1. Dry-fit `section-1` and `section-2` for each body, matching their staggered ends and rails. The lower body has a glue-in socket at both ends; the upper body has the long tuning cavity at its lower end. Use the `StraightAssembled` view to identify the parts.
2. Insert a seam-sealing connector into each body's central round pocket through the open joint end. Apply adhesive to seal the sleeve's outside continuously, including both ends, then bring the two whole sections together and glue their staggered end faces and rails using a straight alignment jig and an adhesive suitable for PETG. Keep adhesive out of the round bore and tuning cavity. The hex rails are alignment keys, not a dry airtight seal.
3. Dry-fit the one-piece plug and tuning tube into the lower body's end sockets. Keep the reed seat and bores clear; the inserts need no longitudinal gluing.
4. Glue the plug's narrow stem into the lower body's bag-end socket, and the tuning tube into its opposite socket, each to the shoulder. The finished lower assembly is 444.2 mm long. Cure fully before loading or sealing the slide.
5. Seal the exposed tuning tube lightly, then slide the upper assembly over it. Start with **20 mm between the two hexagonal body shoulders**, giving 50 mm insertion. **Do not glue this joint.**
6. Fit the existing D reed into the Ø10 seat with its usual sealing wrap, then fit the Ø20.1 plug into the Ø20.4 bag socket. Follow the [reed setup](../burdon_reed_D/README.md), then tune by ear/tuner under playing pressure. Pulling the pipe slide out generally lowers pitch; the reed's tuning plug and ligature remain available.

## Model and scripts

[burdon_standard.py](burdon_standard.py) builds the straight pipe as native Part prisms, cylinders, a cone, clipping boxes and booleans. Geometry is expression-driven by `StraightParameters`, whose shared dimensions reference `VarSet`. `StraightParts` holds the glue components, `StraightAssembled` their playing positions, and the two `StraightPrint…` groups their print orientations. The script is also embedded as `generator (burdon_standard.py)`.

Changing the shared bore, length or socket parameters updates the straight geometry on recompute. Run **build** to regenerate section counts/plate layouts and synchronise the folded Burdon from the same `VarSet`, then export again. The folded generator remains embedded as `generator (burdon_gen.py)`. Its mesh is not regenerated by the straight-pipe exporter.

Close the document in the GUI before a headless build, or save your edits and reload it afterwards; the build saves the document on disk. If a headless rebuild opens with an empty view, show `StraightAssembled` and its links in the tree.

From this directory:

```bash
# Build, validate and save Burdon.FCStd
flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/burdon_standard.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"

# Validate the saved document without saving it
BURDON_ACTION=check flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/burdon_standard.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"

# Exercise shared bore/length edits, folded regeneration, rail clearances and invalid inputs in memory
BURDON_ACTION=test flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/burdon_standard.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"

# Validate and export all eight straight-pipe parts, without saving the document
BURDON_ACTION=export flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '$PWD/burdon_standard.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
```

Checks cover solid validity, unobstructed bore, assembly collisions, glue connectivity, actual rail face clearances, shared dimensions, transport lengths, slide engagement/collisions at 0/20/40 mm pull, bed contact, plate spacing and face-level overhangs. Connector checks verify continuous round walls, shared bore, pocket clearance and overlap across both staggered seams, including simulated 0.4 mm end-face gaps. Airtightness still requires a physical test of the glued assembly. STL export uses binary format, 0.025 mm linear deflection and 2-degree angular deflection, and checks closed meshes.

## Slicer projects

[burdon (Meshed).3mf](burdon%20%28Meshed%29.3mf) and [burdon-straight.3mf](burdon-straight.3mf) contain their own geometry and print settings. They are snapshots, not regenerated by the exporter. The straight slicer project contains the half-shell layout; replace those objects with the eight current whole-section STLs before slicing.
