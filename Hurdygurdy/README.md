# Wheel cover

The blade split version uses the end profile of `Wheel Cover.FCStd` at 60 mm
depth, compressed symmetrically in X by 305/310 for a 305 mm base width.
The depth and height are unchanged by this compression; it also compresses
the wheel-facing profile in X. The feet are approximately 1.97 mm thick,
with reinforcement growing gradually towards the crown.

The visible joint is sinusoidal, with a 60 mm wavelength and 30 mm peak-to-peak
width. The left half has a central curved tongue approximately 1.2 mm thick
and extending 22 mm past the seam. It enters a slot in the right half,
between two approximately 1.5 mm cheeks. The slot has 0.2 mm radial glue
clearance on each tongue face and 0.2 mm clearance at the tip. Dimensions
across the curved wall are nominal, before the small X compression.

Print `Wheel Cover Blade Left (Meshed).stl` (tongue) and
`Wheel Cover Blade Right (Meshed).stl` (slot) in their supplied orientations.
Their sizes are approximately 190 x 83 x 60 mm and 168 x 83 x 60 mm,
within the Prusa MK4's 250 x 210 x 220 mm build volume. Enable supports for
the overhanging joint and inspect the preview, especially inside the slot.
Both halves have been sliced separately with supports at 0.2 mm layers and
four perimeters. Use sufficient walls to print the thin blades solid. Remove
supports carefully, clear the slot, and dry-fit without forcing the blades.
Coat both sides of the tongue with material-compatible adhesive and swing
the halves together along the curve; clamp gently while the adhesive cures.
The thin unglued blades are fragile.

`Wheel Cover Blade Split.FCStd` contains the assembled halves. To rebuild, open
`Wheel Cover.FCStd` in FreeCAD and run
`split_wheel_cover.py`; move existing outputs aside first. The generator is
also embedded in the split document. The earlier split, smooth, tapered and
wave versions, their STLs, and `wheel cover.3mf` are not updated by this generator.
If rebuilding without the FreeCAD GUI, show both halves after opening the
generated document.
