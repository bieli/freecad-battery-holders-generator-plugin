"""Geometry tests. Run inside FreeCAD: see README.md."""

import math
import os
import sys
import tempfile
import unittest
from dataclasses import replace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import freecad  # noqa: E402

freecad.__path__.insert(0, os.path.join(ROOT, "freecad"))

import FreeCAD as App  # noqa: E402

from freecad.battery_holder import holder, layout  # noqa: E402
from freecad.battery_holder.layout import STAGGERED, Params  # noqa: E402


def expected_volume(p):
    """Volume from first principles, independent of the shape builder."""
    x, y, z = layout.size(p)
    outline = x * y - (4 - math.pi) * p.corner_radius**2
    cells = p.columns * p.rows * math.pi / 4 * layout.hole_diameter(p) ** 2
    channels = len(layout.channel_centers(p)) * math.pi / 4 * p.channel_diameter**2
    return (outline - channels) * z - cells * (z - p.floor)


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
                    for floor in (0.0, 1.5):
                        for channels in (True, False):
                            p = Params(cell_type=cell, layout=kind, columns=columns,
                                       rows=rows, floor=floor, channels=channels)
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
            dict(height=0), dict(floor=65), dict(corner_radius=12),
            dict(channel_diameter=0), dict(channel_diameter=12),
            dict(layout=STAGGERED, channel_diameter=5),
        ):
            with self.subTest(bad=bad):
                self.assertTrue(layout.problems(Params(**bad)))
                with self.assertRaises(ValueError):
                    holder.build_shape(Params(**bad))

    def test_object_updates_and_survives_save(self):
        doc = App.newDocument()
        obj = holder.create(doc)
        doc.recompute()
        self.assertTrue(obj.isValid())
        p = Params(cell_type="21700", layout=STAGGERED, columns=2, floor=2, height=40)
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
