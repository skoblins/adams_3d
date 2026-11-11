# rackett_drone_DGA

Two-voice rackett drone for the [BagPipeSocket](../printed-bagpipe-elements/BagPipeSocket.FCStd). It plugs into the socket's R10.2 bore like the Burdon and sounds two drones at once:

| Voice | Bore | Pitch |
|---|---|---|
| D | Ø6 | D2 (73.42 Hz) |
| G/A | Ø4 | A2 (110 Hz), or G2 (98 Hz) with the spacer fitted |

## How it works

**Rackett fold.** The body is a Ø50 × 65 mm cylinder with a Ø20.1 × 50 mm spigot. Both voices are folded into vertical bores joined by U-turns: 13 bores for D and 7 for G/A. Printed standing up, every bore is a vertical, perfectly round hole and every U-turn needs only a short bridge, so the body prints without supports.

**Slides near the reed.** Each voice runs straight up the spigot into a telescopic U-crook in the top face, then folds through the body to its own outlet in the top face. Pulling a crook out opens a short, wider gap (Ø7.8 for D, Ø6.2 for G/A) in both crook legs. Near the reed the pipe's pressure is high, so this gap lowers the pitch about twice as fast as the same pull would at the outlet. That keeps the travel short.

- **D crook:** fine tuning. Push it fully home for about +45 cents, pull it 10 mm for D2, pull it 20 mm for about −43 cents. It holds by friction.
- **G/A crook:** pushed home is A2. Pulled up 27.4 mm onto the printed `ga-spacer` it is G2, exactly 200 cents lower. Both are hard stops, so the switch is exact and repeatable.

**Twin reed.** One printed reed body carries both voices. A septum splits it into two chambers, each with its own table, window, printed tongue and snap-on ligature (bridle):

- The D tongue sits on one side with its root at the shoulder.
- The G/A tongue sits on the opposite side with its root at the closed end.
- The two ligatures slide in separate zones, so they never collide.
- Two nipples (D Ø7.6, G/A Ø5.6) fit the two seats in the spigot tip.
- The largest diameter is 19.2 mm, so the assembled instrument slides through the Ø20.4 socket bore.

## Parts (`*(Meshed).stl`, already in print orientation)

| Part | Print | Notes |
|---|---|---|
| `rackett-body` | top face down | no supports |
| `crook-D`, `crook-GA` | blade down | tubes vertical for smooth slides |
| `ga-spacer` | flat | clips sideways onto the G/A crook legs |
| `twin-reed` | closed end down | nipples up |
| `ligature-D`, `ligature-GA` | flat | C-clips; pad toward the tongue |
| `tongue-D-0.8/0.9/1.0` | flat | D tongue 7 × 40 mm, default 0.9 |
| `tongue-GA-0.6/0.7/0.8` | flat | G/A tongue 5 × 33 mm, default 0.7 |

Print everything in PETG with a 0.4 mm nozzle, and the tongues at 0.1 mm layers with aligned rectilinear top/bottom infill running along the tongue's length. Thicker tongues are stiffer and suit higher bag pressure. At the default thicknesses the tongues close at about 29 cmH₂O (D) and 33 cmH₂O (G/A), close to the Burdon reed.

## Assembly

1. Lay each tongue on its table over the window, square end against its step: the D tongue against the shoulder, the G/A tongue against the closed-end cap.
2. Snap on the ligatures, each pad over its tongue root. Start with the D ligature's front edge 12 mm from the D tongue's square end (28 mm free), and the G/A ligature's front edge 11 mm from the G/A tongue's square end (22 mm free).
3. Wrap both nipples with PTFE tape and push the reed into the spigot tip. The larger nipple goes in the larger seat.
4. Grease the crook legs lightly with silicone grease and insert the crooks: D pulled out 10 mm, G/A pushed home.
5. Push the spigot through the BagPipeSocket bore until the body sits on the socket.

## Tuning

1. **D:** slide the D ligature for coarse pitch: toward the tip is sharper, about +57 to −140 cents over its 22–34 mm range. Then trim with the D crook, about 4.4 cents per mm.
2. **A:** with the G/A crook pushed home, tune A with the G/A ligature (17–27 mm free length). Keep it within about ±2 mm of its 22 mm starting point; the whole-tone step to G stays within about ±13 cents there.
3. **G:** pull the G/A crook up, clip the `ga-spacer` around its legs, and push the crook down onto it.

The predictions assume c = 347 m/s (warm, humid bag air). Each ±1 °C shifts both voices by about ±3 cents.

## Source

[rackett_drone_DGA.FCStd](rackett_drone_DGA.FCStd) contains:

- the assembled instrument (D slide at nominal, G/A at A) and the print layout meshes;
- a `VarSet` with the main and solved parameters;
- the generator script (`generator (rackett_gen.py)`).

The generator holds the bore layout, the acoustic model (stepped bores, slide gaps, reed chambers and printed-tongue compliance), and `solve_tuning`. That function sets the two crook heights and the spacer height so that D2, A2 and G2 land exactly at the nominal settings.
