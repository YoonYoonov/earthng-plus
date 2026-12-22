"""Static validation for the invisible tree-trunk Forest collision shape."""
import unittest
from pathlib import Path
import xml.etree.ElementTree as ET

DAE = Path(__file__).resolve().parents[1] / "mod/earthng/planet/collision/tree_trunk.dae"
NS = {"c": "http://www.collada.org/2005/11/COLLADASchema"}


class TreeTrunkDaeTest(unittest.TestCase):
    def test_shape_has_positive_detail_and_collision_detail(self):
        root = ET.parse(DAE).getroot()
        names = {node.attrib.get("name") for node in root.iter()}
        self.assertIn("trunk_detail2", names)
        self.assertIn("ColCapsule-1", names)
        self.assertIn("collision-1", names)

        detail = root.find(".//c:geometry[@id='TreeTrunkDetail']/c:mesh/c:triangles", NS)
        capsule = root.find(".//c:geometry[@id='TreeTrunkCapsule']/c:mesh/c:triangles", NS)
        self.assertIsNotNone(detail)
        self.assertIsNotNone(capsule)
        self.assertEqual(detail.attrib.get("count"), "4")
        self.assertEqual(capsule.attrib.get("count"), "12")

        start = root.find(".//c:node[@id='start01']/c:node[@id='trunk_detail2']/c:instance_geometry", NS)
        self.assertIsNotNone(start)
        self.assertEqual(start.attrib.get("url"), "#TreeTrunkDetail")

        collision = root.find(".//c:node[@id='collision-1']/c:node[@id='ColCapsule-1']/c:instance_geometry", NS)
        self.assertIsNotNone(collision)
        self.assertEqual(collision.attrib.get("url"), "#TreeTrunkCapsule")


if __name__ == "__main__":
    unittest.main()
