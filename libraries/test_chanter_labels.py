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

    def test_f_sharp_acoustic_geometry_is_preserved(self):
        folder = os.path.join(ROOT, "chanter-F-sharp-archaic-round-back")
        reference = App.openDocument(os.path.join(folder, "tested-reference.FCStd"))
        doc = App.openDocument(os.path.join(folder, "chanter-F-sharp-archaic-round-back.FCStd"))
        try:
            original, current = reference.Chanter.Shape, doc.ChanterUnlabelled.Shape
            delta = original.cut(current).Volume + current.cut(original).Volume
            self.assertLess(delta, 0.01)
        finally:
            App.closeDocument(doc.Name)
            App.closeDocument(reference.Name)


if __name__ == "__main__":
    result = unittest.main(argv=["test_chanter_labels"], exit=False).result
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(0 if result.wasSuccessful() else 1)
