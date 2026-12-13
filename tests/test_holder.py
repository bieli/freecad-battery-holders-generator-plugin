"""Geometry tests. Run inside FreeCAD: see README.md."""

import math
import os
import sys
import tempfile
import unittest
from dataclasses import replace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import freecad  # noqa: E402

# Test this folder, even if FreeCAD already loaded an installed copy at startup.
freecad.__path__.insert(0, os.path.join(ROOT, "freecad"))
for name in [n for n in sys.modules if n.startswith("freecad.battery_holder")]:
    del sys.modules[name]

import FreeCAD as App  # noqa: E402

from freecad.battery_holder import holder, layout  # noqa: E402
from freecad.battery_holder.layout import STAGGERED, Params  # noqa: E402


def expected_volume(p):
    """Volume from first principles, independent of the shape builder."""
    x, y, z = layout.size(p)
    outline = x * y - (4 - math.pi) * p.corner_radius**2
    cells = p.columns * p.rows * math.pi / 4 * layout.hole_diameter(p) ** 2
    channels = len(layout.channel_centers(p)) * math.pi / 4 * p.channel_diameter**2
    return (outline - channels) * z - cells * p.height


class HolderTest(unittest.TestCase):
    def check(self, p):
        shape = holder.build_shape(p)
        self.assertTrue(shape.isValid())
        self.assertEqual(shape.ShapeType, "Solid")
        box = shape.BoundBox
        for got, want in zip((box.XLength, box.YLength, box.ZLength), layout.size(p)):
            self.assertAlmostEqual(got, want, places=4)
        want = expected_volume(p)
        self.assertAlmostEqual(shape.Volume / want, 1.0, places=6)
        return shape

    def test_default_matches_reference(self):
        p = Params()
        self.check(p)
        self.assertEqual(len(layout.cell_centers(p)), 9)
        self.assertEqual(len(layout.channel_centers(p)), 4)
        self.assertAlmostEqual(layout.hole_diameter(p), 18.4)

    def test_combinations(self):
        for cell in layout.CELLS:
            for kind in layout.LAYOUTS:
                for columns, rows in ((1, 1), (1, 4), (5, 1), (4, 3)):
                    for base in (False, True):
                        for channels in (True, False):
                            p = Params(cell_type=cell, layout=kind, columns=columns,
                                       rows=rows, base=base, channels=channels)
                            with self.subTest(p=p):
                                self.check(p)

    def test_corner_radius_limits(self):
        self.check(Params(corner_radius=0))
        self.check(Params(corner_radius=layout.max_corner_radius(Params())))
        self.check(Params(columns=1, rows=1, corner_radius=11.2))

    def test_channels_keep_clear_of_cells(self):
        for kind in layout.LAYOUTS:
            p = Params(layout=kind, columns=4, rows=4)
            p = replace(p, channel_diameter=layout.max_channel_diameter(p))
            needed = (layout.hole_diameter(p) + p.channel_diameter) / 2
            gaps = [math.dist(a, b) - needed for a in layout.channel_centers(p)
                    for b in layout.cell_centers(p)]
            self.assertAlmostEqual(min(gaps), layout.MIN_WALL)
            self.check(p)

    def test_walls_between_cells(self):
        for kind in layout.LAYOUTS:
            p = Params(layout=kind, columns=4, rows=4)
            centers = layout.cell_centers(p)
            nearest = min(math.dist(a, b) for i, a in enumerate(centers)
                          for b in centers[:i])
            self.assertAlmostEqual(nearest - layout.hole_diameter(p), p.wall)

    def test_bad_input_is_rejected(self):
        for bad in (
            dict(columns=0), dict(rows=21), dict(wall=0), dict(clearance=-1),
            dict(height=0), dict(base=True, base_thickness=0), dict(corner_radius=12),
            dict(channel_diameter=0), dict(channel_diameter=12),
            dict(layout=STAGGERED, channel_diameter=5),
        ):
            with self.subTest(bad=bad):
                self.assertTrue(layout.problems(Params(**bad)))
                with self.assertRaises(ValueError):
                    holder.build_shape(Params(**bad))

    def test_base_closes_cells_but_not_channels(self):
        plain = self.check(Params())
        p = Params(base=True, base_thickness=2.5)
        shape = self.check(p)
        self.assertAlmostEqual(plain.BoundBox.ZLength, 65)
        self.assertAlmostEqual(shape.BoundBox.ZLength, 67.5)
        for x, y in layout.cell_centers(p):
            self.assertTrue(shape.isInside(App.Vector(x, y, 1.25), 1e-6, False))
            self.assertFalse(shape.isInside(App.Vector(x, y, 2.6), 1e-6, False))
        for x, y in layout.channel_centers(p):
            self.assertFalse(shape.isInside(App.Vector(x, y, 1.25), 1e-6, False))

    def test_file_from_first_version_is_upgraded(self):
        # Files saved by 0.1.0 had a FloorThickness included in the height.
        for floor in (0, 2):
            doc = App.newDocument()
            obj = holder.create(doc)
            for name in ("Base", "BaseThickness"):
                obj.removeProperty(name)
            obj.addProperty("App::PropertyLength", "FloorThickness", "Holder")
            obj.FloorThickness = floor
            path = os.path.join(tempfile.mkdtemp(), "old.FCStd")
            doc.saveAs(path)
            App.closeDocument(doc.Name)
            doc = App.openDocument(path)
            obj = doc.Objects[0]
            self.assertNotIn("FloorThickness", obj.PropertiesList)
            p = holder.read_params(obj)
            self.assertEqual((p.base, p.height), (floor > 0, 65 - floor))
            obj.touch()
            doc.recompute()
            self.assertTrue(obj.isValid())
            self.assertAlmostEqual(obj.Shape.BoundBox.ZLength, 65)
            App.closeDocument(doc.Name)

    def test_object_updates_and_survives_save(self):
        doc = App.newDocument()
        obj = holder.create(doc)
        doc.recompute()
        self.assertTrue(obj.isValid())
        p = Params(cell_type="21700", layout=STAGGERED, columns=2, height=40,
                   base=True, base_thickness=3)
        holder.write_params(obj, p)
        doc.recompute()
        self.assertAlmostEqual(obj.Shape.Volume / expected_volume(p), 1, places=6)

        path = os.path.join(tempfile.mkdtemp(), "holder.FCStd")
        doc.saveAs(path)
        App.closeDocument(doc.Name)
        doc = App.openDocument(path)
        obj = doc.Objects[0]
        self.assertEqual(holder.read_params(obj), p)
        obj.Rows = 5
        doc.recompute()
        self.assertTrue(obj.isValid())
        self.assertAlmostEqual(
            obj.Shape.Volume / expected_volume(replace(p, rows=5)), 1, places=6)
        App.closeDocument(doc.Name)


suite = unittest.defaultTestLoader.loadTestsFromTestCase(HolderTest)
result = unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(suite)
sys.stdout.flush()
os._exit(0 if result.wasSuccessful() else 1)
