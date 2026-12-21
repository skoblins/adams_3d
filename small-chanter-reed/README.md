# Small chanter reed

Experimental, smaller sibling of the tested **Chanter reed - 30% less airflow**
in [stroik.FCStd](../stroik/stroik.FCStd). The original project and reed are
unchanged. This is an experiment for the pressure-sensitive F chanter, not a
proven fix. The [playing report](../acoustics/d_chanter/archaic-f-070-pressure-feedback.json)
does not identify the cause of the pressure sensitivity.

| Dimension | Existing reed | Small reed |
|---|---:|---:|
| Vibrating barrel outside diameter | 9.6 mm | **7.2 mm** |
| Barrel channel diameter | 8 mm | **6 mm** |
| Tongue length | 28 mm | **21 mm** |
| Tongue width | reference | **75%** of reference |
| Tongue thin tip | 0.2 mm | **0.2 mm** |
| Tongue thick root | 1.2 mm | **0.72 mm** |
| Nominal tip gap | 0.8 mm | **0.6 mm** |

The window dimensions are scaled to 75% of the reduced-airflow version, so
its projected area is 56.25% of that version. This is **not** a prediction of
actual airflow. The plug beyond the full-diameter fitting section and the
separate socket are unchanged, including their dimensions; the short transition
from the smaller barrel to the plug is necessarily different.

The root thickness is an initial attempt to retain the original tongue's
unpressurized bending frequency: a simplified cantilever beam estimate with
the CAD tongue widths and a 0.2 mm tip gave about 0.72 mm at the root for a
21 mm tongue. Material, print direction, clamp position, air loading and
reed/chanter coupling are not calibrated by this calculation. Its sounding
pitch, pressure range and stability are **unknown until tested**. A thinner,
softer tongue could also close more easily under pressure.

## Print and assembly

- [Reed body](<reed-body (Meshed).stl>): cap down, upright. A brim may help
  adhesion; inspect the window and plug transition in the slicer.
- [Tongue](<reed-tongue (Meshed).stl>): flat side down. The free tip is 0.2 mm
  thick; use a 0.2 mm first layer, inspect the preview and ensure the tip is
  actually printed. Keep the print flat and remove any brim carefully.
- [PETG snap ligature](<reed-ligature-PETG (Meshed).stl>): print flat, with
  the 5 mm axis vertical, in PETG. Use a 0.4 mm nozzle and 0.2 mm layers;
  a brim can help adhesion. No supports are needed. Remove any brim from the
  opening and pad. The original [TPU ring](<reed-ligature-TPU (Meshed).stl>)
  remains available as an alternative.
- [Socket](<reed-socket (Meshed).stl>): unchanged fitting; reuse the existing
  socket if it fits. The STL is oriented with its small rim on the bed.

Place the tongue on the flat reed face, with its thick end toward the plug and
its thin end toward the closed cap, covering the air window. Snap the PETG
clip sideways around the barrel, with the **opening opposite the tongue**
and the flat tapered pad pressing the tongue. Position it on the thick end,
just before the plug: z=16 to 21 mm from the tongue tip. It must not cover the
window. The 5.8 mm opening flexes over the 7.2 mm barrel; the ring has 0.1 mm
radial body clearance and the pad has 0.1 mm nominal tongue preload. Its
outside diameter is 10.4 mm.
That is smaller than the 18 mm reed-seat bore in the current F archaic and
D medieval round-back models, although the complete installed assembly still
needs a physical fit check.

This is a spring clip, not a screw-adjustable clamp: its force depends on the
actual print, material and tongue. Test fit gently; do not force it over the
reed or crush the tongue. PETG flex and long-term retention have not been
verified on a print. Clamp position and tightness strongly affect response,
so record them when comparing reeds.

Compare against the existing reed on the same chanter, filament and setup.
Record each note's pitch at low, comfortable and high pressure, and, if
available, measure the pressure and onset/closure pressure. Do not assume the
new reed preserves the original tuning or makes playing less tiring.

## Model and commands

[small-chanter-reed.FCStd](small-chanter-reed.FCStd) retains the source's native
parametric construction; edit `Small reed parameters` to explore variations.
The embedded generator [small_reed.py](small_reed.py) rebuilds from the
fingerprinted tested source. The original socket fixture is omitted; the
source remains untouched. `TPU ligature (Ring)` retains the original ring's
constrained sketch and pad, resized by the barrel parameters. `PETG snap
ligature` is a generated solid; its dimensions are in the `PETG ligature`
group of `Small reed parameters`. After editing the parameters, regenerate
the solid and its STL with `ligature`; it does not update automatically.

```bash
bash small-reed.sh build [--force]
bash small-reed.sh check
bash small-reed.sh estimate
bash small-reed.sh export
bash small-reed.sh ligature
bash small-reed.sh check-ligature
```

The build refuses a different source fingerprint or an existing model without
`--force`. The original source has since changed, so `build` and the
source-comparison `check` require the fingerprinted source; they do not
rebuild from the current source. The check compares the actual plug and socket solids with the
source, tests the barrel and tongue dimensions, tongue clearance and nominal
ligature fit and placement.
`ligature` updates the existing document and PETG STL without rebuilding the
reed from the original source. `check-ligature` independently verifies the
saved clip, its opening, pad, body clearance, window clearance and binary STL;
it does not require the original source fingerprint.
`estimate` compares unloaded first bending frequencies using a 24-element
Euler-Bernoulli beam, the CAD tongue widths, identical material and an ideal
root clamp. It does not predict the sounding pitch.
Export uses binary STL, 0.025 mm linear deflection and 2-degree angular
deflection. An STL is a print artifact, not proof of fit or acoustic behavior.
