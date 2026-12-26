"""Contract tests for the BeamNG.Earth-derived far quadtree selector."""
from pathlib import Path
import math
import unittest

from lupa.luajit21 import LuaRuntime

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "mod/lua/ge/extensions/e2r/far_quadtree.lua"


class FarQuadtreeTests(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.globals().package.path = str(ROOT / "mod/lua/?.lua") + ";" + str(ROOT / "mod/lua/?/init.lua") + ";" + self.lua.globals().package.path
        self.q = self.lua.execute(MODULE.read_text(encoding="utf-8"))

    def test_selection_tiles_cover_square_once_without_overlap(self):
        tiles, _ = self.q.select(1234.0, -987.0, self.lua.table_from({
            "radius": 12000.0, "max_level": 6, "min_level": -2
        }))
        ok, x, y, count = self.q.validateCoverage(tiles, 1234.0, -987.0, 12000.0, 31)
        self.assertTrue(ok, (x, y, count))
        self.assertGreater(len(tiles), 0)

    def test_near_field_reaches_reference_exact_levels(self):
        tiles, _ = self.q.select(0.0, 0.0, self.lua.table_from({
            "radius": 1000.0, "max_level": 5, "min_level": -2
        }))
        at_origin = [t for t in tiles if t.x0 <= 0 < t.x1 and t.y0 <= 0 < t.y1]
        self.assertEqual(len(at_origin), 1)
        self.assertEqual(at_origin[0].level, -2)

    def test_previous_refinement_uses_hysteresis_band(self):
        # L1's nominal switch distance is 1536 m; a previously refined node stays split
        # through 1.25x that distance.
        previous = self.lua.table()
        previous["1_0_0"] = True
        tiles, refined = self.q.select(2000.0, 1000.0, self.lua.table_from({
            "radius": 4000.0, "max_level": 1, "min_level": 0,
            "previous_refined": previous
        }))
        self.assertTrue(refined["1_0_0"])

    def test_horizon_culls_low_flat_ground_but_keeps_high_mountain(self):
        low, _ = self.q.select(0.0, 0.0, self.lua.table_from({
            "radius": 120000.0, "max_level": 9, "min_level": 0,
            "horizon": self.lua.table_from({
                "eye_height": 2.0, "minimum": 80000.0,
                "zmax": self.lua.eval("function(l, i, j) return 0 end")
            })
        }))
        high, _ = self.q.select(0.0, 0.0, self.lua.table_from({
            "radius": 120000.0, "max_level": 9, "min_level": 0,
            "horizon": self.lua.table_from({
                "eye_height": 2.0, "minimum": 80000.0,
                "zmax": self.lua.eval("function(l, i, j) return 3000 end")
            })
        }))
        self.assertLess(len(low), len(high))
        self.assertTrue(any(t.distance > 80000 for t in high))

    def test_horizon_geometry_uses_refraction_adjusted_earth_radius(self):
        expected = math.sqrt(2 * (6371000 / (1 - .13)) * 2)
        self.assertAlmostEqual(self.q.horizonDistance(2.0), expected, places=6)
        self.assertGreater(self.q.horizonRadius(2.0, 3000.0), 200000.0)


    def test_adjacent_lods_are_balanced_when_child_tiles_exist(self):
        tiles = self.lua.table_from([
            self.lua.table_from({"level": 3, "i": 0, "j": 0, "key": "3_0_0",
                "x0": 0, "y0": 0, "x1": 2048, "y1": 2048, "size": 2048, "distance": 0}),
            self.lua.table_from({"level": 1, "i": 2, "j": 0, "key": "1_2_0",
                "x0": 1024, "y0": 0, "x1": 1536, "y1": 512, "size": 512, "distance": 0}),
        ])
        has_tile = self.lua.eval("function(level, x, y) return level == 2 end")
        balanced, stats = self.q.balance(tiles, has_tile, 0, 0)
        self.assertEqual(stats.refined, 1)
        self.assertEqual(stats.unresolved, 0)
        self.assertEqual(len(balanced), 5)
        levels = [balanced[i].level for i in range(1, len(balanced) + 1)]
        self.assertTrue(all(abs(levels[i] - levels[j]) <= 1
            for i in range(len(levels)) for j in range(i + 1, len(levels))
            if self.lua.eval("function(a,b) return a.x1 == b.x0 or b.x1 == a.x0 or a.y1 == b.y0 or b.y1 == a.y0 end")(
                balanced[i+1], balanced[j+1])))

    def test_unavailable_children_leave_original_coarse_tile_untouched(self):
        tiles = self.lua.table_from([
            self.lua.table_from({"level": 3, "i": 0, "j": 0, "key": "3_0_0",
                "x0": 0, "y0": 0, "x1": 2048, "y1": 2048, "size": 2048, "distance": 0}),
            self.lua.table_from({"level": 1, "i": 2, "j": 0, "key": "1_2_0",
                "x0": 1024, "y0": 0, "x1": 1536, "y1": 512, "size": 512, "distance": 0}),
        ])
        has_tile = self.lua.eval("function(level, x, y) return level == 2 and not (x == 1 and y == 1) end")
        balanced, stats = self.q.balance(tiles, has_tile, 0, 0)
        self.assertEqual(len(balanced), 2)
        self.assertEqual(balanced[1].level, 3)
        self.assertGreater(stats.unresolved, 0)

if __name__ == "__main__":
    unittest.main()
