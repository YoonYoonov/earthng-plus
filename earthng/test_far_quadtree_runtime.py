"""Tests for converting EGFT geometry into the existing far.lua mesh contract."""
from pathlib import Path
import unittest

from lupa.luajit21 import LuaRuntime


ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "mod/lua/ge/extensions/e2r/far_quadtree_runtime.lua"


class FarQuadtreeRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(encoding="latin-1", unpack_returned_tuples=True)
        self.runtime = self.lua.execute(MODULE.read_text(encoding="utf-8"))
        self.fixture = self.lua.eval("""
          function()
            local ffi = require('ffi')
            local p = ffi.new('float[9]', {1, 2, 3, 4, 5, 6, 7, 8, 9})
            local n = ffi.new('float[9]', {0, 0, 1, 0, 0, 1, 0, 0, 1})
            local puv = ffi.new('float[6]', {0.1, 0.2, 0.3, 0.4, 0.5, 0.6})
            local tuv = ffi.new('float[6]', {0, 0, 1, 0, 0, 1})
            local idx = ffi.new('uint32_t[3]', {0, 1, 2})
            return {
              vertexCount = 3, triangleCount = 1,
              positions = p, normals = n, paletteUV = puv, planarUV = tuv, indices = idx
            }
          end
        """)
        self.record = self.lua.table_from({
            "bounds": self.lua.table_from([100, 200, 356, 456]),
            "zOrigin": 1000,
        })

    def test_reconstructs_tile_local_xy_and_region_origin(self):
        result, error = self.runtime.toMesh(self.fixture(), self.record)
        self.assertIsNone(error)
        mesh = result.mesh
        self.assertEqual((mesh.verts[1].x, mesh.verts[1].y, mesh.verts[1].z), (1, 2, 1003))
        self.assertEqual((mesh.verts[3].x, mesh.verts[3].y, mesh.verts[3].z), (7, 8, 1009))
        self.assertEqual((result.position[1], result.position[2]), (100, 200))
        self.assertEqual(result.triangleCount, 1)

    def test_projected_grid_anchor_places_mesh_in_active_region_frame(self):
        opts = self.lua.table_from({
            "anchorX": 100, "anchorY": 200,
            "uvAt": self.lua.eval("function(x, y) return x / 1000, y / 1000 end"),
        })
        result, error = self.runtime.toMesh(self.fixture(), self.record, opts)
        self.assertIsNone(error)
        self.assertEqual((result.position[1], result.position[2]), (0, 0))
        self.assertEqual((result.mesh.verts[1].x, result.mesh.verts[1].y), (1, 2))
        self.assertAlmostEqual(result.mesh.uvs[1].u, 0.001)
        self.assertAlmostEqual(result.mesh.uvs[1].v, 0.002)

    def test_applies_explicit_sink_and_selects_uv_channel(self):
        opts = self.lua.table_from({"sink": 2.5, "uvMode": "palette", "material": "testMaterial"})
        result, error = self.runtime.toMesh(self.fixture(), self.record, opts)
        self.assertIsNone(error)
        self.assertAlmostEqual(result.mesh.verts[1].z, 1000.5)
        self.assertAlmostEqual(result.mesh.uvs[1].u, 0.1)
        self.assertEqual(result.mesh.material, "testMaterial")

    def test_region_colour_uv_transform_overrides_tile_local_uvs(self):
        opts = self.lua.table_from({
            "uvAt": self.lua.eval("function(x, y) return x / 1000, y / 1000 end")
        })
        result, error = self.runtime.toMesh(self.fixture(), self.record, opts)
        self.assertIsNone(error)
        self.assertAlmostEqual(result.mesh.uvs[1].u, 0.101)
        self.assertAlmostEqual(result.mesh.uvs[1].v, 0.202)

    def test_rejects_failed_region_colour_uv_transform(self):
        opts = self.lua.table_from({
            "uvAt": self.lua.eval("function() error('no texture transform') end")
        })
        result, error = self.runtime.toMesh(self.fixture(), self.record, opts)
        self.assertIsNone(result)
        self.assertIn("UV transform failed", error)

    def test_faces_use_zero_based_corner_indices(self):
        result, error = self.runtime.toMesh(self.fixture(), self.record)
        self.assertIsNone(error)
        faces = result.mesh.faces
        self.assertEqual([faces[i].v for i in range(1, 4)], [0, 1, 2])
        self.assertEqual([faces[i].n for i in range(1, 4)], [0, 1, 2])
        self.assertEqual([faces[i].u for i in range(1, 4)], [0, 1, 2])

    def test_rejects_bad_bounds_uv_mode_and_indices(self):
        bad_record = self.lua.table_from({"bounds": self.lua.table_from([0, 0, 0, 1]), "zOrigin": 0})
        result, error = self.runtime.toMesh(self.fixture(), bad_record)
        self.assertIsNone(result)
        self.assertIn("bounds", error)

        bad_opts = self.lua.table_from({"uvMode": "unknown"})
        result, error = self.runtime.toMesh(self.fixture(), self.record, bad_opts)
        self.assertIsNone(result)
        self.assertIn("UV mode", error)

        tile = self.fixture()
        tile.indices[2] = 9
        result, error = self.runtime.toMesh(tile, self.record)
        self.assertIsNone(result)
        self.assertIn("index", error)


if __name__ == "__main__":
    unittest.main()
