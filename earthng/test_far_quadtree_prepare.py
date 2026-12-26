"""Bounded EGM1 serialization and file-backed parsing tests."""
from pathlib import Path
import unittest

from lupa.luajit21 import LuaRuntime

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "mod/lua/ge/extensions/e2r/far_quadtree_prepare.lua"


class FarQuadtreePrepareTests(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(encoding="latin-1", unpack_returned_tuples=True)
        self.prepare = self.lua.execute(MODULE.read_text(encoding="utf-8"))

    def test_encode_emits_bounded_pieces_and_parse_file_reads_directly_to_ffi(self):
        result = self.lua.execute("""
          local ffi = require('ffi')
          local tile = {
            level = 5, x = 12, y = -3, vertexCount = 3, triangleCount = 1,
            positions = ffi.new('float[9]', {1, 2, 3, 4, 5, 6, 7, 8, 9}),
            normals = ffi.new('float[9]', {0, 0, 1, 0, 0, 1, 0, 0, 1}),
            planarUV = ffi.new('float[6]', {0, 0, 1, 0, 0, 1}),
            paletteUV = ffi.new('float[6]', {0.1, 0.2, 0.3, 0.4, 0.5, 0.6}),
            indices = ffi.new('uint32_t[3]', {0, 1, 2})
          }
          local chunks, total = require('ge/extensions/e2r/far_quadtree_prepare').encode(
            tile, {bounds = {100, 200, 356, 456}, zOrigin = 1000},
            {sink = 2, uvMode = 'planar'})
          assert(type(chunks) == 'table' and #chunks >= 1)
          local joined = table.concat(chunks)
          assert(#joined == total and joined:sub(1, 4) == 'EGM1')
          local at = 1
          local file = {read = function(_, count)
            if at > #joined then return nil end
            local piece = joined:sub(at, at + count - 1)
            at = at + #piece
            return piece
          end}
          local parsed, err = require('ge/extensions/e2r/far_quadtree_prepare').parseFile(
            file, {level = 5, x = 12, y = -3})
          assert(parsed, err)
          assert(parsed.prepared and parsed.vertexCount == 3 and parsed.triangleCount == 1)
          assert(math.abs(tonumber(parsed.positions[2]) - 1) < 1e-6)
          assert(math.abs(tonumber(parsed.uvs[2]) - 0) < 1e-6)
          assert(parsed.indices[2] == 1 and parsed.indices[3] == 2)
          return #chunks, total
        """)
        self.assertGreaterEqual(result[0], 1)
        self.assertEqual(result[1], 28 + 3 * 32 + 3 * 4)

    def test_parse_file_rejects_truncated_and_trailing_payloads(self):
        self.lua.execute("""
          local ffi = require('ffi')
          local tile = {
            level = 1, x = 0, y = 0, vertexCount = 3, triangleCount = 1,
            positions = ffi.new('float[9]', 0), normals = ffi.new('float[9]', 0),
            planarUV = ffi.new('float[6]', 0), paletteUV = ffi.new('float[6]', 0),
            indices = ffi.new('uint32_t[3]', {0, 1, 2})
          }
          local chunks = assert(require('ge/extensions/e2r/far_quadtree_prepare').encode(
            tile, {bounds = {0, 0, 10, 10}, zOrigin = 0}, {}))
          local bytes = table.concat(chunks)
          local function reader(data)
            local at = 1
            return {read = function(_, count)
              if at > #data then return nil end
              local part = data:sub(at, at + count - 1)
              at = at + #part
              return part
            end}
          end
          local parsed, err = require('ge/extensions/e2r/far_quadtree_prepare').parseFile(reader(bytes:sub(1, #bytes - 1)))
          assert(not parsed and err:find('truncated', 1, true))
          parsed, err = require('ge/extensions/e2r/far_quadtree_prepare').parseFile(reader(bytes .. 'x'))
          assert(not parsed and err:find('trailing', 1, true))
        """)
        

if __name__ == "__main__":
    unittest.main()
