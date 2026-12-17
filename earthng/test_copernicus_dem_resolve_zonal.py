import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
import rasterio
from affine import Affine
from shapely.geometry import box, mapping

from build_copernicus_dem_resolve_zonal import CopernicusDemZonal


class CopernicusDemZonalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.region = self.root / "region.json"
        self.join = self.root / "join.json"
        self.dem = self.root / "dem.tif"
        self.crs = "EPSG:32610"
        self.region.write_text(json.dumps({
            "id": "test_region", "tileSize": 500,
            "frame": {"crs": self.crs, "origin": [500000, 0]},
        }), encoding="utf-8")
        values = np.empty((17, 17), dtype=np.float32)
        values[:, :8] = 100
        values[:, 8:] = 200
        with rasterio.open(
            self.dem, "w", driver="GTiff", height=17, width=17, count=1,
            dtype="float32", crs=self.crs,
            transform=Affine(30, 0, 500000, 0, -30, 500), nodata=-9999,
        ) as ds:
            ds.write(values, 1)
        self.join.write_text(json.dumps(self.make_join()), encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def make_hit(self, eco_id, feature_index, polygon):
        return {"ecoId": eco_id, "featureIndex": feature_index,
                "intersectionAreaM2": polygon.area,
                "intersectionCrs": self.crs, "intersectionGeometry": mapping(polygon)}

    def make_join(self):
        return {
            "schemaVersion": 1,
            "provider": {"id": "earthng-resolve-tile-intersection-join", "version": "1.0.0"},
            "region": {"id": "test_region", "crs": self.crs,
                       "origin": [500000, 0], "tileSizeM": 500},
            "tiles": [{
                "tile": {"i": 0, "j": 0, "tileSizeM": 500},
                "intersections": [
                    self.make_hit(101, 2, box(500000, 0, 500250, 500)),
                    self.make_hit(202, 7, box(500250, 0, 500500, 500)),
                ],
            }],
        }

    def test_summarizes_each_ecoregion_intersection_separately(self):
        aggregator = CopernicusDemZonal(self.region, self.join, [self.dem])
        try:
            result = aggregator.build()
        finally:
            aggregator.close()
        hits = result["tiles"][0]["intersections"]
        self.assertEqual([hit["ecoId"] for hit in hits], [101, 202])
        self.assertEqual(hits[0]["sampling"]["statistics"]["medianM"], 100)
        self.assertEqual(hits[1]["sampling"]["statistics"]["medianM"], 200)
        self.assertEqual(result["source"]["verticalSemantics"], "DSM, not bare-earth DTM")

    def test_rejects_invalid_or_area_mismatched_geometry(self):
        join = self.make_join()
        join["tiles"][0]["intersections"][0]["intersectionAreaM2"] = 1
        self.join.write_text(json.dumps(join), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "geometry area mismatch"):
            CopernicusDemZonal(self.region, self.join, [self.dem])

    def test_rejects_frame_mismatch(self):
        join = self.make_join()
        join["region"]["origin"] = [500001, 0]
        self.join.write_text(json.dumps(join), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "origin mismatch"):
            CopernicusDemZonal(self.region, self.join, [self.dem])


if __name__ == "__main__":
    unittest.main()
