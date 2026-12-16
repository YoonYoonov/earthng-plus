"""Unit tests for the standalone BeamNG vegetation validator."""
from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "validate_beamng_vegetation_assets",
    ROOT / "validate_beamng_vegetation_assets.py",
)
validator = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(validator)


class ForestFormatTests(unittest.TestCase):
    def test_forest4_is_parsed_as_line_delimited_json(self):
        payload = (
            b'{"type":"pine_small","pos":[1,2,3],"rotationMatrix":[1,0,0,0,1,0,0,0,1],"scale":1}\n'
            b'{"type":"pine_small","pos":[4,5,6],"rotationMatrix":[1,0,0,0,1,0,0,0,1],"scale":0.8}\n'
            b'{"type":"oak_large","pos":[7,8,9],"rotationMatrix":[1,0,0,0,1,0,0,0,1],"scale":1.2}\n'
        )
        summary, type_rows, errors = validator.parse_forest_jsonl(
            payload, "levels/example/forest/trees.forest4.json"
        )
        self.assertEqual(summary["placement_count"], 3)
        self.assertEqual(summary["valid_placements"], 3)
        self.assertEqual(summary["invalid_placement_lines"], 0)
        self.assertEqual(summary["unique_type_count"], 2)
        self.assertEqual({row["type"]: row["instance_count"] for row in type_rows},
                         {"oak_large": 1, "pine_small": 2})
        self.assertEqual(errors, [])

    def test_invalid_lines_are_reported_without_rejecting_whole_file(self):
        payload = (
            b'{"type":"pine","pos":[1,2,3],"rotationMatrix":[1,0,0,0,1,0,0,0,1],"scale":1}\n'
            b'{not-json}\n'
            b'{"type":"oak","pos":[1,2],"rotationMatrix":[1,0],"scale":0}\n'
        )
        summary, type_rows, errors = validator.parse_forest_jsonl(
            payload, "levels/example/forest/trees.forest4.json"
        )
        self.assertEqual(summary["placement_count"], 3)
        self.assertEqual(summary["valid_placements"], 1)
        self.assertEqual(summary["invalid_placement_lines"], 2)
        self.assertEqual([row["line"] for row in errors], [2, 3])
        self.assertEqual({row["type"] for row in type_rows}, {"oak", "pine"})

    def test_legacy_managed_item_cs_extracts_forest_datablock(self):
        payload = b'''
        // legacy fallback definition
        datablock ForestItemData(pine_small)
        {
            internalName = "pine_small";
            shapeFile = "/levels/example/art/shapes/pine.dae";
            windScale = 1;
        };
        '''
        rows = validator.parse_managed_item_cs(
            payload, "levels/example/art/forest/managedItemData.cs"
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["datablock_name"], "pine_small")
        self.assertEqual(rows[0]["internal_name"], "pine_small")
        self.assertEqual(rows[0]["shape_file"], "levels/example/art/shapes/pine.dae")
        self.assertEqual(rows[0]["format"], "legacy_cs")
        self.assertEqual(rows[0]["status"], "parsed")

    def test_managed_item_class_case_variant_is_warning_not_invalid(self):
        payload = b'{"palm":{"class":"forestItemData","internalName":"fanpalm_short","shapeFile":"/levels/italy/art/shapes/palm.dae"}}'
        rows = validator.parse_managed_item_json(
            payload, "levels/italy/art/forest/managedItemData.json"
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["status"], "parsed_with_class_case_warning")
        self.assertEqual(rows[0]["error"], "")
        self.assertEqual(rows[0]["class"], "forestItemData")

    def test_forest_type_matches_internal_name_case_insensitively(self):
        available = {"levels/glow_city/art/shapes/buildings/base_a.dae"}
        definition = validator.parse_managed_item_json(
            b'{"base":{"class":"TSForestItemData","internalName":"base_A","shapeFile":"/levels/glow_city/art/shapes/buildings/base_A.DAE"}}',
            "levels/glow_city/art/forest/managedItemData.json",
        )[0]
        index = {
            ("levels/glow_city", definition["internal_name"].casefold()): [definition]
        }
        matches = validator.managed_item_matches(index, "levels/glow_city", "Base_A")
        self.assertEqual(matches, [definition])
        self.assertEqual(
            validator.shape_path_match(definition["shape_file"], "levels/glow_city", available),
            "levels/glow_city/art/shapes/buildings/base_a.dae",
        )

    def test_level_relative_shape_path_resolution(self):
        available = {"levels/example/art/shapes/pine.dae"}
        self.assertEqual(
            validator.shape_path_match("art/shapes/pine.dae", "levels/example", available),
            "levels/example/art/shapes/pine.dae",
        )
        self.assertEqual(
            validator.shape_path_match("/levels/example/art/shapes/pine.dae", "levels/example", available),
            "levels/example/art/shapes/pine.dae",
        )
        self.assertIsNone(
            validator.shape_path_match("art/shapes/missing.dae", "levels/example", available),
        )

    def test_json_key_and_name_are_diagnostic_only_not_type_resolution(self):
        payload = (
            b'{"eca_bld_grocerystore":{"name":"eca_bld_grocerystore",'
            b'"class":"TSForestItemData","internalName":"eca_bld_fence_a",'
            b'"shapeFile":"/levels/east_coast_usa/art/shapes/buildings/eca_bld_grocerystore.DAE"}}'
        )
        rows = validator.parse_managed_item_json(
            payload, "levels/east_coast_usa/art/forest/managedItemData.json"
        )
        self.assertEqual(rows[0]["json_key"], "eca_bld_grocerystore")
        self.assertEqual(rows[0]["name"], "eca_bld_grocerystore")
        self.assertEqual(rows[0]["internal_name"], "eca_bld_fence_a")
        self.assertEqual(
            validator.managed_item_matches(
                {("levels/east_coast_usa", "eca_bld_fence_a"): [rows[0]]},
                "levels/east_coast_usa", "eca_bld_grocerystore"
            ),
            [],
        )
        candidates = validator.managed_item_name_candidates(
            rows, "levels/east_coast_usa", "eca_bld_grocerystore"
        )
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0]["definition"], rows[0])
        self.assertEqual(candidates[0]["matched_by"], "json_key+name")

    def test_degenerate_triangle_details_classify_collinear_and_repeated_indices(self):
        dae = b"""<?xml version="1.0"?>
        <COLLADA><library_geometries><geometry id="sample"><mesh>
          <source id="positions"><float_array id="positions-array" count="12">0 0 0 1 0 0 2 0 0 0 1 0</float_array>
            <technique_common><accessor source="#positions-array" count="4" stride="3"/></technique_common></source>
          <vertices id="vertices"><input semantic="POSITION" source="#positions"/></vertices>
          <triangles count="2"><input semantic="VERTEX" source="#vertices" offset="0"/><p>0 1 2 0 0 3</p></triangles>
        </mesh></geometry></library_geometries></COLLADA>"""
        result = validator.parse_dae(dae)
        self.assertEqual(result["degenerate_triangle_count"], 2)
        details = result["degenerate_triangle_details"]
        self.assertEqual(details[0]["classification"], "near_collinear_or_tiny_area")
        self.assertEqual(details[0]["vertex_indices"], [0, 1, 2])
        self.assertEqual(details[0]["vertex_b"], [1.0, 0.0, 0.0])
        self.assertEqual(details[1]["classification"], "repeated_vertex_index")
        self.assertEqual(details[1]["vertex_indices"], [0, 0, 3])

    def test_managed_item_json_extracts_internal_name_and_shape(self):
        payload = b'{"pine_small":{"class":"ForestItemData","internalName":"pine_small","shapeFile":"/levels/example/art/shapes/pine.dae"}}'
        rows = validator.parse_managed_item_json(
            payload, "levels/example/art/forest/managedItemData.json"
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["internal_name"], "pine_small")
        self.assertEqual(rows[0]["shape_file"], "levels/example/art/shapes/pine.dae")
        self.assertEqual(rows[0]["level_scope"], "levels/example")
        self.assertEqual(rows[0]["status"], "parsed")


if __name__ == "__main__":
    unittest.main()
