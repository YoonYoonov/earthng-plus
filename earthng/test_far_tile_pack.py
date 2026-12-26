"""Tests for the versioned NextGen far-tile ZIP contract."""
import tempfile
import unittest
import zipfile

import numpy as np

import far_tile_pack as pack


def mesh():
    return {
        "positions": np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], dtype=float),
        "normals": np.array([[0, 0, 1]] * 3, dtype=float),
        "palette_uv": np.array([[0, 0], [1, 0], [0, 1]], dtype=float),
        "planar_uv": np.array([[0, 0], [1, 0], [0, 1]], dtype=float),
        "triangles": np.array([[0, 1, 2]], dtype=np.uint32),
        "z_origin": 120.0, "vertical_error": 0.1, "normal_error": 0.2,
        "skirt_depth": 2.0, "sink": 0.5,
    }


class FarTilePackTests(unittest.TestCase):
    def item(self, x=0, y=0, level=0):
        return {"level": level, "x": x, "y": y, "bounds": [x, y, x + 1, y + 1],
                "size": 1.0, "spacing": 0.25, "max_error": 0.5, "mesh": mesh()}

    def test_round_trip_manifest_and_binary_header(self):
        with tempfile.TemporaryFile() as tmp:
            with zipfile.ZipFile(tmp, "w") as archive:
                manifest = pack.append_tiles(archive, [self.item(1), self.item(0)])
            tmp.seek(0)
            with zipfile.ZipFile(tmp) as archive:
                checked = pack.validate_archive(archive)
                self.assertEqual(checked["tileCount"], 2)
                self.assertEqual([t["x"] for t in checked["tiles"]], [0, 1])
                path, payload = pack.encode_tile(0, 0, 0, mesh())
                self.assertEqual(archive.read(path), payload)
                self.assertEqual(manifest["schema"], pack.SCHEMA)

    def test_manifest_records_sorted_lod_levels_for_mixed_tiles(self):
        with tempfile.TemporaryFile() as tmp:
            with zipfile.ZipFile(tmp, "w") as archive:
                manifest = pack.append_tiles(archive, [self.item(0, 0, 6), self.item(0, 0, 4), self.item(1, 0, 5)])
            self.assertEqual(manifest["levels"], [4, 5, 6])
            self.assertEqual((manifest["minLevel"], manifest["maxLevel"]), (4, 6))
            tmp.seek(0)
            with zipfile.ZipFile(tmp) as archive:
                checked = pack.validate_archive(archive)
                self.assertEqual(checked["levels"], [4, 5, 6])

    def test_corrupt_tile_hash_is_rejected(self):
        with tempfile.TemporaryFile() as tmp:
            with zipfile.ZipFile(tmp, "w") as archive:
                pack.append_tiles(archive, [self.item()])
            tmp.seek(0)
            with zipfile.ZipFile(tmp) as archive:
                payload = archive.read(pack.tile_path(0, 0, 0))
                archive.close()
            with zipfile.ZipFile(tmp, "a") as archive:
                archive.writestr(pack.tile_path(0, 0, 0), payload + b"x")
            tmp.seek(0)
            with zipfile.ZipFile(tmp) as archive:
                with self.assertRaisesRegex(ValueError, "hash mismatch"):
                    pack.validate_archive(archive)

    def test_manifest_rejects_incorrect_declared_lod_levels(self):
        import json
        with tempfile.TemporaryFile() as tmp:
            with zipfile.ZipFile(tmp, "w") as archive:
                pack.append_tiles(archive, [self.item(level=4), self.item(1, 0, 5)])
            tmp.seek(0)
            with zipfile.ZipFile(tmp) as archive:
                members = {name: archive.read(name) for name in archive.namelist()}
            manifest = json.loads(members[pack.MANIFEST_PATH])
            manifest["levels"] = [4, 6]
            manifest["maxLevel"] = 6
            members[pack.MANIFEST_PATH] = json.dumps(manifest).encode("utf-8")
            with tempfile.TemporaryFile() as bad:
                with zipfile.ZipFile(bad, "w") as archive:
                    for name, payload in members.items():
                        archive.writestr(name, payload)
                bad.seek(0)
                with zipfile.ZipFile(bad) as archive:
                    with self.assertRaisesRegex(ValueError, "LOD level metadata"):
                        pack.validate_archive(archive)

    def test_invalid_indices_and_nonfinite_geometry_are_rejected(self):
        bad = mesh()
        bad["triangles"] = np.array([[0, 1, 3]], dtype=np.uint32)
        with self.assertRaisesRegex(ValueError, "missing vertex"):
            pack.encode_tile(0, 0, 0, bad)
        bad = mesh()
        bad["positions"][0, 0] = np.nan
        with self.assertRaisesRegex(ValueError, "non-finite"):
            pack.encode_tile(0, 0, 0, bad)

    def test_negative_triangle_indices_are_rejected_before_uint32_conversion(self):
        bad = mesh()
        bad["triangles"] = np.array([[0, -1, 2]], dtype=np.int64)
        with self.assertRaisesRegex(ValueError, "non-negative integers"):
            pack.encode_tile(0, 0, 0, bad)

    def test_fractional_and_overflow_triangle_indices_are_rejected(self):
        bad = mesh()
        bad["triangles"] = np.array([[0.0, 1.5, 2.0]], dtype=float)
        with self.assertRaisesRegex(ValueError, "non-negative integers"):
            pack.encode_tile(0, 0, 0, bad)
        bad["triangles"] = np.array([[0, 1, 2**32]], dtype=np.uint64)
        with self.assertRaisesRegex(ValueError, "uint32 range"):
            pack.encode_tile(0, 0, 0, bad)

    def test_duplicate_tile_keys_and_existing_manifest_are_rejected(self):
        with tempfile.TemporaryFile() as tmp:
            with zipfile.ZipFile(tmp, "w") as archive:
                with self.assertRaisesRegex(ValueError, "duplicate"):
                    pack.append_tiles(archive, [self.item(), self.item()])
            tmp.seek(0)
            with zipfile.ZipFile(tmp, "a") as archive:
                archive.writestr(pack.MANIFEST_PATH, b"{}")
                with self.assertRaisesRegex(ValueError, "already exists"):
                    pack.append_tiles(archive, [self.item()])


class SyntheticTerrain:
    def __init__(self):
        self.calls = []

    def sample(self, points, smooth=False):
        points = np.asarray(points, dtype=float)
        self.calls.append((points.copy(), smooth))
        z = 120.0 + 0.02 * points[:, 0] + 0.03 * points[:, 1]
        return z + (0.25 if smooth else 0.0)


class CapturingKernels:
    def __init__(self):
        self.args = None

    def far_local_mesh(self, elev, full, reference, origin, size, spacing, max_error, quantum=None):
        self.args = (elev.copy(), full.copy(), reference.copy(), origin, size, spacing, max_error, quantum)
        result = mesh()
        result["surface"] = full.copy()
        return result


class TerrainTileProducerTests(unittest.TestCase):
    def test_dem_sampler_builds_coarse_smooth_and_half_spacing_grids(self):
        terrain, kernels = SyntheticTerrain(), CapturingKernels()
        item = pack.build_terrain_tile(terrain, kernels, level=2, x=4, y=7,
                                       origin=(1000.0, 2000.0), size=256.0,
                                       max_error=0.75, samples=9, quantum=0.25)
        elev, full, reference, origin, size, spacing, error, quantum = kernels.args
        self.assertEqual(elev.shape, (9, 9))
        self.assertEqual(full.shape, (9, 9))
        self.assertEqual(reference.shape, (17, 17))
        self.assertEqual([call[1] for call in terrain.calls], [False, True, True])
        np.testing.assert_allclose(full - elev, 0.25)
        self.assertEqual((origin, size, spacing, error, quantum), ((1000.0, 2000.0), 256.0, 32.0, 0.75, 0.25))
        self.assertEqual(item["bounds"], [1000.0, 2000.0, 1256.0, 2256.0])

    def test_dem_producer_uses_two_pass_bounded_geometry_build(self):
        class CountingKernels(CapturingKernels):
            def __init__(self):
                super().__init__()
                self.builds = 0
            def far_local_mesh(self, *args, **kwargs):
                self.builds += 1
                return super().far_local_mesh(*args, **kwargs)

        kernels = CountingKernels()
        specs = [
            {"level": 1, "x": 0, "y": 0, "origin": (0.0, 0.0),
             "size": 64.0, "max_error": 1.0},
            {"level": 1, "x": 1, "y": 0, "origin": (64.0, 0.0),
             "size": 64.0, "max_error": 1.0},
        ]
        with tempfile.TemporaryFile() as tmp:
            with zipfile.ZipFile(tmp, "w") as archive:
                result = pack.build_and_append_terrain_tiles(
                    archive, SyntheticTerrain(), kernels, specs, samples=9)
                self.assertEqual(result["tileCount"], 2)
            tmp.seek(0)
            with zipfile.ZipFile(tmp) as archive:
                self.assertEqual(pack.validate_archive(archive)["tileCount"], 2)
        self.assertEqual(kernels.builds, 4)

    def test_seam_failure_happens_before_any_tile_is_written(self):
        class DiscontinuousKernels(CapturingKernels):
            def far_local_mesh(self, elev, full, reference, origin, size, spacing,
                               max_error, quantum=None):
                result = super().far_local_mesh(
                    elev, full, reference, origin, size, spacing, max_error, quantum)
                if origin[0] >= 64.0:
                    result["surface"] = result["surface"] + 10.0
                return result

        with tempfile.TemporaryFile() as tmp:
            with zipfile.ZipFile(tmp, "w") as archive:
                with self.assertRaisesRegex(ValueError, "seam.*differs"):
                    pack.build_and_append_terrain_tiles(
                        archive, SyntheticTerrain(), DiscontinuousKernels(),
                        [
                            {"level": 1, "x": 0, "y": 0, "origin": (0.0, 0.0),
                             "size": 64.0, "max_error": 0.1},
                            {"level": 1, "x": 1, "y": 0, "origin": (64.0, 0.0),
                             "size": 64.0, "max_error": 0.1},
                        ], samples=9)
                self.assertEqual(archive.namelist(), [])

    def test_dem_producer_writes_complete_versioned_tile_pack(self):
        terrain, kernels = SyntheticTerrain(), CapturingKernels()
        with tempfile.TemporaryFile() as tmp:
            with zipfile.ZipFile(tmp, "w") as archive:
                manifest = pack.build_and_append_terrain_tiles(
                    archive, terrain, kernels,
                    [{"level": 1, "x": 0, "y": 0, "origin": (0.0, 0.0),
                      "size": 64.0, "max_error": 1.0}],
                    samples=9)
            tmp.seek(0)
            with zipfile.ZipFile(tmp) as archive:
                checked = pack.validate_archive(archive)
                self.assertEqual(manifest["tileCount"], 1)
                self.assertEqual(checked["tiles"][0]["bounds"], [0.0, 0.0, 64.0, 64.0])

    def test_same_level_shared_edges_must_match(self):
        def item(x, y, surface):
            value = mesh()
            value["surface"] = np.asarray(surface, dtype=float)
            return {"level": 4, "x": x, "y": y,
                    "bounds": [x * 4.0, y * 4.0, (x + 1) * 4.0, (y + 1) * 4.0],
                    "max_error": 0.5, "mesh": value}
        left = np.tile(np.array([10.0, 11.0, 12.0]), (3, 1))
        right = np.tile(np.array([12.0, 13.0, 14.0]), (3, 1))
        report = pack.validate_tile_seams([item(0, 0, left), item(1, 0, right)])
        self.assertEqual(report["pairs"], 1)
        self.assertAlmostEqual(report["maxDifference"], 0.0)
        right[:, 0] += 1.0
        with self.assertRaisesRegex(ValueError, "seam.*differs"):
            pack.validate_tile_seams([item(0, 0, left), item(1, 0, right)])

    def test_shared_edge_coordinate_roundoff_is_normalized(self):
        left = np.zeros((3, 3))
        right = np.zeros((3, 3))
        a, b = mesh(), mesh()
        a["surface"], b["surface"] = left, right
        items = [
            {"level": 4, "bounds": [0.0, 0.0, 4.0, 4.0], "max_error": 0.1, "mesh": a},
            {"level": 4, "bounds": [4.0000001, 0.0, 8.0000001, 4.0], "max_error": 0.1, "mesh": b},
        ]
        report = pack.validate_tile_seams(items, tolerance=0.01)
        self.assertEqual(report["pairs"], 1)
        self.assertAlmostEqual(report["maxDifference"], 0.0)

    def test_mixed_lod_seam_requires_skirts_deeper_than_edge_mismatch(self):
        a, b = mesh(), mesh()
        a["surface"] = np.zeros((3, 3))
        b["surface"] = np.zeros((3, 3))
        b["surface"][:, 0] = 0.2
        a["skirt_depth"] = b["skirt_depth"] = 0.1
        items = [
            {"level": 1, "bounds": [0.0, 0.0, 4.0, 4.0], "max_error": 0.5, "mesh": a},
            {"level": 0, "bounds": [4.0, 0.0, 8.0, 4.0], "max_error": 0.5, "mesh": b},
        ]
        with self.assertRaisesRegex(ValueError, "skirts"):
            pack.validate_tile_seams(items, tolerance=0.5)

    def test_pre_stitch_validation_skips_mixed_lod_but_checks_equal_lod(self):
        a, b = mesh(), mesh()
        a["surface"] = np.zeros((3, 3))
        b["surface"] = np.ones((3, 3)) * 3.0
        mixed = [
            {"level": 6, "bounds": [0.0, 0.0, 4.0, 4.0], "max_error": 0.1, "mesh": a},
            {"level": 5, "bounds": [4.0, 0.0, 6.0, 2.0], "max_error": 0.1, "mesh": b},
        ]
        report = pack.validate_tile_seams(mixed, same_level_only=True)
        self.assertEqual(report["pairs"], 0)
        mixed[1]["level"] = 6
        with self.assertRaisesRegex(ValueError, "seam.*differs"):
            pack.validate_tile_seams(mixed, same_level_only=True)

    def test_mixed_lod_edges_are_compared_at_union_of_sample_positions(self):
        coarse = np.tile(np.array([0.0, 2.0, 4.0])[:, None], (1, 3))
        fine = np.tile(np.array([0.0, 1.0, 2.0])[:, None], (1, 3))
        a, b = mesh(), mesh()
        a["surface"], b["surface"] = coarse, fine
        items = [
            {"level": 5, "bounds": [0.0, 0.0, 4.0, 4.0], "max_error": 1.0, "mesh": a},
            {"level": 4, "bounds": [4.0, 0.0, 6.0, 2.0], "max_error": 1.0, "mesh": b},
        ]
        report = pack.validate_tile_seams(items, tolerance=0.01)
        self.assertEqual(report["pairs"], 1)
        self.assertGreater(report["comparedSamples"], 2)

    def test_mixed_lod_edge_rejects_height_step(self):
        coarse, fine = np.zeros((3, 3)), np.ones((3, 3))
        a, b = mesh(), mesh()
        a["surface"], b["surface"] = coarse, fine
        items = [
            {"level": 5, "bounds": [0.0, 0.0, 4.0, 4.0], "max_error": 0.1, "mesh": a},
            {"level": 4, "bounds": [4.0, 0.0, 6.0, 2.0], "max_error": 0.1, "mesh": b},
        ]
        with self.assertRaisesRegex(ValueError, "seam.*differs"):
            pack.validate_tile_seams(items, tolerance=0.1)

    def test_dem_producer_rejects_bad_sample_grid_before_mesh_kernel(self):
        class BrokenTerrain:
            def sample(self, points, smooth=False):
                result = np.zeros(len(points))
                result[0] = np.nan
                return result
        kernels = CapturingKernels()
        with self.assertRaisesRegex(ValueError, "non-finite"):
            pack.build_terrain_tile(BrokenTerrain(), kernels, level=0, x=0, y=0,
                                    origin=(0.0, 0.0), size=64.0, max_error=1.0, samples=9)
        self.assertIsNone(kernels.args)


class CoveragePlannerTests(unittest.TestCase):
    def test_plans_aligned_tiles_for_negative_and_positive_coordinates(self):
        tiles = pack.plan_coverage_tiles([[-300.0, -10.0, 300.0, 300.0]], level=0)
        keys = {(tile["x"], tile["y"]) for tile in tiles}
        self.assertEqual(keys, {(-2, -1), (-1, -1), (0, -1), (1, -1),
                                (-2, 0), (-1, 0), (0, 0), (1, 0)})
        self.assertEqual(tiles, sorted(tiles, key=lambda tile: (tile["y"], tile["x"])))
        self.assertTrue(all(tile["origin"] == (tile["x"] * 256.0, tile["y"] * 256.0) for tile in tiles))

    def test_overlapping_coverage_boxes_are_deduplicated(self):
        tiles = pack.plan_coverage_tiles([[0, 0, 700, 700], [256, 256, 900, 900]], level=0)
        keys = [(tile["x"], tile["y"]) for tile in tiles]
        self.assertEqual(len(keys), len(set(keys)))

    def test_tile_limit_and_invalid_coverage_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "planning limit"):
            pack.plan_coverage_tiles([[0, 0, 10000, 10000]], level=0, max_tiles=2)
        with self.assertRaisesRegex(ValueError, "positive area"):
            pack.plan_coverage_tiles([[0, 0, 0, 100]], level=0)
        with self.assertRaisesRegex(ValueError, "level"):
            pack.plan_coverage_tiles([[0, 0, 100, 100]], level=10)


    def test_region_namespaces_and_part_records_round_trip(self):
        record = []
        with tempfile.TemporaryFile() as tmp:
            with zipfile.ZipFile(tmp, "w") as archive:
                item = {"level": 0, "x": 0, "y": 0, "bounds": [0, 0, 1, 1],
                        "size": 1.0, "spacing": 0.25, "max_error": 0.5, "mesh": mesh()}
                manifest = pack.append_tiles(archive, [item], namespace="north-region", record=record)
            tmp.seek(0)
            with zipfile.ZipFile(tmp) as archive:
                checked = pack.validate_archive(archive, namespace="north-region")
                self.assertEqual(checked["tileCount"], 1)
                self.assertTrue(checked["tiles"][0]["path"].startswith(
                    "earthng/far/v1/regions/north-region/tiles/"))
                self.assertEqual(manifest["tileCount"], 1)
                self.assertEqual([entry[0] for entry in record], ["deflated", "deflated"])
                self.assertNotIn(pack.MANIFEST_PATH, archive.namelist())

    def test_geographic_planner_uses_projected_world_anchor(self):
        class Frame:
            cx, cy = 1000.0, -500.0
            def local(self, lon, lat):
                return np.asarray(lon), np.asarray(lat)
        tiles = pack.plan_geographic_coverage(Frame(), [[-100.0, -100.0, 100.0, 100.0]], level=0)
        keys = {(tile["x"], tile["y"]) for tile in tiles}
        self.assertEqual(keys, {(3, -3), (4, -3), (3, -2), (4, -2)})
        self.assertEqual(tiles[0]["origin"], (-232.0, -268.0))
        self.assertEqual(tiles[0]["size"], 256.0)


if __name__ == "__main__":
    unittest.main()
