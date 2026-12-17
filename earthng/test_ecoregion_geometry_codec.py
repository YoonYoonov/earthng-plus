import unittest

from ecoregion_geometry_codec import (
    decode_feature_record,
    decode_geometry,
    encode_feature_record,
    encode_geometry,
)


class GeometryCodecTests(unittest.TestCase):
    def setUp(self):
        self.polygon = {
            "type": "Polygon",
            "coordinates": [
                [[-122.5, 47.0], [-122.0, 47.0], [-122.0, 47.5],
                 [-122.5, 47.5], [-122.5, 47.0]],
                [[-122.4, 47.1], [-122.4, 47.2], [-122.3, 47.2],
                 [-122.3, 47.1], [-122.4, 47.1]],
            ],
        }
        self.multi = {
            "type": "MultiPolygon",
            "coordinates": [
                self.polygon["coordinates"],
                [[[179.0, 10.0], [-179.0, 10.0], [-179.0, 11.0],
                  [179.0, 11.0], [179.0, 10.0]]],
            ],
        }

    def test_polygon_round_trip_preserves_outer_and_hole_rings(self):
        self.assertEqual(decode_geometry(encode_geometry(self.polygon)), self.polygon)

    def test_multipolygon_round_trip_preserves_disjoint_parts(self):
        self.assertEqual(decode_geometry(encode_geometry(self.multi)), self.multi)

    def test_one_part_multipolygon_keeps_geometry_type(self):
        source = {"type": "MultiPolygon", "coordinates": [self.polygon["coordinates"]]}
        self.assertEqual(decode_geometry(encode_geometry(source)), source)

    def test_signed_deltas_and_negative_coordinates(self):
        decoded = decode_geometry(encode_geometry(self.polygon))
        self.assertEqual(decoded["coordinates"][0][0], [-122.5, 47.0])

    def test_antimeridian_coordinates_are_preserved_without_wrapping(self):
        decoded = decode_geometry(encode_geometry(self.multi))
        self.assertEqual(decoded["coordinates"][1][0][1], [-179.0, 10.0])

    def test_nanodegree_quantization_preserves_sub_microdegree_edges(self):
        source = {"type": "Polygon", "coordinates": [
            [[1.0000004, 2.0000004], [1.1, 2.0], [1.1, 2.1],
             [1.0000004, 2.0000004]]
        ]}
        decoded = decode_geometry(encode_geometry(source))
        self.assertEqual(decoded["coordinates"][0][0], [1.0000004, 2.0000004])

    def test_feature_record_round_trip(self):
        decoded = decode_feature_record(encode_feature_record(17, 364, self.multi))
        self.assertEqual(decoded["feature_index"], 17)
        self.assertEqual(decoded["eco_id"], 364)
        self.assertEqual(decoded["bounds"], [-179.0, 10.0, 179.0, 47.5])
        self.assertEqual(decoded["geometry"], self.multi)

    def test_rejects_unclosed_ring(self):
        source = {"type": "Polygon", "coordinates": [
            [[0, 0], [1, 0], [1, 1], [0, 1]]
        ]}
        with self.assertRaisesRegex(ValueError, "not closed"):
            encode_geometry(source)

    def test_rejects_source_ring_that_is_not_closed(self):
        source = {"type": "Polygon", "coordinates": [
            [[0, 0], [1, 0], [1, 1], [0, 1], [0, 0.0000001]]
        ]}
        with self.assertRaisesRegex(ValueError, "source linear ring"):
            encode_geometry(source)

    def test_rejects_quantization_that_collapses_an_edge(self):
        source = {"type": "Polygon", "coordinates": [
            [[0, 0], [0.0000000000001, 0], [1, 1], [0, 1], [0, 0]]
        ]}
        with self.assertRaisesRegex(ValueError, "collapses"):
            encode_geometry(source)

    def test_rejects_out_of_range_coordinate(self):
        source = {"type": "Polygon", "coordinates": [
            [[181, 0], [179, 0], [179, 1], [181, 0]]
        ]}
        with self.assertRaisesRegex(ValueError, "outside"):
            encode_geometry(source)

    def test_rejects_trailing_payload_bytes(self):
        with self.assertRaisesRegex(ValueError, "trailing bytes"):
            decode_geometry(encode_geometry(self.polygon) + b"\x00")

    def test_rejects_truncated_feature_record(self):
        with self.assertRaisesRegex(ValueError, "truncated"):
            decode_feature_record(b"short")

    def test_rejects_feature_record_length_mismatch(self):
        record = bytearray(encode_feature_record(1, 2, self.polygon))
        record[-1] ^= 0x01
        record[38:42] = (999).to_bytes(4, "big")
        with self.assertRaisesRegex(ValueError, "length mismatch"):
            decode_feature_record(bytes(record))


if __name__ == "__main__":
    unittest.main()
