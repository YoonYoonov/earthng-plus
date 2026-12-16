import csv
import io
import json
import unittest
from unittest.mock import patch

from vegetation_ecoregion_audit import query_point, render_rows


class ResolveQueryTests(unittest.TestCase):
    @patch("vegetation_ecoregion_audit.urllib.request.urlopen")
    def test_extracts_ecoregion_attributes(self, urlopen):
        class Response:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self):
                return json.dumps({"features": [{"attributes": {
                    "ECO_ID": 1, "ECO_NAME": "Test ecoregion",
                    "BIOME_NAME": "Temperate broadleaf", "REALM": "Nearctic",
                    "LICENSE": "CC-BY-4.0"
                }}]}).encode()
        urlopen.return_value = Response()
        result = query_point("test", -100.0, 40.0)
        self.assertEqual(result["eco_ids"], "1")
        self.assertEqual(result["eco_names"], "Test ecoregion")
        self.assertEqual(result["biomes"], "Temperate broadleaf")
        self.assertEqual(result["realms"], "Nearctic")

    @patch("vegetation_ecoregion_audit.urllib.request.urlopen")
    def test_reports_ocean_or_unmapped_point(self, urlopen):
        class Response:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self):
                return b'{"features":[]}'
        urlopen.return_value = Response()
        result = query_point("ocean", 0.0, 0.0)
        self.assertEqual(result["feature_count"], 0)
        self.assertEqual(result["eco_names"], "")

    @patch("vegetation_ecoregion_audit.urllib.request.urlopen")
    def test_retries_arcgis_json_rate_limit(self, urlopen):
        class Response:
            headers = {}
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self):
                return b'{"features":[{"attributes":{"ECO_ID":7,"ECO_NAME":"Recovered"}}]}'
        urlopen.side_effect = [
            type("LimitedResponse", (), {"headers": {}, "__enter__": lambda self: self,
                                         "__exit__": lambda self, *args: False,
                                         "read": lambda self: b'{"error":{"code":429,"message":"Too many requests"}}'})(),
            Response(),
        ]
        delays = []
        result = query_point("retry", 1.0, 2.0, max_retries=1, sleep=delays.append)
        self.assertEqual(result["eco_names"], "Recovered")
        self.assertEqual(delays, [65.0])
        self.assertEqual(urlopen.call_count, 2)

    def test_csv_serializes_matches_as_json(self):
        row = {
            "site": "test", "longitude": 1.0, "latitude": 2.0,
            "feature_count": 1, "matches": [{"ECO_ID": 7, "ECO_NAME": "Example"}],
            "eco_ids": "7", "eco_names": "Example", "biomes": "", "realms": "", "licenses": "",
        }
        rendered = render_rows([row], "csv")
        parsed = next(csv.DictReader(io.StringIO(rendered)))
        matches = json.loads(parsed["matches"])
        self.assertEqual(matches[0]["ECO_ID"], 7)
        self.assertEqual(matches[0]["ECO_NAME"], "Example")


if __name__ == "__main__":
    unittest.main()
