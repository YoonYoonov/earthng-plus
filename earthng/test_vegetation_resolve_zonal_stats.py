import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
import rasterio
from affine import Affine
from shapely.geometry import box, mapping

from build_vegetation_resolve_zonal_stats import ResolveWorldCoverZonalAggregator


class ResolveWorldCoverZonalStatsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.region = self.root / "region.json"
        self.join = self.root / "join.json"
        self.raster = self.root / "worldcover.tif"
        self.output_crs = "EPSG:32610"
        self.region.write_text(json.dumps({
            "id": "test_region", "tileSize": 500,
            "frame": {"crs": self.output_crs, "origin": [500000, 0]},
        }), encoding="utf-8")
        data = np.zeros((50, 50), dtype=np.uint8)
        data[:, :25] = 10
        data[:, 25:] = 30
        with rasterio.open(
            self.raster, "w", driver="GTiff", height=50, width=50,
            count=1, dtype="uint8", crs=self.output_crs,
            transform=Affine(10, 0, 500000, 0, -10, 500), nodata=0,
        ) as ds:
            ds.write(data, 1)
        self.join.write_text(json.dumps(self.make_join()), encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def make_hit(self, eco_id, feature_index, polygon):
        return {
            "ecoId": eco_id, "featureIndex": feature_index,
            "intersectionAreaM2": polygon.area,
            "fractionOfTile": polygon.area / 250000,
            "intersectionCrs": self.output_crs,
            "intersectionGeometry": mapping(polygon),
        }

    def make_join(self):
        left = box(500000, 0, 500250, 500)
        right = box(500250, 0, 500500, 500)
        return {
            "schemaVersion": 1,
            "provider": {"id": "earthng-resolve-tile-intersection-join", "version": "1.0.0"},
            "region": {"id": "test_region", "crs": self.output_crs,
                       "origin": [500000, 0], "tileSizeM": 500},
            "sources": {"resolveGeoJSON": {"sha256": "a" * 64}},
            "tiles": [{
                "tile": {"i": 0, "j": 0, "tileSizeM": 500},
                "intersections": [self.make_hit(101, 4, left), self.make_hit(202, 9, right)],
            }],
        }

    def test_computes_land_cover_separately_for_each_intersection(self):
        aggregator = ResolveWorldCoverZonalAggregator(
            self.region, self.join, [self.raster]
        )
        try:
            aggregator.set_join_source(self.join)
            result = aggregator.build()
        finally:
            aggregator.close()
        hits = result["tiles"][0]["intersections"]
        self.assertEqual([hit["ecoId"] for hit in hits], [101, 202])
        self.assertEqual(hits[0]["sampling"]["classes"]["10"]["pixelCount"], 1250)
        self.assertEqual(hits[0]["sampling"]["classes"]["30"]["pixelCount"], 0)
        self.assertEqual(hits[1]["sampling"]["classes"]["30"]["pixelCount"], 1250)
        self.assertEqual(hits[1]["sampling"]["classes"]["10"]["pixelCount"], 0)

    def test_rejects_geometry_area_mismatch(self):
        join = self.make_join()
        join["tiles"][0]["intersections"][0]["intersectionAreaM2"] = 1
        self.join.write_text(json.dumps(join), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "geometry area does not match"):
            ResolveWorldCoverZonalAggregator(self.region, self.join, [self.raster])

    def test_rejects_region_origin_mismatch(self):
        join = self.make_join()
        join["region"]["origin"] = [500010, 0]
        self.join.write_text(json.dumps(join), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "origin mismatch"):
            ResolveWorldCoverZonalAggregator(self.region, self.join, [self.raster])


if __name__ == "__main__":
    unittest.main()
