"""Contract tests for exact EarthNG game-tile geographic footprints."""
import math
import unittest

import pyproj
from shapely.geometry import Polygon

from vegetation_tile_grid import RegionGrid


class VegetationTileGridTests(unittest.TestCase):
    def test_projected_frame_matches_runtime_local_grid(self):
        crs = "EPSG:32636"
        origin = [324000.0, 5590000.0]
        grid = RegionGrid({
            "id": "test-region", "tileSize": 500,
            "frame": {"crs": crs, "origin": origin},
        })
        forward = pyproj.Transformer.from_crs("EPSG:4326", crs, always_xy=True)
        lon, lat = 30.5225, 50.4475
        x, y = forward.transform(lon, lat)
        expected = (math.floor((x-origin[0])/500), math.floor((y-origin[1])/500))
        ring = grid.tile_ring(*expected, edge_step_m=100)
        polygon = Polygon(ring)
        self.assertTrue(polygon.is_valid)
        self.assertGreater(polygon.area, 0.0)
        self.assertLess(polygon.area, 0.0001)
        centre = grid.geographic((expected[0]+0.5)*500, (expected[1]+0.5)*500)
        inverse = pyproj.Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
        actual = inverse.transform(origin[0]+(expected[0]+0.5)*500,
                                   origin[1]+(expected[1]+0.5)*500)
        self.assertAlmostEqual(centre[0], actual[0], delta=1e-10)
        self.assertAlmostEqual(centre[1], actual[1], delta=1e-10)

    def test_legacy_affine_matches_native_geographic_formula(self):
        geo = [0, 0, 30, 50, 0.00001, 0, 0, 0.00001]
        grid = RegionGrid({"id": "legacy", "tileSize": 500, "geo": geo})
        self.assertEqual(grid.geographic(1000, 2000), (30.01, 50.02))
        ring = grid.tile_ring(0, 0, 250)
        self.assertEqual(len(ring), 9)
        self.assertTrue(Polygon(ring).is_valid)

    def test_rejects_bad_frame_and_non_integer_tile_indices(self):
        with self.assertRaises(ValueError):
            RegionGrid({"id": "bad", "tileSize": 500,
                        "frame": {"crs": "EPSG:4326", "origin": [0, 0]}})
        grid = RegionGrid({"id": "legacy", "tileSize": 500,
                           "geo": [0, 0, 30, 50, .00001, 0, 0, .00001]})
        with self.assertRaises(ValueError):
            grid.tile_ring(True, 0)
        with self.assertRaises(ValueError):
            grid.tile_ring(0, 0, 0)

    def test_requires_native_tile_size(self):
        with self.assertRaises(ValueError):
            RegionGrid({"id": "wrong-grid", "tileSize": 1000,
                        "geo": [0, 0, 30, 50, .00001, 0, 0, .00001]})


if __name__ == "__main__":
    unittest.main()
