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
        "vertical_error": 0.1, "normal_error": 0.2,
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

    def test_invalid_indices_and_nonfinite_geometry_are_rejected(self):
        bad = mesh()
        bad["triangles"] = np.array([[0, 1, 3]], dtype=np.uint32)
        with self.assertRaisesRegex(ValueError, "missing vertex"):
            pack.encode_tile(0, 0, 0, bad)
        bad = mesh()
        bad["positions"][0, 0] = np.nan
        with self.assertRaisesRegex(ValueError, "non-finite"):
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


if __name__ == "__main__":
    unittest.main()
