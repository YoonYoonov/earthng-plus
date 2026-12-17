"""Contract tests for the isolated Lua vegetation context resolver."""
import unittest
from pathlib import Path

from lupa.luajit21 import LuaRuntime

LUA = Path(__file__).resolve().parents[1] / "mod/lua/ge/extensions/e2r"


def load():
    lua = LuaRuntime(unpack_returned_tuples=True)
    module = lua.eval(
        'function(s) return assert(load(s, "@vegetation_context.lua"))() end'
    )((LUA / "vegetation_context.lua").read_text(encoding="utf8"))
    return lua, module


class NormalizeTests(unittest.TestCase):
    def setUp(self):
        self.lua, self.context = load()

    def test_climate_and_ecoregion_do_not_invent_a_community(self):
        result = self.context.resolve(
            self.lua.table_from({
                "ecoregionId": 364,
                "climateClass": "Csb",
                "climateGroup": "temperate",
                "source": "wild_lattice",
            }),
            self.lua.table(),
        )
        self.assertEqual(result.status, "unresolved")
        self.assertEqual(result.reason, "missing_community")
        self.assertEqual(result.context.landUseKey, "wild")

    def test_missing_habitat_stays_unresolved(self):
        registry = self.lua.eval(
            "{pnw={habitats={closed_forest=true}, layers={canopy={role='canopy'}}}}"
        )
        result = self.context.resolve(
            self.lua.eval("{communityKey='pnw', ecoregionId=364}"),
            registry,
        )
        self.assertEqual(result.reason, "missing_habitat")

    def test_exact_community_habitat_pair_resolves(self):
        registry = self.lua.eval(
            "{pnw={ecoregions={[364]=true}, habitats={closed_forest=true}, "
            "landUses={wild=true}, layers={canopy={role='canopy'}}}}"
        )
        result = self.context.resolve(
            self.lua.eval(
                "{communityKey='pnw', habitatKey='closed_forest', ecoregionId=364, "
                "source='wild_lattice'}"
            ),
            registry,
        )
        self.assertEqual(result.status, "resolved")
        self.assertEqual(result.communityKey, "pnw")
        self.assertEqual(result.landUseKey, "wild")
        self.assertEqual(self.context.layer(result, "canopy").role, "canopy")

    def test_scoped_profile_requires_explicit_land_use(self):
        registry = self.lua.eval(
            "{pnw={habitats={closed_forest=true}, landUses={wild=true}}}"
        )
        result = self.context.resolve(
            self.lua.eval("{communityKey='pnw', habitatKey='closed_forest'}"),
            registry,
        )
        self.assertEqual(result.status, "unresolved")
        self.assertEqual(result.reason, "missing_land_use")

    def test_ecoregion_mismatch_is_rejected(self):
        registry = self.lua.eval(
            "{pnw={ecoregions={[364]=true}, habitats={closed_forest=true}}}"
        )
        result = self.context.resolve(
            self.lua.eval(
                "{communityKey='pnw', habitatKey='closed_forest', ecoregionId=361}"
            ),
            registry,
        )
        self.assertEqual(result.reason, "ecoregion_mismatch")

    def test_realm_mismatch_is_rejected_when_realm_is_supplied(self):
        registry = self.lua.eval(
            "{pnw={realm='Nearctic', habitats={closed_forest=true}}}"
        )
        result = self.context.resolve(
            self.lua.eval(
                "{communityKey='pnw', habitatKey='closed_forest', realm='Neotropic'}"
            ),
            registry,
        )
        self.assertEqual(result.status, "unresolved")
        self.assertEqual(result.reason, "realm_mismatch")

    def test_biome_mismatch_is_rejected_when_biome_is_supplied(self):
        registry = self.lua.eval(
            "{pnw={biomeKey='temperate_conifer_forest', "
            "habitats={closed_forest=true}}}"
        )
        result = self.context.resolve(
            self.lua.eval(
                "{communityKey='pnw', habitatKey='closed_forest', "
                "biomeKey='tropical_moist_broadleaf_forest'}"
            ),
            registry,
        )
        self.assertEqual(result.status, "unresolved")
        self.assertEqual(result.reason, "biome_mismatch")

    def test_managed_and_osm_origins_are_not_wild(self):
        managed = self.context.normalize(self.lua.eval("{source='park'}"))
        osm = self.context.normalize(self.lua.eval("{source='osm_row'}"))
        wild = self.context.normalize(self.lua.eval("{source='wild_lattice'}"))
        self.assertEqual(managed.landUseKey, "managed")
        self.assertEqual(osm.landUseKey, "mapped")
        self.assertEqual(wild.landUseKey, "wild")

    def test_editor_authored_context_overrides_inferred_fields(self):
        result = self.context.normalize(self.lua.eval(
            "{communityKey='coarse', habitatKey='unknown', authored={"
            "communityKey='authored_profile', habitatKey='orchard', landUseKey='managed'}}"
        ))
        self.assertEqual(result.communityKey, "authored_profile")
        self.assertEqual(result.habitatKey, "orchard")
        self.assertEqual(result.landUseKey, "managed")
        self.assertTrue(result.authored)

    def test_no_cross_role_fallback(self):
        registry = self.lua.eval(
            "{pnw={habitats={closed_forest=true}, layers={canopy={role='canopy'}}}}"
        )
        result = self.context.resolve(
            self.lua.eval("{communityKey='pnw', habitatKey='closed_forest'}"),
            registry,
        )
        self.assertIsNotNone(self.context.layer(result, "canopy"))
        self.assertIsNone(self.context.layer(result, "shrub"))
        self.assertIsNone(self.context.layer(result, "palm"))


if __name__ == "__main__":
    unittest.main()
