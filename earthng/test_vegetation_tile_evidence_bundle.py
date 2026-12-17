import json
import tempfile
import unittest
from pathlib import Path

from build_vegetation_tile_evidence_bundle import build_bundle


class VegetationTileEvidenceBundleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.wc_path = self.root / "worldcover.json"
        self.join_path = self.root / "resolve-join.json"
        self.region = {"id": "test_region", "crs": "EPSG:32610",
                       "origin": [500000, 0], "tileSizeM": 500}
        self.wc = {
            "schemaVersion": 1,
            "provider": {"id": "esa-worldcover-tile-summary", "version": "1.0.0"},
            "region": self.region,
            "source": {"id": "esa-worldcover-2021-v200", "files": [
                {"file": "wc.tif", "sha256": "a" * 64}
            ]},
            "tiles": [{
                "tile": {"i": 0, "j": 0, "tileSizeM": 500},
                "validCoverage": 0.9, "uncoveredOrNoDataCoverage": 0.1,
                "classes": {"10": {"fractionOfTile": 0.5, "fractionOfValid": 0.555555}},
            }],
        }
        self.join = {
            "schemaVersion": 1,
            "provider": {"id": "earthng-resolve-tile-intersection-join", "version": "1.0.0"},
            "region": self.region,
            "sources": {"resolveGeoJSON": {"sha256": "b" * 64}},
            "tiles": [{
                "tile": {"i": 0, "j": 0, "tileSizeM": 500},
                "tileAreaM2": 250000,
                "summedEcoregionFraction": 1.0,
                "intersections": [{
                    "featureIndex": 7, "ecoId": 123,
                    "intersectionAreaM2": 250000, "fractionOfTile": 1.0,
                }],
            }],
        }
        self.write_inputs()

    def tearDown(self):
        self.temp.cleanup()

    def write_inputs(self):
        self.wc_path.write_text(json.dumps(self.wc), encoding="utf-8")
        self.join_path.write_text(json.dumps(self.join), encoding="utf-8")

    def test_packages_observations_without_ecoregion_apportionment(self):
        result = build_bundle(self.wc_path, self.join_path)
        tile = result["tiles"][0]
        self.assertEqual(tile["resolveIntersections"][0]["ecoId"], 123)
        self.assertEqual(tile["worldCoverObservation"]["classes"]["10"]["fractionOfTile"], 0.5)
        self.assertIn("not available", tile["semantics"]["ecoregionSpecificLandCover"])

    def test_rejects_mismatched_tile_sets(self):
        self.join["tiles"][0]["tile"]["i"] = 1
        self.write_inputs()
        with self.assertRaisesRegex(ValueError, "tile sets differ"):
            build_bundle(self.wc_path, self.join_path)

    def test_rejects_region_frame_mismatch(self):
        self.join["region"]["origin"] = [500001, 0]
        self.write_inputs()
        with self.assertRaisesRegex(ValueError, "origin mismatch"):
            build_bundle(self.wc_path, self.join_path)

    def test_rejects_inconsistent_intersection_fraction(self):
        self.join["tiles"][0]["intersections"][0]["fractionOfTile"] = 0.5
        self.write_inputs()
        with self.assertRaisesRegex(ValueError, "does not match area"):
            build_bundle(self.wc_path, self.join_path)

    def test_rejects_duplicate_worldcover_tile(self):
        self.wc["tiles"].append(dict(self.wc["tiles"][0]))
        self.write_inputs()
        with self.assertRaisesRegex(ValueError, "duplicate WorldCover tile"):
            build_bundle(self.wc_path, self.join_path)


if __name__ == "__main__":
    unittest.main()
