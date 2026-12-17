import json
import tempfile
import unittest
from pathlib import Path

import pyproj
from shapely.geometry import box, mapping
from shapely.ops import transform

from build_vegetation_resolve_tile_join import build_join


class VegetationResolveTileJoinTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.region = self.root / "region.json"
        self.tiles = self.root / "tiles.geojson"
        self.resolve = self.root / "resolve.geojson"
        self.output_crs = "EPSG:32610"
        self.region.write_text(json.dumps({
            "id": "test_region", "tileSize": 500,
            "frame": {"crs": self.output_crs, "origin": [500000, 0]},
        }), encoding="utf-8")
        inverse = pyproj.Transformer.from_crs(
            self.output_crs, "EPSG:4326", always_xy=True
        ).transform
        tile = transform(inverse, box(500000, 0, 500500, 500))
        self.tiles.write_text(json.dumps({
            "type": "FeatureCollection",
            "features": [{
                "type": "Feature",
                "properties": {
                    "regionId": "test_region", "tileI": 0, "tileJ": 0,
                    "tileSizeM": 500, "frame": self.output_crs,
                },
                "geometry": mapping(tile),
            }],
        }), encoding="utf-8")
        self.inverse = inverse

    def tearDown(self):
        self.temp.cleanup()

    def write_resolve(self, features):
        self.resolve.write_text(json.dumps({
            "type": "FeatureCollection", "features": features,
        }), encoding="utf-8")

    def feature(self, eco_id, geom, name):
        geographic = transform(self.inverse, geom)
        return {
            "type": "Feature",
            "properties": {"ECO_ID": eco_id, "ECO_NAME": name},
            "geometry": mapping(geographic),
        }

    def test_keeps_both_ecoregions_by_positive_intersection_area(self):
        self.write_resolve([
            self.feature(101, box(500000, 0, 500250, 500), "West"),
            self.feature(202, box(500250, 0, 500500, 500), "East"),
        ])
        result = build_join(self.region, self.tiles, self.resolve)
        hits = result["tiles"][0]["intersections"]
        self.assertEqual([hit["ecoId"] for hit in hits], [101, 202])
        self.assertAlmostEqual(hits[0]["fractionOfTile"], 0.5, places=5)
        self.assertAlmostEqual(hits[1]["fractionOfTile"], 0.5, places=5)

    def test_excludes_sentinel_and_zero_area_boundary_touch(self):
        self.write_resolve([
            self.feature(0, box(500000, 0, 500500, 500), "Sentinel"),
            self.feature(303, box(500500, 0, 500700, 500), "Touch only"),
        ])
        result = build_join(self.region, self.tiles, self.resolve)
        self.assertEqual(result["tiles"][0]["intersections"], [])
        self.assertEqual(result["stats"]["sentinelFeaturesExcluded"], 1)
        self.assertEqual(result["stats"]["zeroAreaTouches"], 1)

    def test_preserves_feature_index_from_source_collection(self):
        self.write_resolve([
            self.feature(0, box(500000, 0, 500500, 500), "Sentinel"),
            self.feature(404, box(500000, 0, 500500, 500), "Terrestrial"),
        ])
        result = build_join(self.region, self.tiles, self.resolve)
        self.assertEqual(result["tiles"][0]["intersections"][0]["featureIndex"], 1)


if __name__ == "__main__":
    unittest.main()
