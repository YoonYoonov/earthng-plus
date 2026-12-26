"""Tests for manifest indexing and bounded EGFT tile streaming plans."""
from pathlib import Path
import unittest

from lupa.luajit21 import LuaRuntime


ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "mod/lua/ge/extensions/e2r/far_quadtree_stream.lua"


class FarQuadtreeStreamTests(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(encoding="latin-1", unpack_returned_tuples=True)
        self.lua.execute("""
          package.preload['ge.extensions.e2r.far_quadtree'] = function()
            return dofile(...)
          end
        """.replace("dofile(...)", "dofile(" + repr(str(ROOT / "mod/lua/ge/extensions/e2r/far_quadtree.lua")) + ")"))
        self.lua.execute("""
          package.preload['ge.extensions.e2r.far_tile_pack'] = function()
            return {tilePath = function(descriptor, level, x, y)
              return '/earthng/countries/ua/far/v1/regions/' .. descriptor.id ..
                '/tiles/' .. level .. '/' .. x .. '/' .. y .. '.egft'
            end}
          end
        """)
        self.stream = self.lua.execute(MODULE.read_text(encoding="utf-8"))
        self.descriptor = self.lua.table_from({
            "id": "test-region",
            "manifest": "/earthng/countries/ua/regions/test-region/manifest.json",
            "farQuadtree": self.lua.table_from({
                "schema": "earthng-far-quadtree-v1", "level": 2,
                "levels": self.lua.table_from([2]), "minLevel": 2, "maxLevel": 2,
                "gridAnchor": self.lua.table_from([512, -256]),
            }),
        })

    def manifest(self):
        records = []
        for x, y in [(2, -1), (3, -1), (2, 0), (3, 0)]:
            records.append(self.lua.table_from({
                "level": 2, "x": x, "y": y,
                "path": f"earthng/countries/ua/far/v1/regions/test-region/tiles/2/{x}/{y}.egft",
                "bounds": self.lua.table_from([x * 1024, y * 1024, (x + 1) * 1024, (y + 1) * 1024]),
                "zOrigin": 100,
            }))
        return self.lua.table_from({
            "schema": "earthng-far-quadtree-v1", "formatVersion": 1,
            "tileCount": len(records), "tiles": self.lua.table_from(records),
        })

    def test_builds_index_and_maps_region_camera_to_projected_world(self):
        index, error = self.stream.buildIndex(self.descriptor, self.manifest())
        self.assertIsNone(error)
        selected, stats = self.stream.selectAvailable(index, 1800, 768, self.lua.table_from({"radius": 200}))
        self.assertEqual((stats.worldX, stats.worldY), (2312, 512))
        self.assertGreater(stats.availableCount, 0)
        self.assertEqual(stats.missing, 0)

    def test_never_requests_lods_absent_from_single_level_export(self):
        index, error = self.stream.buildIndex(self.descriptor, self.manifest())
        self.assertIsNone(error)
        selected, stats = self.stream.selectAvailable(index, 0, 0, self.lua.table_from({"radius": 9000}))
        self.assertEqual(stats.candidateCount, stats.availableCount + stats.missing)
        self.assertTrue(all(tile.level == 2 for tile in selected))

    def test_selects_adaptively_across_multiple_exported_levels(self):
        descriptor = self.descriptor
        descriptor.farQuadtree.level = 4
        descriptor.farQuadtree.levels = self.lua.table_from([4, 5, 6])
        descriptor.farQuadtree.minLevel = 4
        descriptor.farQuadtree.maxLevel = 6
        records = []
        # A complete synthetic patch at all three LODs, using the same projected lattice.
        for level in (4, 5, 6):
            size = 256 * (2 ** level)
            for x in range(-10, 11):
                for y in range(-10, 11):
                    records.append(self.lua.table_from({
                        "level": level, "x": x, "y": y,
                        "path": f"earthng/countries/ua/far/v1/regions/test-region/tiles/{level}/{x}/{y}.egft",
                        "bounds": self.lua.table_from([x*size, y*size, (x+1)*size, (y+1)*size]),
                        "zOrigin": 100,
                    }))
        manifest = self.lua.table_from({
            "schema": "earthng-far-quadtree-v1", "formatVersion": 1,
            "tileCount": len(records), "tiles": self.lua.table_from(records),
            "levels": self.lua.table_from([4, 5, 6]), "minLevel": 4, "maxLevel": 6,
        })
        index, error = self.stream.buildIndex(descriptor, manifest)
        self.assertIsNone(error)
        selected, stats = self.stream.selectAvailable(index, 0, 0, self.lua.table_from({"radius": 120000}))
        self.assertGreater(stats.availableCount, 0)
        levels = {tile.level for tile in selected}
        self.assertGreaterEqual(len(levels), 2)
        self.assertTrue(levels.issubset({4, 5, 6}))

    def test_keeps_complete_parent_when_child_coverage_is_partial(self):
        descriptor = self.descriptor
        descriptor.farQuadtree.level = 5
        descriptor.farQuadtree.levels = self.lua.table_from([5, 6])
        descriptor.farQuadtree.minLevel = 5
        descriptor.farQuadtree.maxLevel = 6
        size = 256 * (2 ** 6)
        records = [self.lua.table_from({
            "level": 6, "x": 0, "y": 0,
            "path": "earthng/countries/ua/far/v1/regions/test-region/tiles/6/0/0.egft",
            "bounds": self.lua.table_from([0, 0, size, size]), "zOrigin": 100,
        })]
        # Three children are present, but the fourth is deliberately absent.
        child_size = size / 2
        for x, y in [(0, 0), (1, 0), (0, 1)]:
            records.append(self.lua.table_from({
                "level": 5, "x": x, "y": y,
                "path": f"earthng/countries/ua/far/v1/regions/test-region/tiles/5/{x}/{y}.egft",
                "bounds": self.lua.table_from([x*child_size, y*child_size, (x+1)*child_size, (y+1)*child_size]),
                "zOrigin": 100,
            }))
        manifest = self.lua.table_from({
            "schema": "earthng-far-quadtree-v1", "formatVersion": 1,
            "tileCount": len(records), "tiles": self.lua.table_from(records),
            "levels": self.lua.table_from([5, 6]), "minLevel": 5, "maxLevel": 6,
        })
        index, error = self.stream.buildIndex(descriptor, manifest)
        self.assertIsNone(error)
        selected, stats = self.stream.selectAvailable(index, 0, 0, self.lua.table_from({"radius": 1000}))
        self.assertTrue(any(tile.level == 6 and tile.i == 0 and tile.j == 0 for tile in selected))
        self.assertFalse(any(tile.level == 5 for tile in selected))

    def test_sparse_region_descends_to_present_children_and_ignores_outside_pack(self):
        descriptor = self.descriptor
        descriptor.farQuadtree.level = 5
        descriptor.farQuadtree.levels = self.lua.table_from([5, 6])
        descriptor.farQuadtree.minLevel = 5
        descriptor.farQuadtree.maxLevel = 6
        records = []
        # The L6 parent is absent, but three L5 children belong to this regional pack.
        for x, y in [(0, 0), (1, 0), (0, 1)]:
            records.append(self.lua.table_from({
                "level": 5, "x": x, "y": y,
                "path": f"earthng/countries/ua/far/v1/regions/test-region/tiles/5/{x}/{y}.egft",
                "bounds": self.lua.table_from([x*8192, y*8192, (x+1)*8192, (y+1)*8192]),
                "zOrigin": 100,
            }))
        manifest = self.lua.table_from({
            "schema": "earthng-far-quadtree-v1", "formatVersion": 1,
            "tileCount": len(records), "tiles": self.lua.table_from(records),
            "levels": self.lua.table_from([5, 6]), "minLevel": 5, "maxLevel": 6,
        })
        index, error = self.stream.buildIndex(descriptor, manifest)
        self.assertIsNone(error)
        selected, stats = self.stream.selectAvailable(index, 0, 0, self.lua.table_from({"radius": 80000}))
        self.assertEqual(stats.missing, 0)
        self.assertEqual(stats.availableCount, 3)
        self.assertEqual({tile.level for tile in selected}, {5})
        self.assertEqual({(tile.i, tile.j) for tile in selected}, {(0, 0), (1, 0), (0, 1)})

    def test_rejects_manifest_level_list_mismatch(self):
        descriptor = self.descriptor
        descriptor.farQuadtree.levels = self.lua.table_from([2])
        manifest = self.manifest()
        manifest.levels = self.lua.table_from([1])
        manifest.minLevel, manifest.maxLevel = 1, 1
        index, error = self.stream.buildIndex(descriptor, manifest)
        self.assertIsNone(index)
        self.assertIn("LOD levels do not match", error)

    def test_rejects_duplicate_or_misnamespaced_records(self):
        manifest = self.manifest()
        manifest.tiles[2] = manifest.tiles[1]
        index, error = self.stream.buildIndex(self.descriptor, manifest)
        self.assertIsNone(index)
        self.assertIn("duplicate", error)

        manifest = self.manifest()
        manifest.tiles[1].path = "wrong/path.egft"
        index, error = self.stream.buildIndex(self.descriptor, manifest)
        self.assertIsNone(index)
        self.assertIn("namespace", error)

    def test_bounded_queue_prioritizes_near_tiles_and_avoids_pending_duplicates(self):
        selected = self.lua.table_from([
            self.lua.table_from({"key": "far", "distance": 900}),
            self.lua.table_from({"key": "near", "distance": 10}),
            self.lua.table_from({"key": "middle", "distance": 100}),
        ])
        cache = self.lua.table_from({"old": True})
        pending = self.lua.table_from({"middle": True})
        plan = self.stream.planQueue(selected, cache, pending, self.lua.table_from({"create": 1, "remove": 1}))
        self.assertEqual(plan.create[1].key, "near")
        self.assertEqual(plan.queuedCreate, 1)
        self.assertEqual(plan.remove[1], "old")
        self.assertEqual(plan.queuedRemove, 0)

    def test_queue_does_not_remove_desired_or_cached_tiles(self):
        selected = self.lua.table_from([self.lua.table_from({"key": "keep", "distance": 1})])
        cache = self.lua.table_from({"keep": True, "stale": True})
        plan = self.stream.planQueue(selected, cache, self.lua.table(), self.lua.table_from({"create": 4, "remove": 4}))
        self.assertEqual(len(plan.create), 0)
        self.assertEqual(len(plan.remove), 1)
        self.assertEqual(plan.remove[1], "stale")


if __name__ == "__main__":
    unittest.main()
