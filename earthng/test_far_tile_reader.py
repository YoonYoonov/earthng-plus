"""Binary contract tests for the LuaJIT EGFT far-tile reader."""
from pathlib import Path
import struct
import unittest

from lupa.luajit21 import LuaRuntime


ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "mod/lua/ge/extensions/e2r/far_tile_pack.lua"


def payload(*, level=4, x=-2, y=7, indices=(0, 1, 2), trailing=b""):
    header = struct.pack("<4sHHiiiii", b"EGFT", 1, 0, level, x, y, 3, 1)
    arrays = struct.pack(
        "<30f3I",
        0, 0, 10,  1, 0, 10,  0, 1, 10,       # positions
        0, 0, 1,   0, 0, 1,   0, 0, 1,        # normals
        0, 0,      1, 0,      0, 1,           # palette UV
        0, 0,      1, 0,      0, 1,           # planar UV
        *indices,
    )
    return header + arrays + trailing


class FarTileReaderTests(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(encoding="latin-1", unpack_returned_tuples=True)
        self.reader = self.lua.execute(MODULE.read_text(encoding="utf-8"))
        self.parse = self.lua.eval(
            "function(reader, data) local tile, err = reader.parse(data); return tile, err end"
        )

    def test_decodes_header_and_all_little_endian_arrays(self):
        tile, error = self.parse(self.reader, payload().decode("latin-1"))
        self.assertIsNone(error)
        self.assertEqual((tile.level, tile.x, tile.y), (4, -2, 7))
        self.assertEqual((tile.vertexCount, tile.triangleCount), (3, 1))
        self.assertAlmostEqual(tile.positions[2], 10.0)
        self.assertAlmostEqual(tile.normals[2], 1.0)
        self.assertAlmostEqual(tile.paletteUV[2], 1.0)
        self.assertAlmostEqual(tile.planarUV[5], 1.0)
        self.assertEqual([tile.indices[i] for i in range(3)], [0, 1, 2])

    def test_rejects_bad_version_trailing_bytes_and_out_of_range_indices(self):
        bad_version = bytearray(payload())
        bad_version[4] = 2
        tile, error = self.parse(self.reader, bytes(bad_version).decode("latin-1"))
        self.assertIsNone(tile)
        self.assertIn("version", error)
        tile, error = self.parse(self.reader, payload(trailing=b"x").decode("latin-1"))
        self.assertIsNone(tile)
        self.assertIn("trailing", error)
        tile, error = self.parse(self.reader, payload(indices=(0, 1, 3)).decode("latin-1"))
        self.assertIsNone(tile)
        self.assertIn("index", error)

    def test_builds_country_scoped_paths_from_region_descriptor(self):
        descriptor = self.lua.table_from({
            "manifest": "/earthng/countries/ua/regions/test-region/manifest.json",
            "id": "test-region",
        })
        self.assertEqual(
            self.reader.manifestPath(descriptor),
            "/earthng/countries/ua/far/v1/regions/test-region/manifest.json",
        )
        self.assertEqual(
            self.reader.tilePath(descriptor, 4, -2, 7),
            "/earthng/countries/ua/far/v1/regions/test-region/tiles/4/-2/7.egft",
        )

    def test_rejects_path_traversal_region_ids(self):
        descriptor = self.lua.table_from({
            "manifest": "/earthng/countries/ua/regions/../manifest.json",
            "id": "../outside",
        })
        path, error = self.reader.tilePath(descriptor, 0, 0, 0)
        self.assertIsNone(path)
        self.assertIn("safe id", error)


if __name__ == "__main__":
    unittest.main()
