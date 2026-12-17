"""Offline tests for the downloaded RESOLVE source audit."""
import json
from pathlib import Path
import tempfile
import unittest

from audit_ecoregion_source import audit


def polygon_feature(eco_id, coordinates, name=None):
    return {
        "type": "Feature",
        "id": eco_id,
        "properties": {"ECO_ID": eco_id, "ECO_NAME": name or f"Ecoregion {eco_id}"},
        "geometry": {"type": "Polygon", "coordinates": coordinates},
    }


class ResolveSourceAuditTests(unittest.TestCase):
    def test_checks_anchor_against_source_and_reports_invalid_geometry(self):
        # Sacramento anchor lies inside this valid polygon.
        sacramento = polygon_feature(
            385,
            [[[-122.0, 38.0], [-121.0, 38.0], [-121.0, 39.0],
              [-122.0, 39.0], [-122.0, 38.0]]],
        )
        # An unrelated bow-tie polygon exercises source-topology reporting.
        invalid = polygon_feature(
            999,
            [[[0.0, 0.0], [1.0, 1.0], [0.0, 1.0],
              [1.0, 0.0], [0.0, 0.0]]],
        )
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.geojson"
            source.write_text(json.dumps({
                "type": "FeatureCollection",
                "features": [sacramento, invalid],
            }), encoding="utf-8")
            result = audit(source)

        self.assertEqual(result["feature_count"], 2)
        self.assertEqual(result["invalid_geometry_count"], 1)
        self.assertEqual(result["anchor_expected_matches"], 1)
        self.assertEqual(result["anchors"][0]["matched_eco_ids"], [385])
        self.assertFalse(result["anchors"][0]["ambiguous"])
        self.assertEqual(result["repair_policy"].startswith("GEOS make_valid"), True)


if __name__ == "__main__":
    unittest.main()
