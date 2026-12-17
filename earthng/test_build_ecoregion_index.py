"""Offline tests for the coarse RESOLVE tile candidate index."""
import json
from pathlib import Path
import tempfile
import unittest

from build_ecoregion_index import build_index, candidates_at, write_index


def feature(eco_id, coords):
    return {"type": "Feature", "properties": {"ECO_ID": eco_id},
            "geometry": {"type": "Polygon", "coordinates": coords}}


class EcoregionTileIndexTests(unittest.TestCase):
    def setUp(self):
        self.source = {"type": "FeatureCollection", "features": [
            feature(10, [[[-123, 48], [-122, 48], [-122, 49], [-123, 49], [-123, 48]]]),
            feature(20, [[[170, -10], [179, -10], [179, 10], [170, 10], [170, -10]]]),
            # Antimeridian-spanning bbox must use conservative global fallback.
            feature(30, [[[-179, -5], [179, -5], [179, 5], [-179, 5], [-179, -5]]]),
        ]}

    def test_returns_local_and_global_candidates_without_false_negative(self):
        index = build_index(self.source, tile_degrees=5)
        self.assertIn(0, candidates_at(index, -122.5, 48.5))
        self.assertIn(1, candidates_at(index, 175, 0))
        self.assertIn(2, candidates_at(index, -50, 0))
        self.assertIn(2, index["global_candidates"])

    def test_invalid_geometry_is_reported_not_silently_repaired(self):
        source = {"type": "FeatureCollection", "features": [
            feature(99, [[[0, 0], [1, 1], [0, 1], [1, 0], [0, 0]]])
        ]}
        index = build_index(source)
        self.assertEqual(index["invalid_geometry_indices"], [0])
        self.assertIn(0, candidates_at(index, 0.5, 0.5))

    def test_build_is_deterministic_and_writes_atomically(self):
        first = build_index(self.source)
        second = build_index(self.source)
        self.assertEqual(first, second)
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "index.json"
            digest = write_index(first, output)
            self.assertEqual(len(digest), 64)
            self.assertEqual(json.loads(output.read_text()), first)
            self.assertFalse(output.with_name("index.json.tmp").exists())

    def test_rejects_bad_grid_and_out_of_range_query(self):
        with self.assertRaises(ValueError):
            build_index(self.source, tile_degrees=90)
        index = build_index(self.source)
        with self.assertRaises(ValueError):
            candidates_at(index, 181, 0)


if __name__ == "__main__":
    unittest.main()
