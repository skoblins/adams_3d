# D-chanter acoustic reference

An immutable reference for the successful PETG reed with the [round D-chanter](../../chanter-D-medieval/README.md) and [hex D-chanter](../../chanter-D-medieval-hex/README.md), plus an experimental, **uncalibrated** numerical reed-bore model and a reduced-flow reed trial. This is a hypothesis generator and an accumulating evidence dataset, not a certified tuning or consumption predictor.

## Reference and evidence

| File | Purpose |
|---|---|
| [reference.json](reference.json) | Saved VarSets, units, expressions, sketch construction, actual acoustic geometry and source hashes; configuration `d-chanter-reference-001` |
| [observations.jsonl](observations.jsonl) | Original successful report and subsequent variant trials, including `playing-report-003` |
| [model.json](model.json) | Model revision, configuration manifest, calibration status, assumptions, unknowns and future objectives |
| [schema.json](schema.json) | Versioned JSON Schema for configurations, observations and numerical records |
| [capture.py](capture.py) | Read-only headless CAD snapshot and comparison |
| [data.py](data.py) | Schema, physical/evidence and reference-link validation; locked report append |
| [solver.py](solver.py) | Experimental frequency-domain coupled reed-bore calculation |
| [bore.py](bore.py) | Piecewise-conical bore model `d-chanter-model-002`: closed-fingering played modes, pressure-pitch indicators and a hole-position design solver |
| [pitch_feedback.py](pitch_feedback.py) | Empirical per-note fit from the separate F-sharp/derived-instrument playing reports |
| [archaic-f-002-feedback.json](archaic-f-002-feedback.json) | F v0.0.2 qualitative playing report, proposed hole shifts, and fingerprinted CAD geometry snapshots |
| [archaic-f-020-feedback.json](archaic-f-020-feedback.json) | Subsequent F v0.2.0 playing feedback correcting the proposed top-hole-3 shift |
| [archaic_compare.py](archaic_compare.py) | Repeatable, uncalibrated F and F-sharp comparison of the proposed shifts |
| [demo_inputs.json](demo_inputs.json) / [demo_results.json](demo_results.json) | Explicit-assumption round/hex examples and a material-stiffness sensitivity case; not playing evidence |

The recorded successful setup has **light pressure, medium airflow, high loudness and a PETG reed**. Its reported sequence is C, D, E, F/F#, G, A, B/H, C, D. **B/H-between is an intentional traditional interval**, neither an error nor a prescribed equal-tempered midpoint. It must be preserved. The raw sequence is retained; F and F# have separate target entries. Repeated C/D entries have distinct IDs without assumed octave numbers.

No physical pressure, airflow, sound level, note frequency, fingering or octave was supplied. Numeric values and effective assembly dimensions remain `null`; CAD note labels are not tuning measurements. The initial shared report is not counted as two independent trials.

Ordinal scales carry **order only**, not physical values or equal spacing:

- Pressure: very light, light, medium, high, very high.
- Airflow: low, medium, high.
- Loudness: very low, low, medium, high, very high.

Temperature is excluded from observations and calibration predictors. Numerical air density and sound speed are explicit fixed assumptions.

## Geometry authority

The immutable reference is captured from saved [stroik.FCStd](../../stroik/stroik.FCStd), [chanter-D-medieval.FCStd](../../chanter-D-medieval/chanter-D-medieval.FCStd) and [chanter-D-medieval-hex.FCStd](../../chanter-D-medieval-hex/chanter-D-medieval-hex.FCStd), including the workspace's local changes. The reduced-flow snapshot [reduced-flow-001.json](reduced-flow-001.json) captures the new reed body from current saved CAD and reuses both chanter geometries from the immutable reference. The captured [generation configuration](../../freecad_automation/generation/config.py) supplies sweep context, not additional successful playing observations.

`playing-report-003` records the user's comparison of the reduced-flow reed, printed in Sunlu PLA+, against the previous reed on both round and hex chanters. The user reports much greater stability, slightly higher required pressure, quieter sound and an approximately **+80-cent** shift across all notes. The new air-window profile area is 70% of the original, but actual airflow reduction was not measured. The pitch change is relative, not an absolute tuning offset; filament material also changed, so the trial does not isolate the effect of aperture geometry. Pressure, airflow and loudness remain unmeasured, and no model coefficients were fitted.

The [F v0.0.2 report](archaic-f-002-feedback.json) says it plays almost ideally in F-sharp with the new reed except for holes **2 and 3 from the top** (top hole is 0). These are CAD holes **5 (nominal A#)** and **4 (nominal G#)**, counted from the bell. The user proposes moving each 2 mm toward the reed; this is a hypothesis, not a measured error or tested correction. There are no per-note tuner readings, so it is recorded separately from numeric `pitch_feedback.py` fitting and does not change model coefficients.

After testing F v0.2.0, the user [corrected that suggestion](archaic-f-020-feedback.json): top hole 3 should be restored, while top hole 2 remains shifted. A 1 mm shift and internal 45-degree undercut on top hole 5 were requested, along with a 1.5 mm shift of top hole 2 on F-sharp. These are qualitative feedback and design requests, not measured pitch shifts; the cylindrical-hole model does not model the undercut. No model coefficients have been fitted from this report.

The [F v0.7.0 pressure report](archaic-f-070-pressure-feedback.json) describes good tuning at a precise pressure but strong, note-dependent pitch changes as pressure varies, particularly on small upper holes, and exhausting playing. This is qualitative evidence from the existing reed, not a pressure or pitch measurement; it does not identify a cause or calibrate model coefficients. The experimental [smaller reed](../../small-chanter-reed/README.md) needs its own playing test.

Using the saved CAD dimensions, open F-sharp vent and the existing uncalibrated bore model, moving both holes 2 mm predicts approximately **+18.5/+25.3 cents** for A#/G# on F v0.0.2 and **+17.7/+25.7 cents** on F-sharp v0.1.0. In that baseline model F-sharp is already about **+8.7/+5.9 cents** above F for those notes; its corresponding hole centres are about **0.50/0.73 mm closer to the reed**. The designs also differ in length, hole diameters and the vent. The subsequent F v0.3.0 and F-sharp v0.2.0 models apply 2 mm and 1 mm respectively to their immediate predecessors; they differ from the F v0.0.2 and F-sharp v0.1.0 snapshots compared here. Similar model sensitivities do not establish that either new design is in tune. The model does not resolve reed dynamics for this experiment; both designs need playing tests.

Important mappings:

- Reed `leaf_len=28 mm`, nominal `leaf_gap=0.8 mm`, tip thickness `0.2 mm`, actual root thickness `1.2 mm`.
- `d_inner=4 mm` and `d_outer=4.8 mm` drive **radii**, not diameters.
- The root thickness in `Sketch010` is fixed sketch geometry, **not expression-linked to `leaf_start_thickness`**. A parameter change alone is not proof that this acoustic dimension changed.
- Actual leaf slices record tapering width and thickness. Endpoint samples are inset by 0.001 mm for OCC robustness; `sample_z_m` records the sampling position separately.
- The fingered bore is **cylindrical, diameter 8 mm, length 200 mm**. The visible taper is the outer body.
- Tone-hole `chimney_m` excludes the bore radius. `axis_to_surface_m` is retained separately for comparison with CAD checks.
- Round/hex hole 3 chimneys are approximately 6.068/6.000 mm. Other captured hole dimensions agree; keep separate variant geometries.
- The horn's captured inner-section centreline polyline is approximately **137.541 mm**, not its `horn_len=85 mm` axial parameter. Areas are from saved section geometry.
- Exploded display placements do not define reed clamping or physical insertion depths. Residual seat length, reed channel acoustic length and horn overlap require explicit assumptions or measurements.

The existing read-only [hex check](../../chanter-D-medieval-hex/chanter_hex_check.py) passes its dimensional tolerances. This verifies CAD agreement, **not** musical equivalence.

Snapshots include full saved sketch-property XML and expression maps, so fixed dimensions remain inspectable after refactoring. They do not require the source CAD files to remain unchanged to run the numerical model. Source hashes detect drift; the manifest's snapshot hash detects alteration of the stored reference itself.

## Commands

Run from the repository root with normal Python. Only snapshot creation needs the installed FreeCAD Flatpak; validation and numerical calculations do not need FreeCAD.

```bash
python acoustics/d_chanter/data.py validate
python acoustics/d_chanter/data.py validate --record acoustics/d_chanter/demo_results.json
python acoustics/d_chanter/capture.py compare
python acoustics/d_chanter/solver.py demo
python acoustics/d_chanter/archaic_compare.py
python -m unittest discover -s acoustics/d_chanter -p 'test_*.py' -v
```

`compare` checks source hashes and VarSet values/expressions; exit 1 means drift, not a reason to overwrite the baseline.
`archaic_compare.py` checks both saved CAD hashes and the acoustic reference hash before using their captured dimensions; a changed file needs a new explicitly documented snapshot rather than silently changing the historical comparison.

For an individual numerical case, save one object from the demo input array as a separate JSON file, edit its explicit inputs and assumption explanations, then run:

```bash
python acoustics/d_chanter/solver.py solve \
  --input path/to/inputs.json --output path/to/results.json
```

Global `--model PATH` and `--reference PATH` precede `solve` or `demo`. The selected reference must match a configuration hash registered in that model revision. Result provenance uses the selected model ID; the in-memory `solve_record` API requires its caller to supply a verified configuration and revision.

Solver exit codes are 0 for converged in-band modes, 2 for invalid inputs/outside validity/I/O or evaluation errors, and 3 for no converged in-band modes. Failed root attempts remain in the numerical diagnostics. Existing non-result files cannot be overwritten by the solver; demo/result regeneration replaces only existing solver-result records.

For a new saved configuration:

```bash
python acoustics/d_chanter/capture.py snapshot \
  --id d-chanter-experiment-002 \
  --output acoustics/d_chanter/experiment-002.json
sha256sum acoustics/d_chanter/experiment-002.json
```

The capture opens and closes saved documents **without recomputing or saving**, rejects invalid or unrecomputed required solids, and verifies source hashes before and after. Save/recompute intentional CAD edits yourself before capturing. Existing output files are never overwritten.

Register the new ID, relative filename and SHA-256 in a **new model revision's** `configurations` manifest alongside the immutable reference. Use a new observation ID and its configuration ID for playing feedback. A future comparison must use the saved candidate geometry, not merely intended VarSet edits.

## Numerical equations and interpretation

All numerical inputs use SI units. Every physical and numerical scalar, plus the fingering vector, needs an explanatory entry in `assumptions`. No defaults are inferred from qualitative feedback.

| Input group | Required fields |
|---|---|
| Identity | `record_type="solver_input"`, `schema_version=1`, `id`, `variant`, `assumptions` |
| Fingering | `hole_open`: nine booleans, indexed 0..8 from bell to reed; `true` means open |
| Air | `air_density_kg_m3`, `sound_speed_m_s` |
| Leaf mechanics | `young_modulus_pa`, `reed_density_kg_m3`, `free_length_m`, `effective_pressure_area_m2`, `reed_damping_ratio` |
| Flow | `opening_m`, `window_width_m`, `discharge_coefficient`, `blowing_pressure_pa` |
| Assembly | `residual_reed_seat_length_m`, `reed_channel_acoustic_length_m`, `horn_overlap_m` |
| Acoustic assumptions | `propagation_loss_per_m`, `hole_loss_resistance_pa_s_m3`, `radiation_end_correction_radius_ratio`, `tone_hole_junction_correction_radius_ratio` |
| Numerical domain | `frequency_min_hz`, `frequency_max_hz`, `scan_step_hz`, `root_tolerance_dimensionless`, `root_max_iterations`, `maximum_radiation_ka` |
| Radiation normalization | `excitation_pressure_pa`: peak inlet-pressure phasor, not RMS |

The band starts at 50 Hz or higher and must meet `ka <= maximum_radiation_ka <= 0.5` at all outlets; accepted complex roots have the same validity guard. Root tolerance is dimensionless, between `1e-12` and `1e-4`; the bounded search does not prove complete mode enumeration. Residual seat and horn overlap cannot exceed the captured seat and plug extents (40/15 mm).

For each cylindrical segment with area `S`, wave impedance `Zc=rho*c/S`, and complex propagation `gamma=s/c+loss_per_m`, the pressure/volume-flow transfer matrix is:

```text
T = [[cosh(gamma*l), Zc*sinh(gamma*l)],
     [sinh(gamma*l)/Zc, cosh(gamma*l)]]
```

The area-equivalent horn uses four midpoint cylinders per captured centreline interval. Horn overlap trims the beginning of that centreline, retaining the full narrow plug; this explicitly ignores the annulus/socket cavity. Open holes connect radiating chimney branches; closed holes connect capped cavities. Corrections and losses are explicit assumptions. This approximation does not resolve three-dimensional junctions, horn curvature scattering or printed roughness.

Unflanged low-`ka` radiation uses `Zrad/Zc = -(s*a/c)^2/2 + end_ratio*s*a/c`, analytically continued to complex frequency. Outlets radiate independently; mutual radiation is omitted. The phenomenological losses are not fitted viscothermal/turbulent predictions.

For a free tapered leaf of length `L`, `I(x)=width(x)*thickness(x)^3/12`. Tip-load compliance and the normalized static deflection shape determine effective stiffness and mass:

```text
Ctip = integral[0..L] (L-x)^2 / (E*I(x)) dx
K = 1/Ctip
M = integral[0..L] rho_leaf*section_area(x)*shape(x)^2 dx
omega_reed = sqrt(K/M)
```

The free part ends at the thin tip; its clamp position, modulus, density and damping are uncertain. The mechanical approximation is a single mode, with a tip-equivalent pressure area, not an exact distributed-pressure/printed-leaf structural model.

The quasi-static opening is pressure-dependent. With equilibrium opening `h`, window width `w`, discharge coefficient `Cd` and pressure difference `P`, the assumed Bernoulli inflow is:

```text
Q = Cd*w*h*sqrt(2*P/rho)
```

With tip-equivalent pressure area `A`, stiffness `K`, and damping ratio `zeta`, the remaining equilibrium gap is `h=h0-A*P/K`. The reservoir pressure is fixed and mean bore pressure is assumed zero; mean bore/channel pressure losses are omitted. For the `exp(s*t)` convention:

```text
D = 1 + 2*zeta*s/omega_reed + (s/omega_reed)^2
G = Cd*w*sqrt(2*P/rho)
B = Q/(2*P)
delta_U = [G*A/(K*D) - B]*delta_p
```

If `Zin/Zref=n/d`, the coupled characteristic is `F=d*D-Zref*(G*A/K-B*D)*n`. Multi-start damped complex Newton search accepts `abs(F)/max(1,abs(left)+abs(right))` only within the requested tolerance and radiation domain.

**Swept-volume admittance is omitted.** Numerical roots describe **small-signal modes and growth/decay**, not nonlinear stable playing notes. Positive real `s` indicates linear growth, not proof of sustained oscillation. Reed closure/contact is outside this model's validity. Root attempts report convergence and residuals explicitly; a failed coupled calculation is not replaced by a bore resonance.

Quasi-static flow is **not** actual mean consumption during oscillation. Radiation metrics require a stated small-signal normalization and do not establish absolute loudness. Demo inputs are assumptions, never measurements or fitted calibration.

The three persisted demo records use the same illustrative fingering: round, hex, and round with assumed modulus reduced from 2.0 to 1.6 GPa. Their other physical inputs are identical. The predicted mode shifts illustrate uncertainty sensitivity, not agreement with the reported scale or a recommendation to change the instrument.

## Bore profile model (bore.py)

[bore.py](bore.py) computes the input impedance seen by the reed for any bore profile at real frequencies. It is used for bore-shape design. The coupled reed solver above stays limited to cylinders and low ka.

- **Bore:** `bore.profile` is a list of `[z_from_bell_m, diameter_m]` points, interpolated linearly. Each segment between profile points and holes is an exact spherical-wave truncated cone, with a cylinder fallback when the taper is negligible. The horn plug has its own diameter. The horn uses the captured centreline sections.
- **Radiation:** the bell and open holes use the unflanged-pipe fit of Silva et al. (2009), valid up to ka = 3.5, so harmonics are covered.
- **Losses:** viscothermal wall loss is `α = 3·10⁻⁵ √f / a` Np/m, times `viscothermal_loss_factor`. Holes have a series resistance and a junction inertance.
- **Reed:** a reed channel and a residual seat tube. An optional `reed_equivalent_volume_m3` is a shunt compliance at the inlet, the calibration handle for the reed's effective length.
- **Fingering:** closed (archaic) fingering. All holes closed gives C; every other note opens only its own hole (hole 0 = D … hole 8 = D′). This is `CLOSED_FINGERING`.
- **Played mode:** with target frequencies, the nearest |Z| peak is the played mode. Without targets, the scale is followed upward: each note takes the lowest strong peak (at least 25 % of that fingering's maximum) at least 50 cents above the previous note. The lowest peak is not always the played mode under closed fingering.

Pressure-pitch indicators (two competing hypotheses, read differentially against the reference geometry):

| Indicator | Hypothesis | Computation |
|---|---|---|
| `harmonic_pull_cents` (H1) | Louder playing adds harmonics, which pull the pitch toward misaligned upper resonances | Shift of the maximum of the sum function `Re Z(f) + Σ w^(n−1) Re Z(nf)` from `w=0` to `harmonic_weight` |
| `reed_compliance_cents` (H2) | More blowing pressure raises the reed's effective compliance below the reed resonance, so the pitch falls; above the reed resonance it behaves like a mass and the pitch rises | Played-mode shift for 0.1 cm³ of added reed volume; scales with the bore input impedance |

Design solver: `design()` takes a geometry template, target frequencies per note and hole/bore diameter ratios. It solves the bore length from the all-closed note, with the profile and holes stretching with it, and each hole position from its note. Hole diameter = ratio × local bore diameter. Sweeps repeat until every note is within 0.1 cents, because closed holes and the length load all the notes. A hole solved outside the bore or closer than 8 mm to another hole is an explicit error.

```bash
python acoustics/d_chanter/bore.py analyse
python acoustics/d_chanter/bore.py design --reed-d 9 --bell-d 7 --output design-record.json
```

The `reverse` preset of [chanter-D-conical-bore](../../chanter-D-conical-bore/README.md) is the 9 → 7 mm design solved this way.

[chanter-F-sharp-archaic-round-back](../../chanter-F-sharp-archaic-round-back/README.md) is an eight-hole chanter reported to play every note 100 cents above the intended scale. The earlier [F design](../../chanter-F-archaic-round-back/README.md) targeted the reported correction at the tonic; subsequent F variants have been playing-tested, but the latest changes still require testing.

The F-sharp instrument's [playing-feedback.json](../../chanter-F-sharp-archaic-round-back/playing-feedback.json) records the whole-scale report as **one observation**, linked by SHA-256 to its saved design and tested CAD. [pitch_feedback.py](pitch_feedback.py) fits an empirical deviation per fingering; an `all` report applies to every note without becoming separate trials. With only one geometry, the response to geometry changes comes from the uncalibrated physics model, not from playing data. With reports from variants whose modeled shifts differ by at least 1 cent, it fits a separate linear response per fingering. The F design combines that response with the fitted baseline to estimate its own deviations. Prediction uncertainty is unknown; estimates assume comparable reed, horn and playing conditions and are not measurements.

Add subsequent reports to `playing-feedback.json` with a unique ID, source, conditions, uncertainty in cents (or null), and `note_deviation_cents` containing either `all` or individual note IDs from the reference design. Use `{"type": "reference"}` as the configuration only for the tested F-sharp instrument. For a tested F-derived variant, first validate its saved model, retain immutable copies of its `design.json` and tested `.FCStd` inside the repository, and use `{"type": "derived", "design_file": "...", "design_sha256": "...", "tested_cad_file": "...", "tested_cad_sha256": "..."}` with repository-relative paths and their actual SHA-256 hashes. The design must reference the same F-sharp baseline. Run `chanter-f-archaic.sh design --force` after recording feedback; rebuild and re-export if the solved geometry changes. Do not mix reports under different conditions without recording the difference.

Status: **uncalibrated**. The reference prediction does not yet reproduce the played scale; for example, the E/D interval comes out at about 310 cents. Designs are therefore matched to the reference *prediction* (differential), and they become reliable only after calibration against measured note frequencies (`reed_equivalent_volume_m3`, junction corrections, losses). Calibrated coefficients go into model revision `d-chanter-model-002` in [model.json](model.json), together with their uncertainty.

## Incremental playing feedback

Keep successful references and original reports unchanged. Each independent modification/trial gets a configuration snapshot and a report linked to it; `parent_observation_id` records the preceding trial. Use `relative_to.observation_id` for comparisons with a specific report.

To record a report, create a JSON object matching the observation definition and append it:

```bash
python acoustics/d_chanter/data.py append path/to/report.json \
  --model acoustics/d_chanter/model.json
```

The append validates the configuration hash, units, evidence labels, categories and prior report references, then locks the JSONL file while writing. Duplicate IDs, invented comparative note IDs, non-finite numbers and assumed numeric playing measurements are rejected. Partial reports can use unknown numeric readings, `null` categories and an empty `notes` array.

A reading has this shape:

```json
{"value": null, "unit": "Hz", "uncertainty": null, "evidence": "unknown"}
```

Numeric playing evidence uses `measured` or `reported_numeric`; `uncertainty` is an absolute uncertainty in the same unit, or `null` if unspecified. Do not assign arbitrary numbers to ordinal reports. Preserve descriptive uncertainty rather than fabricating numeric precision.

Useful subsequent evidence:

| Evidence | What it helps constrain |
|---|---|
| Note ID, actual fingering and frequency, including B/H-between | Note-specific tuning targets and acoustic mode alignment |
| Pa and L/min at stated fingering/setup | Effective opening, closure behavior and discharge coefficient |
| Matched-condition relative airflow | Consumption ratios without requiring an absolute baseline flow |
| Clamping, insertion depth, leaf mass and mechanical response | Effective free length, density, stiffness and damping |
| Level/difference with stated distance and weighting | Radiation/amplitude behavior; qualitative categories alone only order loudness |
| Repeated trials across setup/pressure settings | Repeatability, response domain and uncertainty |

One successful qualitative setup cannot uniquely identify all model coefficients. Fit only what the accumulated evidence constrains, retain uncertainty and validity bounds, and create a new model revision for new fitted coefficients. Predictions remain separate from observations; unmeasured coefficients remain unknown.

## Future lower-consumption objective

The stored example goal is **about 0.67 times reference airflow**, lower loudness, and preservation of the reference's note-specific pitch/tuning, including its custom interval. No parameter optimization is performed by this task.

```text
airflow_ratio = candidate_flow / reference_flow
delta_cents = 1200*log2(candidate_frequency / reference_frequency)
```

The acceptable cents tolerance, airflow-ratio tolerance and sound-level reduction are not specified. Frequencies/fingerings and controlled airflow comparisons are needed to verify the goal. “Medium” airflow is not a numeric reference flow, and a linear solver cannot certify exact tuning or a 33% playing-consumption reduction.

The local validator implements only the JSON Schema keywords used here, rejects unsupported keywords and performs additional geometry/evidence/link checks. Extend schema and validator together if the format needs new validation features.
