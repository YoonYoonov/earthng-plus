"""Contract tests for the standalone quadtree far-tile mesh builder."""
from pathlib import Path
import unittest

from lupa.luajit21 import LuaRuntime

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "mod/lua/ge/extensions/e2r/far_quadtree_mesh.lua"


class FarQuadtreeMeshTests(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.mesh_builder = self.lua.execute(MODULE.read_text(encoding="utf-8"))

    def test_flat_tile_emits_surface_and_four_skirt_edges(self):
        result = self.mesh_builder.build(self.lua.table_from({
            "x0": 0.0, "y0": 0.0, "size": 128.0, "cells": 4,
            "sampleHeight": self.lua.eval("function(x, y) return 25 end"),
            "material": "far_ground",
        }))
        self.assertEqual(result["triangleCount"], 64)
        self.assertEqual(result["vertexCount"], 57)
        self.assertEqual(result["skirt"], 8)
        self.assertEqual(result["error"], 0)
        self.assertEqual(result["mesh"]["material"], "far_ground")

    def test_reference_error_measures_surface_not_nearest_vertex(self):
        result = self.mesh_builder.build(self.lua.table_from({
            "x0": 0.0, "y0": 0.0, "size": 16.0, "cells": 4,
            "sampleHeight": self.lua.eval("function(x, y) return 0 end"),
            "sampleReference": self.lua.eval("function(x, y) return x * x + y * y end"),
        }))
        self.assertGreater(result["error"], 0)
        self.assertGreaterEqual(result["skirt"], result["error"])

    def test_sloped_plane_has_unit_normals_and_no_geometric_error(self):
        result = self.mesh_builder.build(self.lua.table_from({
            "x0": -32.0, "y0": 64.0, "size": 64.0, "cells": 8,
            "sampleHeight": self.lua.eval("function(x, y) return 0.25*x - 0.5*y + 10 end"),
            "sampleReference": self.lua.eval("function(x, y) return 0.25*x - 0.5*y + 10 end"),
        }))
        self.assertAlmostEqual(result["error"], 0.0, places=8)
        n = result["mesh"]["normals"][1]
        length = (n.x*n.x + n.y*n.y + n.z*n.z) ** 0.5
        self.assertAlmostEqual(length, 1.0, places=8)

    def test_invalid_missing_vertex_is_rejected(self):
        with self.assertRaises(Exception):
            self.mesh_builder.build(self.lua.table_from({
                "x0": 0.0, "y0": 0.0, "size": 8.0, "cells": 4,
                "sampleHeight": self.lua.eval("function(x, y) if x > 0 then return nil end return 1 end"),
            }))


if __name__ == "__main__":
    unittest.main()
