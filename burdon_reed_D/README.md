# burdon_reed_D

Fully printed PETG drone reed for the [Burdon](../burdon_D/Burdon.FCStd), designed for **D2 (73.42 Hz)**. The cylindrical reference length is an empirically calibrated estimate; the folded drone's tapered channel matches that reference model at the documented reed setting. Pitch requires verification on a physical print.

## How it works

The reed is an inward-striking beating reed. Bag air pushes a flat printed tongue against a window in the reed body and drives the closed–open air column:

```
tuning plug ─ Ø15 thread bore ─ Ø10 chamber (window + tongue) ─ Ø8 tail ─ folded Burdon Ø8→10 channel, 1017.763 mm ─ outlet
```

The straight drone has a constant Ø8 bore and 768.4 mm nominal length.
See the [folded drone design and hardware test](../burdon_D/README.md#folded-musette-drone)
for the tapered channel, preserved reed seat and acoustic limitations.

A PETG tongue is soft enough to add a sizeable equivalent volume to the closed end. That volume scales with the free tongue length to the 5th power, so the reed has two pitch controls:

| Control | Part | Estimated range (0.6 mm tongue, cents re D2) |
|---|---|---|
| Coarse: free tongue length 20–32 mm | ligature (bridle) | about +84 … −471 (plug at mid-travel) |
| Fine: plug travel 0–12 mm out from fully in, 2 mm per turn | tuning plug | about −55 … −116 (≈ 10 cents per turn at 26 mm free length) |

The cylindrical reference length (768.4 mm) is calibrated for D2 at plug mid-travel with a 0.7 mm tongue and 26 mm free length (ligature front edge 14 mm from the tongue's square end). With a 0.6 mm tongue at that same setting, the reference model estimates about 86 cents flat; the plug range is about 55–116 cents flat. The folded taper's compensated length matches the reference pitch at the 0.6 mm, 26 mm, mid-travel setting. A print at that length plays E2 at this setting, so the folded build lengthens the channel to 1017.763 mm, where the model predicts a pitch 200 cents lower, targeting D2 at the same setting. The cylindrical model's tuning range is not validated for the tapered channel.

The acoustic model uses a local empirical pitch offset of −358.37 cents (`model_offset_cents`), calibrated from a physical C2 reading with a 0.7 mm tongue, plug fully in, ligature front edge at 14 mm, and a Burdon printed with 5% gyroid infill. All pitch estimates here include that offset. A single measurement does not establish the model's accuracy at other channel lengths or ligature settings, and the predicted ranges are approximate. Infill, airtightness, material stiffness and playing conditions can affect performance; infill alone is not an established explanation for detuning.

The model assumes c = 347 m/s, i.e. warm, humid bag air. Every ±1 °C shifts the pitch by about ±3 cents.

## Parts (`*(Meshed).stl`, already in print orientation)

| Part | Notes |
|---|---|
| `reed-body` | Prints plug end down. Contains the Ø8 tail for the Burdon reed seat, the Ø10 chamber, the table with the stroik quadratic-Bezier lay profile scaled to a 1.3 mm tip gap and 0.5 mm minimum table wall, the 4 × 18 mm window, and the internal M16×2 thread for the tuning plug. The thread has the same clearance as the BagPipeSocket thread at `thread_clearance = 0.2`: 0.2 mm normal gap per flank, 0.1 mm at crest and root. |
| `tuning-plug` | Prints head down. Closes the chamber; screw it in to raise the pitch. |
| `ligature` | Prints flat. Snap-on C-clip with an 11.8 mm opening gap that clamps the tongue root and acts as the bridle. |
| `tongue-0.6`, `tongue-0.7`, `tongue-0.8`, `tongue-0.9` | Print flat; each is 8 × 38 mm. Pick by bag pressure: thicker = stiffer and higher closing pressure. The default is 0.6 mm (≈ 15.9 cmH₂O at 26 mm free length). |

Print in PETG with a 0.4 mm nozzle and 0.1 mm layers for the tongues. For the tongues, set the top/bottom infill to aligned rectilinear running along the tongue's length, so that every line bends along its length.

For the Burdon pitch test, keep the same 5% gyroid profile and reed setup used for calibration. Ensure the channel walls and joints are airtight. Only the folded Burdon needs printing for the tapered-channel test; use the existing reed body, plug, tongue and ligature without changing their settings during the pressure comparison.

## Assembly

1. Lay the tongue on the table with its square end butted against the shoulder step, covering the window.
2. Snap the ligature on so its pad presses the tongue root. Its front edge sets the free tongue length: start with the edge 14 mm from the tongue's square end, which gives a 26 mm free length.
3. Wrap the plug thread with PTFE tape, screw the plug fully in, then back it out 3 turns (6 mm gap under the head). That is mid-travel.
4. Wrap the tail with hemp and push it into the Burdon's Ø10 reed seat until the shoulder sits on the spigot tip.
5. Push the Burdon, with the reed fitted, through the BagPipeSocket bore. The largest diameter (19.2 mm, the ligature) passes the Ø20.4 bore.

## Tuning

1. Coarse: slide the ligature toward the tip to raise the pitch, or toward the shoulder to lower it, until the drone is close to D2.
2. Fine: turn the plug. In = sharper, out = flatter; the model estimates one turn ≈ 11–12 cents.
3. If the reed chokes at playing pressure, use a thicker tongue or move the ligature toward the tip. If it is hard to start, use a thinner tongue.

## Source

[burdon_reed_D.FCStd](burdon_reed_D.FCStd) contains the assembled reed with the 0.6 mm × 38 mm tongue (plug mid-travel, ligature 14 mm), the print layout meshes, a `VarSet` with all parameters, and the generator script (`generator (reed_gen.py)`). The script also holds the acoustic model:

- `playing_freq(x, L, t, P)` gives the cylindrical reference model frequency for a plug position `x`, free tongue length `L` and tongue thickness `t`; `real_cents` applies the empirical offset.
- `solve_burdon_len(P)` estimates a cylindrical reference length targeting D2 with the calibration offset at plug mid-travel and the nominal free length. It does not solve the tapered folded channel.
- [burdon_gen.py](../burdon_D/burdon_gen.py) reuses these reed-model helpers and solves the compensated tapered length by matching the cylindrical reference at the same reed setting, then lengthens it to cancel the measured hardware pitch offset (`folded_measured_cents`).
