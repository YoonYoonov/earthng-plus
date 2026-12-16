import json
import unittest
from unittest.mock import patch

from vegetation_ecoregion_audit import query_point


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


if __name__ == "__main__":
    unittest.main()
