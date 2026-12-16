"""Unit tests for the read-only DAE material binding audit."""
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "audit_beamng_dae_material_bindings",
    ROOT / "audit_beamng_dae_material_bindings.py",
)
audit = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(audit)


class DaeMaterialBindingTests(unittest.TestCase):
    def test_extracts_instance_material_and_effect_target(self):
        dae = b"""<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema">
        <library_materials><material id="oak_mat"><instance_effect url="#oak_fx"/></material></library_materials>
        <library_geometries><geometry id="oak_geo"><mesh><triangles material="oak_symbol"/></mesh></geometry></library_geometries>
        <library_visual_scenes><visual_scene id="scene"><node id="tree"><instance_geometry url="#oak_geo">
        <bind_material><technique_common><instance_material symbol="oak_symbol" target="#oak_mat"/></technique_common></bind_material>
        </instance_geometry></node></visual_scene></library_visual_scenes></COLLADA>"""
        rows, status = audit.parse_dae_bindings(dae, "content/example.zip", "trees/oak.dae")
        self.assertEqual(status, "parsed")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["geometry_target"], "oak_geo")
        self.assertEqual(rows[0]["material_symbol"], "oak_symbol")
        self.assertEqual(rows[0]["material_target"], "oak_mat")
        self.assertEqual(rows[0]["effect_target"], "oak_fx")

    def test_keeps_primitive_symbol_when_visual_scene_binding_missing(self):
        dae = b"""<COLLADA><library_geometries><geometry id="g"><mesh>
        <triangles material="leaf_material"/></mesh></geometry></library_geometries></COLLADA>"""
        rows, status = audit.parse_dae_bindings(dae, "a.zip", "tree.dae")
        self.assertEqual(status, "parsed")
        self.assertEqual(rows[0]["material_symbol"], "leaf_material")
        self.assertEqual(rows[0]["binding_source"], "primitive_symbol_only")

    def test_reports_dae_without_materials(self):
        rows, status = audit.parse_dae_bindings(b"<COLLADA/>", "a.zip", "tree.dae")
        self.assertEqual(status, "parsed")
        self.assertEqual(rows[0]["binding_source"], "no_material_binding_found")

    def test_material_catalog_textures_are_collected(self):
        payload = b'{"materials":[{"name":"oak_bark","mapTo":"oak_symbol","Stages":[{"colorMap":"art/oak.dds","normalMap":"art/oak_nm.dds"}]}]}'
        rows = audit.parse_material_catalog(payload, "content/materials.zip", "trees/main.materials.json")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["name"], "oak_bark")
        self.assertEqual(set(rows[0]["textures"]), {"art/oak.dds", "art/oak_nm.dds"})

    def test_catalog_match_uses_exact_identifier(self):
        binding = {"material_symbol": "oak_symbol", "material_target": "", "effect_target": ""}
        catalogs = [{"name": "oak_bark", "map_to": "oak_symbol", "archive": "a.zip",
                     "catalog": "main.materials.json", "class": "Material", "textures": []}]
        self.assertEqual(len(audit.match_catalogs(binding, catalogs)), 1)
        binding["material_symbol"] = "oak"
        self.assertEqual(audit.match_catalogs(binding, catalogs), [])

    def test_catalog_parser_reads_material_keyed_objects(self):
        payload = b'{"generibush_leaves":{"class":"Material","Stages":[{"diffuseMap":"art/bush.dds"}]}}'
        rows = audit.parse_material_catalog(payload, "content/level.zip", "trees/main.materials.json")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["name"], "generibush_leaves")
        self.assertEqual(rows[0]["textures"], ["art/bush.dds"])

    def test_matches_collada_material_suffix_conservatively(self):
        binding = {
            "material_symbol": "generibush_leaves-material",
            "material_target": "generibush_leaves-material",
            "effect_target": "generibush_leaves-effect",
        }
        catalogs = [{
            "name": "generibush_leaves", "map_to": "",
            "archive": "content/level.zip", "catalog": "main.materials.json",
            "class": "Material", "textures": ["art/bush.dds"],
        }]
        matches = audit.match_catalogs(binding, catalogs)
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0]["_match_method"], "suffix_normalized")

    def test_matches_repeated_material_suffixes(self):
        binding = {
            "material_symbol": "ColorEffectR27G177B88-material-material",
            "material_target": "ColorEffectR27G177B88-material-material",
            "effect_target": "ColorEffectR27G177B88-material-effect",
        }
        catalogs = [{
            "name": "ColorEffectR27G177B88", "map_to": "",
            "archive": "content/art_shapes.zip", "catalog": "art/shapes/race/main.materials.json",
            "class": "Material", "textures": [],
        }]
        matches = audit.match_catalogs(binding, catalogs)
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0]["_match_method"], "suffix_normalized")

    def test_exact_match_is_preferred_over_suffix_match(self):
        binding = {"material_symbol": "oak-material", "material_target": "", "effect_target": ""}
        catalogs = [
            {"name": "oak-material", "map_to": "", "archive": "a.zip",
             "catalog": "exact.json", "textures": []},
            {"name": "oak", "map_to": "", "archive": "b.zip",
             "catalog": "normalized.json", "textures": []},
        ]
        matches = audit.match_catalogs(binding, catalogs)
        self.assertEqual({m["_match_method"] for m in matches}, {"exact"})

    def test_identical_definitions_across_levels_are_not_conflicts(self):
        a = {"name": "leaves_thin", "map_to": "", "textures": ["leaf.dds"]}
        b = {"name": "leaves_thin", "map_to": "", "textures": ["leaf.dds"]}
        c = {"name": "leaves_thin", "map_to": "", "textures": ["different.dds"]}
        self.assertEqual(audit.catalog_definition_signature(a), audit.catalog_definition_signature(b))
        self.assertNotEqual(audit.catalog_definition_signature(a), audit.catalog_definition_signature(c))



if __name__ == "__main__":
    unittest.main()
