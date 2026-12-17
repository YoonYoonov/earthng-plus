import io
import json
import unittest

from build_ecoregion_geometry import iter_feature_collection


class StreamingFeatureCollectionTests(unittest.TestCase):
    def setUp(self):
        self.collection = {
            "type": "FeatureCollection",
            "name": "tiny",
            "features": [
                {"type": "Feature", "properties": {"ECO_ID": 1},
                 "geometry": {"type": "Point", "coordinates": [1, 2]}},
                {"type": "Feature", "properties": {"ECO_ID": 2},
                 "geometry": {"type": "Point", "coordinates": [3, 4]}},
            ],
            "metadata": {"source": "test"},
        }

    def test_streams_features_with_tiny_chunks(self):
        raw = json.dumps(self.collection).encode("utf-8")
        actual = list(iter_feature_collection(io.BytesIO(raw), chunk_size=7))
        self.assertEqual(actual, self.collection["features"])

    def test_features_member_can_appear_after_other_members(self):
        source = {
            "type": "FeatureCollection",
            "metadata": {"nested": [1, 2, {"features": "not top-level"}]},
            "features": self.collection["features"],
        }
        raw = json.dumps(source).encode("utf-8")
        self.assertEqual(
            list(iter_feature_collection(io.BytesIO(raw), chunk_size=11)),
            source["features"],
        )

    def test_empty_feature_array(self):
        raw = b'{"type":"FeatureCollection","features":[]}'
        self.assertEqual(list(iter_feature_collection(io.BytesIO(raw), chunk_size=3)), [])

    def test_rejects_missing_features_member(self):
        raw = b'{"type":"FeatureCollection","metadata":{}}'
        with self.assertRaisesRegex(ValueError, "no features"):
            list(iter_feature_collection(io.BytesIO(raw), chunk_size=5))

    def test_rejects_non_feature_entry(self):
        raw = b'{"type":"FeatureCollection","features":[{"type":"Point"}]}'
        with self.assertRaisesRegex(ValueError, "non-Feature"):
            list(iter_feature_collection(io.BytesIO(raw), chunk_size=8))

    def test_rejects_trailing_data(self):
        raw = b'{"type":"FeatureCollection","features":[]} garbage'
        with self.assertRaisesRegex(ValueError, "trailing data"):
            list(iter_feature_collection(io.BytesIO(raw), chunk_size=9))


if __name__ == "__main__":
    unittest.main()
