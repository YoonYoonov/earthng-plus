"""Contract tests for the source-only WorldCover tile summary builder."""
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
import rasterio
from affine import Affine

from build_worldcover_tile_summaries import WorldCoverTileAggregator


class WorldCoverTileSummaryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.region = self.root / "region.json"
        self.region.write_text(json.dumps({
            "id": "test-region", "tileSize": 500,
            "frame": {"crs": "EPSG:32631", "origin": [500000, 5500000]},
        }), encoding="utf-8")
        self.raster = self.root / "worldcover.tif"
        values = np.zeros((50, 50), dtype=np.uint8)
        values[:, :25] = 10
        values[:25, 25:] = 20
        values[25:, 25:] = 80
        with rasterio.open(
            self.raster, "w", driver="GTiff", width=50, height=50, count=1,
            dtype="uint8", crs="EPSG:32631",
            transform=Affine(10, 0, 500000, 0, -10, 5500500), nodata=0,
        ) as ds:
            ds.write(values, 1)

    def tearDown(self):
        self.temp.cleanup()

    def test_class_fractions_and_nodata_coverage(self):
        aggregator = WorldCoverTileAggregator(self.region, [self.raster])
        try:
            result = aggregator.build([(0, 0)])
        finally:
            aggregator.close()
        tile = result["tiles"][0]
        self.assertEqual(tile["validPixelCount"], 1875)
        self.assertAlmostEqual(tile["validCoverage"], 0.75)
        self.assertAlmostEqual(tile["uncoveredOrNoDataCoverage"], 0.25)
        self.assertAlmostEqual(tile["classes"]["10"]["fractionOfTile"], 0.5)
        self.assertAlmostEqual(tile["classes"]["20"]["fractionOfTile"], 0.25)
        self.assertAlmostEqual(tile["classes"]["80"]["fractionOfTile"], 0.25)
        self.assertEqual(result["semantics"]["communityLabels"], "not assigned")

    def test_requires_projected_v2_frame(self):
        legacy = self.root / "legacy.json"
        legacy.write_text(json.dumps({
            "id": "legacy", "tileSize": 500,
            "geo": [0, 0, 30, 50, .00001, 0, 0, .00001],
        }), encoding="utf-8")
        with self.assertRaises(ValueError):
            WorldCoverTileAggregator(legacy, [self.raster])

    def test_rejects_duplicate_tile_indices(self):
        aggregator = WorldCoverTileAggregator(self.region, [self.raster])
        try:
            with self.assertRaises(ValueError):
                aggregator.build([(0, 0), (0, 0)])
        finally:
            aggregator.close()


if __name__ == "__main__":
    unittest.main()
