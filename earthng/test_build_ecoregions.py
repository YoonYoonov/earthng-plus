"""Offline tests for the RESOLVE 2017 source fetcher and validator."""
from pathlib import Path
import http.client
import json
import tempfile
import unittest
from urllib.error import HTTPError
from unittest.mock import patch

from build_ecoregions import fetch_dataset, validate_feature_collection, write_dataset, _normalize_feature


def feature(fid, eco_id):
    return {
        "type": "Feature",
        "id": fid,
        "properties": {
            "FID": fid,
            "ECO_ID": eco_id,
            "ECO_NAME": f"Ecoregion {eco_id}",
            "BIOME_NAME": "Temperate Conifer Forests",
            "REALM": "Nearctic",
            "LICENSE": "CC-BY-4.0",
        },
        "geometry": {
            "type": "Polygon",
            "coordinates": [[[-123.0, 48.0], [-122.0, 48.0], [-122.0, 49.0], [-123.0, 48.0]]],
        },
    }


class Response:
    headers = {}

    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.payload


class EcoregionBuildTests(unittest.TestCase):
    @patch("build_ecoregions.urllib.request.urlopen")
    def test_fetches_ids_in_batches_and_preserves_split_ecoregion_ids(self, urlopen):
        urlopen.side_effect = [
            Response({"objectIds": [12, 11]}),
            Response({"type": "FeatureCollection", "features": [feature(11, 364)]}),
            Response({"type": "FeatureCollection", "features": [feature(12, 364)]}),
        ]
        result = fetch_dataset(batch_size=1)
        self.assertEqual(len(result["features"]), 2)
        summary = validate_feature_collection(result)
        self.assertEqual(summary["feature_count"], 2)
        self.assertEqual(summary["unique_ecoregion_count"], 1)
        self.assertEqual(summary["eco_ids"], [364])
        self.assertEqual(urlopen.call_count, 3)

    @patch("build_ecoregions.urllib.request.urlopen")
    def test_retries_truncated_http_body(self, urlopen):
        from build_ecoregions import request_json

        class TruncatedResponse(Response):
            def read(self):
                raise http.client.IncompleteRead(b'partial', 100)

        urlopen.side_effect = [TruncatedResponse({}), Response({"objectIds": [1]})]
        delays = []
        result = request_json(
            {"where": "1=1"}, max_retries=1, opener=urlopen, sleep=delays.append
        )
        self.assertEqual(result["objectIds"], [1])
        self.assertEqual(delays, [5.0])
        self.assertEqual(urlopen.call_count, 2)

    @patch("build_ecoregions.urllib.request.urlopen")
    def test_splits_batch_after_repeated_truncated_responses(self, urlopen):
        from build_ecoregions import fetch_dataset

        class TruncatedResponse(Response):
            def read(self):
                raise http.client.IncompleteRead(b'partial', 100)

        urlopen.side_effect = [
            Response({"objectIds": [11, 12]}),
            TruncatedResponse({}), TruncatedResponse({}),
            Response({"type": "FeatureCollection", "features": [feature(11, 364)]}),
            Response({"type": "FeatureCollection", "features": [feature(12, 365)]}),
        ]
        delays = []
        result = fetch_dataset(
            batch_size=2, max_retries=1, opener=urlopen, sleep=delays.append
        )
        self.assertEqual([item["id"] for item in result["features"]], [11, 12])
        self.assertEqual(urlopen.call_count, 5)
        self.assertEqual(delays, [5.0, 5.0])

    @patch("build_ecoregions.urllib.request.urlopen")
    def test_retries_http_429_and_honours_retry_after(self, urlopen):
        limited = HTTPError("https://example.test", 429, "Too Many Requests", {"Retry-After": "3"}, None)
        urlopen.side_effect = [limited, Response({"objectIds": [1]})]
        delays = []
        from build_ecoregions import request_json
        result = request_json(
            {"where": "1=1"}, max_retries=1, opener=urlopen, sleep=delays.append
        )
        self.assertEqual(result["objectIds"], [1])
        self.assertEqual(delays, [3.0])
        self.assertEqual(urlopen.call_count, 2)

    def test_normalizes_arcgis_lowercase_field_names(self):
        item = feature(1, 364)
        item["properties"] = {
            "eco_id": 364,
            "eco_name": "Puget lowland forests",
            "biome_name": "Temperate Conifer Forests",
            "realm": "Nearctic",
            "license": "CC BY 4.0",
        }
        normalized = _normalize_feature(item)
        self.assertEqual(normalized["properties"]["ECO_ID"], 364)
        self.assertEqual(normalized["properties"]["ECO_NAME"], "Puget lowland forests")
        self.assertEqual(normalized["properties"]["BIOME_NAME"], "Temperate Conifer Forests")
        self.assertEqual(normalized["properties"]["REALM"], "Nearctic")

    def test_accepts_the_reserved_rock_and_ice_sentinel(self):
        item = feature(1, 0)
        item["properties"]["ECO_NAME"] = "Rock and Ice"
        item["properties"]["BIOME_NAME"] = "N/A"
        item["properties"]["REALM"] = None
        summary = validate_feature_collection({"type": "FeatureCollection", "features": [item]})
        self.assertEqual(summary["eco_ids"], [0])

    def test_rejects_missing_ecoregion_metadata(self):
        bad = {"type": "FeatureCollection", "features": [feature(1, 364)]}
        del bad["features"][0]["properties"]["REALM"]
        with self.assertRaisesRegex(ValueError, "missing REALM"):
            validate_feature_collection(bad)

    def test_rejects_non_polygon_or_invalid_coordinates(self):
        bad = {"type": "FeatureCollection", "features": [feature(1, 364)]}
        bad["features"][0]["geometry"]["type"] = "Point"
        with self.assertRaisesRegex(ValueError, "unsupported"):
            validate_feature_collection(bad)
        bad = {"type": "FeatureCollection", "features": [feature(1, 364)]}
        bad["features"][0]["geometry"]["coordinates"] = [[[200.0, 95.0]]]
        with self.assertRaisesRegex(ValueError, "coordinates"):
            validate_feature_collection(bad)

    def test_reports_invalid_polygon_topology_and_vertex_metrics(self):
        item = feature(1, 364)
        item["geometry"]["coordinates"] = [[
            [-123.0, 48.0], [-122.0, 49.0], [-123.0, 49.0],
            [-122.0, 48.0], [-123.0, 48.0],
        ]]
        summary = validate_feature_collection({"type": "FeatureCollection", "features": [item]})
        self.assertEqual(summary["invalid_geometry_count"], 1)
        self.assertEqual(summary["empty_geometry_count"], 0)
        self.assertEqual(summary["total_vertices"], 5)
        self.assertEqual(summary["max_vertices_per_feature"], 5)

    def test_writes_source_and_attribution_manifest_atomically(self):
        collection = {"type": "FeatureCollection", "features": [feature(1, 364)]}
        with tempfile.TemporaryDirectory() as tmp:
            output, manifest = write_dataset(
                collection, Path(tmp) / "resolve.geojson", retrieved_at="2026-12-17T00:00:00+00:00"
            )
            self.assertTrue(output.is_file())
            data = json.loads(output.read_text(encoding="utf-8"))
            meta = json.loads(manifest.read_text(encoding="utf-8"))
            self.assertEqual(len(data["features"]), 1)
            self.assertEqual(meta["unique_ecoregion_count"], 1)
            self.assertEqual(meta["license"], "CC BY 4.0")
            self.assertFalse(meta["source_geometry_simplified"])
            self.assertEqual(meta["retrieved_at_utc"], "2026-12-17T00:00:00+00:00")


if __name__ == "__main__":
    unittest.main()
