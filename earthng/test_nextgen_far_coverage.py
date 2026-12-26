"""Independent DEM footprint and coverage-certificate tests for NextGen far terrain."""
import unittest

import far_tile_pack
from fast_sources import Terrain, dem_tiles


class LinearFrame:
    def local(self, lon, lat):
        return lon * 1000.0, lat * 1000.0

    def geographic(self, x, y):
        return x / 1000.0, y / 1000.0


class IdentityGeoFrame:
    def geo_bbox(self, rect):
        return tuple(rect)


class BaseDem:
    coarse = None

    def __init__(self, available):
        self.available = set(available)

    def has(self, x, y):
        return (x, y) in self.available


class NextGenFarCoverageTests(unittest.TestCase):
    def test_far_footprint_expands_content_bounds_independently(self):
        result = far_tile_pack.expand_geographic_coverage(
            LinearFrame(), [[10.0, 20.0, 11.0, 21.0]], radius=1000.0)
        self.assertEqual(len(result), 1)
        west, south, east, north = result[0]
        self.assertAlmostEqual(west, 9.0)
        self.assertAlmostEqual(south, 19.0)
        self.assertAlmostEqual(east, 12.0)
        self.assertAlmostEqual(north, 22.0)

    def test_far_footprint_rejects_empty_or_invalid_content_bounds(self):
        with self.assertRaisesRegex(ValueError, "nonempty"):
            far_tile_pack.expand_geographic_coverage(LinearFrame(), [])
        with self.assertRaisesRegex(ValueError, "positive area"):
            far_tile_pack.expand_geographic_coverage(
                LinearFrame(), [[10.0, 20.0, 10.0, 21.0]])

    def test_dem_index_adds_separate_buffer_without_mutating_osm_index(self):
        source = {"tiles": {"0_0": {"coverage": [-6.4, 53.2, -6.1, 53.4]}}}
        expanded = far_tile_pack.expand_dem_index(source, radius=80000.0, margin=20000.0)
        self.assertEqual(list(source["tiles"]), ["0_0"])
        self.assertIn("__nextgen_far_dem__", expanded["tiles"])
        self.assertEqual(expanded["tiles"]["0_0"], source["tiles"]["0_0"])
        west, south, east, north = expanded["tiles"]["__nextgen_far_dem__"]["coverage"]
        self.assertLess(west, -6.4)
        self.assertLess(south, 53.2)
        self.assertGreater(east, -6.1)
        self.assertGreater(north, 53.4)
        from pyproj import Geod
        geod = Geod(ellps="WGS84")
        _, _, west_distance = geod.inv(-6.4, 53.3, west, 53.3)
        _, _, east_distance = geod.inv(-6.1, 53.3, east, 53.3)
        self.assertGreaterEqual(abs(west_distance), 99_000.0)
        self.assertGreaterEqual(abs(east_distance), 99_000.0)

    def test_global_dem_buffer_covers_snapped_l9_tile_overhang(self):
        source = {"tiles": {"0_0": {"coverage": [-6.4, 53.2, -6.1, 53.4]}}}
        expanded = far_tile_pack.expand_dem_index(source)
        west, south, east, north = expanded["tiles"]["__nextgen_far_dem__"]["coverage"]
        from pyproj import Geod
        geod = Geod(ellps="WGS84")
        _, _, distance = geod.inv(-6.4, 53.3, west, 53.3)
        self.assertGreaterEqual(abs(distance), 229_000.0)
        self.assertLess(south, 53.2)
        self.assertGreater(east, -6.1)
        self.assertGreater(north, 53.4)

    def test_far_dem_footprint_rejects_beyond_mercator_polar_limit(self):
        source = {"tiles": {"polar": {"coverage": [-20.0, 84.9, -19.9, 85.0]}}}
        with self.assertRaisesRegex(ValueError, "beyond the global Mercator"):
            far_tile_pack.expand_dem_index(source)

    def test_terrain_coverage_requires_every_global_fallback_tile(self):
        bounds = (-6.4, 53.2, -6.1, 53.4)
        required = dem_tiles(bounds)
        base = BaseDem(required)
        terrain = Terrain.__new__(Terrain)
        terrain.frame = IdentityGeoFrame()
        terrain.coarse = base
        self.assertTrue(terrain.covers(bounds))
        base.available.remove(required[len(required) // 2])
        self.assertFalse(terrain.covers(bounds))

    def test_terrain_coverage_rejects_invalid_rectangles(self):
        terrain = Terrain.__new__(Terrain)
        terrain.frame = IdentityGeoFrame()
        terrain.coarse = BaseDem([])
        with self.assertRaisesRegex(ValueError, "positive"):
            terrain.covers([0.0, 0.0, 0.0, 1.0])


if __name__ == "__main__":
    unittest.main()
