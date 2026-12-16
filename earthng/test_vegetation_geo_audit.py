import struct
import tempfile
import unittest
from pathlib import Path

from vegetation_geo_audit import EKG1Grid, classify_point, dithered_class, regional_class


class ClimateGridTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        # Uniform Csb block (class 9) covering the 0..10 E, 0..10 N tile.
        width = height = 100
        payload = b"\x09" * (width * height)
        (self.root / "18_9.bin").write_bytes(b"EKG1" + struct.pack("<HH", width, height) + payload)
        self.grid = EKG1Grid(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_reads_ekg1_block_at_coordinate(self):
        self.assertEqual(self.grid.class_at(1.0, 1.0), 9)

    def test_dither_is_deterministic(self):
        self.assertEqual(dithered_class(self.grid, 1.0, 1.0), dithered_class(self.grid, 1.0, 1.0))

    def test_uniform_nonpolar_climate_survives_regional_filter(self):
        self.assertEqual(regional_class(self.grid, 1.0, 1.0, 9), 9)

    def test_point_flags_match_biome_predicates(self):
        result = classify_point(self.grid, 1.0, 1.0)
        self.assertEqual(result["regional_symbol"], "Csb")
        self.assertEqual(result["climate_group"], "mediterranean")
        self.assertFalse(result["west"])
        self.assertFalse(result["pacific_northwest"])
        self.assertFalse(result["australia"])
        self.assertTrue(result["palms"])  # Csb and abs(latitude) < 40

    def test_missing_block_returns_ocean_nodata(self):
        self.assertEqual(self.grid.class_at(40.0, 40.0), 0)


if __name__ == "__main__":
    unittest.main()
