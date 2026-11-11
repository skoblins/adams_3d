# burdon_reed_D

Fully printed PETG drone reed for the [Burdon](../printed-bagpipe-elements/Burdon.FCStd). Together they sound **D2 (73.42 Hz)**.

## How it works

The reed is an inward-striking beating reed. Bag air pushes a flat printed tongue against a window in the reed body and drives the closed–open air column:

```
tuning plug ─ Ø15 thread bore ─ Ø10 chamber (window + tongue) ─ Ø8 tail ─ Burdon Ø8 channel, 995.2 mm ─ outlet
```

A PETG tongue is soft enough to add a sizeable equivalent volume to the closed end. That volume scales with the free tongue length to the 5th power, so the reed has two pitch controls:

| Control | Part | Range (0.8 mm tongue) |
|---|---|---|
| Coarse: free tongue length 22–34 mm | ligature (bridle) | about +75 … −180 cents (plug at mid-travel) |
| Fine: plug travel 0–12 mm out from fully in, 2 mm per turn | tuning plug | about ±30 cents (≈ 10 cents per turn) |

The Burdon channel length (995.2 mm) is chosen so that D2 sits in the middle of both ranges: free length 28 mm with the plug half-way out. The model assumes c = 347 m/s, i.e. warm, humid bag air. Every ±1 °C shifts the pitch by about ±3 cents.

## Parts (`*(Meshed).stl`, already in print orientation)

| Part | Notes |
|---|---|
| `reed-body` | Prints plug end down. Contains the Ø8 tail for the Burdon reed seat, the Ø10 chamber, the table with its lay curve, the 4 × 18 mm window, and an internal M16×2 thread. |
| `tuning-plug` | Prints head down. Closes the chamber; screw it in to raise the pitch. |
| `ligature` | Prints flat. Snap-on C-clip that clamps the tongue root and acts as the bridle. |
| `tongue-0.7`, `tongue-0.8`, `tongue-0.9` | Print flat. Pick by bag pressure: thicker = stiffer and higher closing pressure. The default is 0.8 mm (≈ 26 cmH₂O at the nominal setting). |

Print in PETG with a 0.4 mm nozzle and 0.1 mm layers for the tongues. For the tongues, set the top/bottom infill to aligned rectilinear running along the tongue's length, so that every line bends along its length.

## Assembly

1. Lay the tongue on the table with its square end butted against the shoulder step, covering the window.
2. Snap the ligature on so its pad presses the tongue root. Its front edge sets the free tongue length: start with the edge 12 mm from the tongue's square end, which gives a 28 mm free length.
3. Wrap the plug thread with PTFE tape, screw the plug fully in, then back it out 3 turns (6 mm gap under the head). That is mid-travel.
4. Wrap the tail with hemp and push it into the Burdon's Ø10 reed seat until the shoulder sits on the spigot tip.
5. Push the Burdon, with the reed fitted, through the BagPipeSocket bore. The largest diameter (19.2 mm, the ligature) passes the Ø20.4 bore.

## Tuning

1. Coarse: slide the ligature toward the tip to raise the pitch, or toward the shoulder to lower it, until the drone is close to D2.
2. Fine: turn the plug. In = sharper, out = flatter; one turn ≈ 10 cents.
3. If the reed chokes at playing pressure, use a thicker tongue or move the ligature toward the tip. If it is hard to start, use a thinner tongue.

## Source

[burdon_reed_D.FCStd](burdon_reed_D.FCStd) contains the assembled reed at the nominal D2 setting, the print layout meshes, a `VarSet` with all parameters, and the generator script (`generator (reed_gen.py)`). The script also holds the acoustic model:

- `playing_freq(x, L, t, P)` predicts the playing frequency for a plug position `x`, free tongue length `L` and tongue thickness `t`.
- `solve_burdon_len(P)` gives the Burdon channel length that centres D2 in both tuning ranges. That value is the Burdon's `channel_len`.
