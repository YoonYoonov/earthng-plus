"""Integrity and resolver-contract tests for the conservative community registry."""
import unittest
from pathlib import Path

from lupa.luajit21 import LuaRuntime

LUA = Path(__file__).resolve().parents[1] / "mod/lua/ge/extensions/e2r"


def load():
    lua = LuaRuntime(unpack_returned_tuples=True)

    def module(name):
        source = (LUA / name).read_text(encoding="utf8")
        return lua.eval(
            'function(s, n) return assert(load(s, "@" .. n))() end'
        )(source, name)

    return lua, module("vegetation_context.lua"), module("vegetation_registry.lua")


class RegistryIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.lua, self.context, self.registry = load()

    def test_registry_contains_eleven_distinct_ecoregion_profiles(self):
        self.assertEqual(self.registry.schemaVersion, 1)
        profile_keys = [key for key in self.registry.keys() if key != "schemaVersion"]
        self.assertEqual(len(profile_keys), 11)

    def test_each_profile_has_explicit_metadata_and_wild_scope(self):
        for key, profile in self.registry.items():
            if key == "schemaVersion":
                continue
            self.assertTrue(profile.name, key)
            self.assertTrue(profile.realm, key)
            self.assertTrue(profile.biomeKey, key)
            self.assertTrue(profile.ecoregions, key)
            self.assertTrue(profile.habitats, key)
            self.assertTrue(profile.landUses.wild, key)
            self.assertIsNone(profile.landUses.managed, key)

    def test_profiles_use_canonical_realm_vocabulary(self):
        allowed = {
            "Nearctic", "Neotropic", "Palearctic",
            "Afrotropic", "Indomalayan", "Australasia",
        }
        for key, profile in self.registry.items():
            if key == "schemaVersion":
                continue
            self.assertIn(profile.realm, allowed, key)
        self.assertEqual(self.registry.central_amazon_mosaic.realm, "Neotropic")

    def test_layer_records_are_policy_only_and_never_assign_assets(self):
        for key, profile in self.registry.items():
            if key == "schemaVersion":
                continue
            for role, layer in profile.layers.items():
                self.assertEqual(layer.role, role)
                self.assertTrue(layer.policyOnly)
                self.assertEqual(layer.evidence, "structural_policy_only")
                self.assertIsNone(layer.asset)
                self.assertIsNone(layer.species)

    def test_reference_ecoregion_resolves_with_explicit_habitat(self):
        result = self.context.resolve(
            self.lua.eval(
                "{communityKey='puget_maritime_forest', habitatKey='closed_forest', "
                "ecoregionId=364, source='wild_lattice'}"
            ),
            self.registry,
        )
        self.assertEqual(result.status, "resolved")
        self.assertEqual(result.communityKey, "puget_maritime_forest")

    def test_wrong_ecoregion_does_not_resolve(self):
        result = self.context.resolve(
            self.lua.eval(
                "{communityKey='puget_maritime_forest', habitatKey='closed_forest', "
                "ecoregionId=361, source='wild_lattice'}"
            ),
            self.registry,
        )
        self.assertEqual(result.reason, "ecoregion_mismatch")

    def test_climate_and_ecoregion_alone_do_not_select_a_community(self):
        result = self.context.resolve(
            self.lua.eval("{ecoregionId=364, climateClass='Csb', climateGroup='temperate'}"),
            self.registry,
        )
        self.assertEqual(result.reason, "missing_community")

    def test_missing_land_use_does_not_default_to_wild(self):
        result = self.context.resolve(
            self.lua.eval(
                "{communityKey='arabian_desert_mosaic', habitatKey='wadi_corridor', "
                "ecoregionId=809}"
            ),
            self.registry,
        )
        self.assertEqual(result.status, "unresolved")
        self.assertEqual(result.reason, "missing_land_use")

    def test_managed_planting_is_not_enabled_by_wild_profiles(self):
        result = self.context.resolve(
            self.lua.eval(
                "{communityKey='arabian_desert_mosaic', habitatKey='wadi_corridor', "
                "ecoregionId=809, source='park'}"
            ),
            self.registry,
        )
        self.assertEqual(result.reason, "land_use_mismatch")


if __name__ == "__main__":
    unittest.main()
