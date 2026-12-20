"""Проверки на искусственных участках без запросов к NGIS."""

import math
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import land
import mapbox_vector_tile
import update_land
from shapely.geometry import box, mapping


class ParcelTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for module in (land, update_land):
            cache = patch.object(module, "CACHE", self.root)
            cache.start()
            self.addCleanup(cache.stop)
        self.x, self.y = 22690, 12240
        self.now = 1800000000

    def tile(self, x, geometry, age=0):
        options = {"extents": land.EXTENT, "y_coord_down": True}
        data = mapbox_vector_tile.encode(
            {
                "name": "arcgis.land_plots",
                "features": [{"geometry": mapping(geometry)}],
            },
            default_options=options,
        )
        path = self.root / f"{x}-{self.y}.pbf"
        path.write_bytes(data)
        update_land.convert(path, x, self.y, self.now - age)

    def check(self, px, py):
        # Координаты берём в сетке векторного слоя, затем переводим в долготу и широту.
        lon = (self.x + px / land.EXTENT) * 360 / land.SIZE - 180
        k = 1 - 2 * (self.y + py / land.EXTENT) / land.SIZE
        lat = math.degrees(math.atan(math.sinh(math.pi * k)))
        return land.check(lat, lon, self.now)

    def test_polygon_and_buffer(self):
        self.tile(self.x, box(200, 300, 500, 600))
        self.assertEqual(self.check(350, 450)[0], "hit")
        self.assertEqual(self.check(530, 450)[0], "near")
        self.assertEqual(self.check(590, 450)[0], "clear")

    def test_neighbour_required_across_seam(self):
        self.tile(self.x, box(200, 300, 500, 600))
        x = land.EXTENT - 10
        self.assertEqual(self.check(x, 450)[0], "missing")
        self.tile(self.x + 1, box(5, 300, 200, 600))
        self.assertEqual(self.check(x, 450)[0], "near")
        self.tile(self.x + 1, box(500, 300, 900, 600), age=120)
        self.assertEqual(self.check(x, 450), ("clear", self.now - 120))
        self.tile(self.x + 1, box(500, 300, 900, 600), age=land.LIFETIME + 1)
        self.assertEqual(self.check(x, 450)[0], "stale")

    def test_integrity(self):
        self.tile(self.x, box(200, 300, 500, 600))
        path = self.root / land.filename(self.x, self.y)
        path.write_bytes(path.read_bytes()[:-1])
        self.assertEqual(self.check(800, 450)[0], "error")


if __name__ == "__main__":
    unittest.main()
