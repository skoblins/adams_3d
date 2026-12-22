"""Headless FreeCAD regression tests for chanter release engravings."""

import importlib.util
import math
import os
import sys
import unittest

import FreeCAD as App
import MeshPart
import Part

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import chanter_label


class ChanterLabels(unittest.TestCase):
    def test_release_version_validation(self):
        for version in ("1.2", "01.2.3", "-1.0.0", "1.2.3.4", "1.0.0-alpha"):
            with self.subTest(version=version), self.assertRaises(ValueError):
                chanter_label.add_label(None, None, "test", version)

        doc = App.newDocument("LabelVersionTest")
        try:
            varset = doc.addObject("App::VarSet", "VarSet")
            varset.addProperty("App::PropertyLength", "back_plane")
            varset.back_plane = 10
            base = doc.addObject("Part::Box", "ChanterUnlabelled")
            base.Length, base.Width, base.Height = 12, 10, 100
            base.Placement = App.Placement(App.Vector(-6, 0, 0), App.Rotation())
            for name in ("Bores", "Holes"):
                cutter = doc.addObject("Part::Cylinder", name)
                cutter.Radius, cutter.Height = 1, 1
                cutter.Placement = App.Placement(App.Vector(100, 100, 0), App.Rotation())
            chanter_label.add_label(doc, base, "archaic F", "1.0.1")
            doc.recompute()
            self.assertEqual(doc.LabelFaces.Text, "archaic F, v1.0.1")
            chanter_label.check_label(doc, "archaic F", "1.0.1")
            doc.LabelFaces.Text = "archaic F, v1.0.2"
            with self.assertRaisesRegex(RuntimeError, "text and release version differ"):
                chanter_label.check_existing_label(doc)
            doc.LabelFaces.Text = "archaic F, v1.0.1"
            doc.LabelSettings.Center = 50
            doc.recompute()
            with self.assertRaisesRegex(RuntimeError, "not sufficiently on the chanter"):
                chanter_label.check_existing_label(doc)
        finally:
            App.closeDocument(doc.Name)

    def test_saved_models_and_print_meshes(self):
        projects = (
            ("chanter-D-medieval", "D-round minor", "PrintBottom"),
            ("chanter-D-medieval-round-back", "D-flat minor", "PrintChanter"),
            ("chanter-D-conical-bore", "D-reverse", "PrintChanter"),
            ("chanter-F-archaic-round-back", "archaic F", "PrintChanter"),
            ("chanter-F-sharp-archaic-round-back", "archaic F#", "PrintChanter"),
        )
        for folder, title, part in projects:
            with self.subTest(project=folder):
                doc = App.openDocument(os.path.join(ROOT, folder, folder + ".FCStd"))
                try:
                    doc.recompute()
                    chanter_label.check_label(doc, title, doc.LabelFaces.Version, curved=folder == "chanter-D-medieval")
                    rotation = doc.LabelFaces.Placement.Rotation
                    self.assertGreater(rotation.multVec(App.Vector(0, 0, 1)).y, 0.99)
                    self.assertGreater(rotation.multVec(App.Vector(1, 0, 0)).z, 0.99)
                    self.assertGreater(rotation.multVec(App.Vector(0, 1, 0)).x, 0.99)
                    self.assertTrue(doc.LabelTool.Reversed)
                    if folder == "chanter-D-medieval-round-back":
                        self.assertEqual(doc.PrintChanter.LinkedObject, doc.Chanter)
                        self.assertEqual(doc.PrintBottom.LinkedObject, doc.Bottom)
                    elif folder != "chanter-D-medieval":
                        self.assertEqual(doc.PrintChanter.LinkedObject, doc.Chanter)
                    mesh = MeshPart.meshFromShape(Shape=Part.getShape(doc.getObject(part)),
                                                  LinearDeflection=0.025,
                                                  AngularDeflection=math.radians(2), Relative=False)
                    self.assertTrue(mesh.isSolid(), part)
                    self.assertFalse(mesh.hasNonManifolds(), part)
                    self.assertFalse(mesh.hasSelfIntersections(), part)
                finally:
                    App.closeDocument(doc.Name)

    def test_conical_preset_switches_label_geometry(self):
        folder = os.path.join(ROOT, "chanter-D-conical-bore")
        spec = importlib.util.spec_from_file_location("conical_label_test", os.path.join(folder, "chanter_conical_build.py"))
        build = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(build)
        doc = App.openDocument(os.path.join(folder, "chanter-D-conical-bore.FCStd"))
        try:
            design = build.load_design()
            widths = []
            for name in ("reverse", "widening", "reverse"):
                build.apply_preset(doc, name, design)
                doc.recompute()
                chanter_label.check_label(doc, f"D-{name}", build.RELEASE_VERSION)
                widths.append(doc.LabelTool.Shape.BoundBox.ZLength)
            self.assertNotAlmostEqual(widths[0], widths[1], places=2)
            self.assertAlmostEqual(widths[0], widths[2], places=5)
        finally:
            App.closeDocument(doc.Name)

    def test_f_chanter_geometry_changes_only_at_shifted_holes(self):
        projects = (
            ("chanter-F-archaic-round-back", "reference-v0.8.0.FCStd", "reference-v0.9.0.FCStd", (5,)),
            ("chanter-F-sharp-archaic-round-back", "reference-v0.1.0.FCStd", "chanter-F-sharp-archaic-round-back.FCStd", (2, 5)),
        )
        for folder, baseline, candidate, changed_holes in projects:
            with self.subTest(project=folder):
                path = os.path.join(ROOT, folder)
                reference = App.openDocument(os.path.join(path, baseline))
                doc = App.openDocument(os.path.join(path, candidate))
                try:
                    old, new = reference.ChanterUnlabelled.Shape, doc.ChanterUnlabelled.Shape
                    tools = [o.getObject(f"Hole{i}").Shape for o in (reference, doc) for i in changed_holes]
                    if "sharp" in folder:
                        tools.append(doc.Undercut2.Shape)
                        tools.extend(o.TuningHole.Shape for o in (reference, doc))
                    else:
                        self.assertGreater(old.cut(new).Volume, 0.1)
                        self.assertLess(new.cut(old).Volume, 0.01)
                    cutters = tools[0].multiFuse(tools[1:]) if len(tools) > 1 else tools[0]
                    differences = (old.cut(new), new.cut(old))
                    delta = sum(shape.cut(cutters).Volume for shape in differences
                                if not shape.isNull() and shape.Volume > 1e-9)
                    self.assertLess(delta, 0.01)
                finally:
                    App.closeDocument(doc.Name)
                    App.closeDocument(reference.Name)

    def test_f_bell_extension_preserves_other_hole_positions(self):
        path = os.path.join(ROOT, "chanter-F-archaic-round-back")
        previous = App.openDocument(os.path.join(path, "reference-v0.9.0.FCStd"))
        current = App.openDocument(os.path.join(path, "reference-v0.10.0.FCStd"))
        try:
            a, b = previous.VarSet, current.VarSet
            old_length, new_length = a.pipe_len.Value, b.pipe_len.Value
            self.assertAlmostEqual(new_length - old_length, 3.0, places=6)
            for i in range(8):
                old_z = old_length * getattr(a, f"hole_{i}_pos")
                new_z = new_length * getattr(b, f"hole_{i}_pos")
                self.assertAlmostEqual(new_z - old_z, 2.0 if i == 2 else 3.0, places=6)
                self.assertAlmostEqual(getattr(a, f"hole_{i}_d").Value,
                                       getattr(b, f"hole_{i}_d").Value, places=6)
                self.assertAlmostEqual(getattr(a, f"hole_{i}_angle").Value,
                                       getattr(b, f"hole_{i}_angle").Value, places=6)
            self.assertAlmostEqual(current.TuningHole.Placement.Base.z - previous.TuningHole.Placement.Base.z,
                                   3.0, places=6)
            self.assertAlmostEqual(current.TuningHole.Radius.Value, previous.TuningHole.Radius.Value, places=6)
        finally:
            App.closeDocument(current.Name)
            App.closeDocument(previous.Name)

    def test_f_tuning_vent_moves_toward_bell_without_moving_playing_holes(self):
        path = os.path.join(ROOT, "chanter-F-archaic-round-back")
        previous = App.openDocument(os.path.join(path, "reference-v0.10.0.FCStd"))
        current = App.openDocument(os.path.join(path, "reference-v0.11.0.FCStd"))
        try:
            a, b = previous.VarSet, current.VarSet
            self.assertAlmostEqual(a.pipe_len.Value, b.pipe_len.Value, places=6)
            for i in range(8):
                for field in ("pos", "d", "angle"):
                    old = getattr(a, f"hole_{i}_{field}")
                    new = getattr(b, f"hole_{i}_{field}")
                    self.assertAlmostEqual(float(getattr(old, "Value", old)),
                                           float(getattr(new, "Value", new)), places=9)
            old, new = previous.TuningHole, current.TuningHole
            self.assertAlmostEqual(new.Placement.Base.z - old.Placement.Base.z, -3.0, places=6)
            self.assertAlmostEqual(new.Placement.Base.x, old.Placement.Base.x, places=6)
            self.assertAlmostEqual(new.Placement.Base.y, old.Placement.Base.y, places=6)
            self.assertEqual(new.Placement.Rotation, old.Placement.Rotation)
            self.assertAlmostEqual(new.Radius.Value, old.Radius.Value, places=6)
        finally:
            App.closeDocument(current.Name)
            App.closeDocument(previous.Name)

    def test_f_tuning_vent_is_2_5_mm_through_both_walls(self):
        path = os.path.join(ROOT, "chanter-F-archaic-round-back")
        previous = App.openDocument(os.path.join(path, "reference-v0.12.0.FCStd"))
        current = App.openDocument(os.path.join(path, "reference-v0.13.0.FCStd"))
        try:
            for name in ("TuningHole", "TuningHoleBack"):
                old, new = previous.getObject(name), current.getObject(name)
                self.assertEqual(old.Placement, new.Placement)
                self.assertAlmostEqual(new.Radius.Value, 1.25, places=6)
            solid = current.ChanterUnlabelled.Shape
            for y in (-10, -8, -6, 0, 6, 8, 9.9):
                self.assertFalse(solid.isInside(App.Vector(0, y, 3), 1e-7, True), y)
            old, new = previous.ChanterUnlabelled.Shape, solid
            self.assertLess(new.cut(old).Volume, 0.01)
            cutters = current.TuningHole.Shape.fuse(current.TuningHoleBack.Shape)
            self.assertLess(old.cut(new).cut(cutters).Volume, 0.01)
            self.assertGreater(old.cut(new).Volume, 0.1)
        finally:
            App.closeDocument(current.Name)
            App.closeDocument(previous.Name)

    def test_f_three_requested_hole_adjustments(self):
        path = os.path.join(ROOT, "chanter-F-archaic-round-back")
        previous = App.openDocument(os.path.join(path, "reference-v0.13.0.FCStd"))
        current = App.openDocument(os.path.join(path, "reference-v0.14.0.FCStd"))
        try:
            a, b = previous.VarSet, current.VarSet
            self.assertAlmostEqual(a.pipe_len.Value, b.pipe_len.Value, places=6)
            for i in range(8):
                old_z = a.pipe_len.Value * getattr(a, f"hole_{i}_pos")
                new_z = b.pipe_len.Value * getattr(b, f"hole_{i}_pos")
                self.assertAlmostEqual(new_z - old_z, {0: 2.0, 6: -1.5}.get(i, 0.0), places=6)
                self.assertAlmostEqual(getattr(b, f"hole_{i}_d").Value - getattr(a, f"hole_{i}_d").Value,
                                       1.0 if i == 2 else 0.0, places=6)
                self.assertAlmostEqual(getattr(b, f"hole_{i}_angle").Value,
                                       getattr(a, f"hole_{i}_angle").Value, places=6)
            for name in ("TuningHole", "TuningHoleBack"):
                old, new = previous.getObject(name), current.getObject(name)
                self.assertEqual(old.Placement, new.Placement)
                self.assertAlmostEqual(old.Radius.Value, new.Radius.Value, places=6)
            self.assertAlmostEqual(current.Undercut2.Radius2.Value * 2, 7.0, places=6)
            self.assertAlmostEqual(current.Undercut2.Radius1.Value - current.Undercut2.Radius2.Value,
                                   current.Undercut2.Height.Value, places=6)
            tools = [doc.getObject(name).Shape for doc in (previous, current)
                     for name in ("Hole0", "Hole2", "Hole6", "Undercut2", "UndercutLeadIn2")]
            cutters = tools[0].multiFuse(tools[1:])
            old, new = previous.ChanterUnlabelled.Shape, current.ChanterUnlabelled.Shape
            for change in (old.cut(new), new.cut(old)):
                if not change.isNull() and change.Volume > 1e-9:
                    self.assertLess(change.cut(cutters).Volume, 0.01)
        finally:
            App.closeDocument(current.Name)
            App.closeDocument(previous.Name)

    def test_f_sixth_top_hole_moves_one_mm_toward_reed(self):
        path = os.path.join(ROOT, "chanter-F-archaic-round-back")
        previous = App.openDocument(os.path.join(path, "reference-v0.14.0.FCStd"))
        current = App.openDocument(os.path.join(path, "reference-v0.15.0.FCStd"))
        try:
            a, b = previous.VarSet, current.VarSet
            self.assertAlmostEqual(a.pipe_len.Value, b.pipe_len.Value, places=6)
            for i in range(8):
                old_z = a.pipe_len.Value * getattr(a, f"hole_{i}_pos")
                new_z = b.pipe_len.Value * getattr(b, f"hole_{i}_pos")
                self.assertAlmostEqual(new_z - old_z, 1.0 if i == 1 else 0.0, places=6)
                self.assertAlmostEqual(getattr(a, f"hole_{i}_d").Value,
                                       getattr(b, f"hole_{i}_d").Value, places=6)
                self.assertAlmostEqual(getattr(a, f"hole_{i}_angle").Value,
                                       getattr(b, f"hole_{i}_angle").Value, places=6)
            for name in ("TuningHole", "TuningHoleBack"):
                old, new = previous.getObject(name), current.getObject(name)
                self.assertEqual(old.Placement, new.Placement)
                self.assertAlmostEqual(old.Radius.Value, new.Radius.Value, places=6)
            old, new = previous.ChanterUnlabelled.Shape, current.ChanterUnlabelled.Shape
            cutters = previous.Hole1.Shape.fuse(current.Hole1.Shape)
            for change in (old.cut(new), new.cut(old)):
                if not change.isNull() and change.Volume > 1e-9:
                    self.assertLess(change.cut(cutters).Volume, 0.01)
        finally:
            App.closeDocument(current.Name)
            App.closeDocument(previous.Name)

    def test_f_first_and_fifth_top_holes_lower_half_mm(self):
        path = os.path.join(ROOT, "chanter-F-archaic-round-back")
        previous = App.openDocument(os.path.join(path, "reference-v0.15.0.FCStd"))
        current = App.openDocument(os.path.join(path, "reference-v0.16.0.FCStd"))
        try:
            a, b = previous.VarSet, current.VarSet
            self.assertAlmostEqual(a.pipe_len.Value, b.pipe_len.Value, places=6)
            for i in range(8):
                old_z = a.pipe_len.Value * getattr(a, f"hole_{i}_pos")
                new_z = b.pipe_len.Value * getattr(b, f"hole_{i}_pos")
                self.assertAlmostEqual(new_z - old_z, -0.5 if i in (2, 6) else 0.0, places=6)
                self.assertAlmostEqual(getattr(a, f"hole_{i}_d").Value,
                                       getattr(b, f"hole_{i}_d").Value, places=6)
                self.assertAlmostEqual(getattr(a, f"hole_{i}_angle").Value,
                                       getattr(b, f"hole_{i}_angle").Value, places=6)
            for name in ("TuningHole", "TuningHoleBack"):
                old, new = previous.getObject(name), current.getObject(name)
                self.assertEqual(old.Placement, new.Placement)
                self.assertAlmostEqual(old.Radius.Value, new.Radius.Value, places=6)
            tools = [doc.getObject(name).Shape for doc in (previous, current)
                     for name in ("Hole2", "Hole6", "Undercut2", "UndercutLeadIn2")]
            cutters = tools[0].multiFuse(tools[1:])
            old, new = previous.ChanterUnlabelled.Shape, current.ChanterUnlabelled.Shape
            for change in (old.cut(new), new.cut(old)):
                if not change.isNull() and change.Volume > 1e-9:
                    self.assertLess(change.cut(cutters).Volume, 0.01)
        finally:
            App.closeDocument(current.Name)
            App.closeDocument(previous.Name)

    def test_f_smaller_tonic_hole_and_reed_entry_bevel(self):
        path = os.path.join(ROOT, "chanter-F-archaic-round-back")
        previous = App.openDocument(os.path.join(path, "reference-v0.16.0.FCStd"))
        current = App.openDocument(os.path.join(path, "chanter-F-archaic-round-back.FCStd"))
        try:
            self.assertAlmostEqual(current.Hole2.Radius.Value * 2, 6.0, places=6)
            for i in range(8):
                old, new = previous.getObject(f"Hole{i}"), current.getObject(f"Hole{i}")
                self.assertEqual(old.Placement, new.Placement)
                self.assertAlmostEqual(new.Radius.Value - old.Radius.Value,
                                       -0.5 if i == 2 else 0.0, places=6)
            length = current.VarSet.pipe_len.Value
            solid = current.ChanterUnlabelled.Shape
            for offset in (0.1, 0.5, 0.9):
                z = length - 1 + offset
                radius = 4 + offset
                for angle in range(0, 360, 45):
                    az = math.radians(angle)
                    for delta, inside in ((-0.02, False), (0.02, True)):
                        point = App.Vector((radius + delta) * math.cos(az),
                                           (radius + delta) * math.sin(az), z)
                        self.assertEqual(solid.isInside(point, 1e-7, True), inside)
            old = previous.ChanterUnlabelled.Shape
            tools = [doc.getObject(name).Shape for doc in (previous, current)
                     for name in ("Hole2", "Undercut2", "UndercutLeadIn2")]
            tools.append(current.ReedEntryBevel.Shape)
            allowed = tools[0].multiFuse(tools[1:])
            self.assertGreater(old.cut(solid).Volume, 0.1)
            self.assertGreater(solid.cut(old).Volume, 0.1)
            for change in (old.cut(solid), solid.cut(old)):
                self.assertLess(change.cut(allowed).Volume, 0.01)
        finally:
            App.closeDocument(current.Name)
            App.closeDocument(previous.Name)


if __name__ == "__main__":
    result = unittest.main(argv=["test_chanter_labels"], exit=False).result
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(0 if result.wasSuccessful() else 1)
