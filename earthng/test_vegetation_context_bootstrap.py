"""Contract tests for the one-shot Lua vegetation runtime bootstrap.

These tests mock engine-facing loaders. They verify composition and ownership only;
they do not claim that BeamNG VFS or packaged production artifacts are available.
"""
import unittest
from pathlib import Path

from lupa.luajit21 import LuaRuntime

LUA = Path(__file__).resolve().parents[1] / "mod/lua/ge/extensions/e2r"


def load():
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("""
      __mock_state = {
        ecoregionClose = 0,
        cacheClear = 0,
        vegetationOptions = nil,
        runtimeArgs = nil,
        vegetationFailure = false,
        vegetationThrow = false,
        runtimeFailure = false,
        runtimeThrow = false,
      }
      __mock_modules = {
        ['ge/extensions/e2r/ecoregion_asset_loader'] = {
          open = function(paths, decoder, options)
            return {
              resolver = {
                sourceSha256 = string.rep('a', 64),
              },
              close = function(self)
                __mock_state.ecoregionClose = __mock_state.ecoregionClose + 1
                return true
              end,
            }
          end,
        },
        ['ge/extensions/e2r/vegetation_context_asset_loader'] = {
          open = function(paths, decoder, options)
            __mock_state.vegetationOptions = options
            if __mock_state.vegetationThrow then error('mock loader exception') end
            if __mock_state.vegetationFailure then
              return nil, 'mock_vegetation_open_failed'
            end
            return {kind = 'dataset'}
          end,
        },
        ['ge/extensions/e2r/vegetation_context_cache'] = {
          new = function(limit)
            return {
              limit = limit,
              clear = function(self)
                __mock_state.cacheClear = __mock_state.cacheClear + 1
              end,
            }
          end,
        },
        ['ge/extensions/e2r/vegetation_context_runtime'] = {
          new = function(resolver, dataset, cache)
            if __mock_state.runtimeThrow then error('mock runtime exception') end
            if __mock_state.runtimeFailure then
              return nil, 'mock_runtime_create_failed'
            end
            return {
              resolve = function(self, lon, lat, tileI, tileJ, tileSize)
                __mock_state.runtimeArgs = {lon, lat, tileI, tileJ, tileSize}
                return {status = 'resolved'}
              end,
            }
          end,
        },
      }
      require = function(name)
        local module = __mock_modules[name]
        assert(module, 'unexpected require: ' .. tostring(name))
        return module
      end
    """)
    module = lua.eval(
        'function(s) return assert(load(s, "@vegetation_context_bootstrap.lua"))() end'
    )((LUA / "vegetation_context_bootstrap.lua").read_text(encoding="utf8"))
    return lua, module


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        self.lua, self.bootstrap = load()
        self.config = self.lua.table_from({
            "ecoregionPaths": self.lua.table_from({"index": "resolve/index.json"}),
            "vegetationPaths": self.lua.table_from({
                "shard": "vegetation/context.json",
                "manifest": "vegetation/context.manifest.json",
            }),
            "tileSizeM": 500,
        })
        self.decoder = self.lua.eval("function() return {} end")

    def test_composes_exact_source_binding_and_forwards_resolve(self):
        bundle = self.bootstrap.open(
            self.config, self.decoder,
            self.lua.table_from({"maxCacheEntries": 37}),
        )
        self.assertIsNotNone(bundle)
        self.assertEqual(
            self.lua.globals()["__mock_state"].vegetationOptions.expectedEcoregionSourceSha256,
            "a" * 64,
        )
        self.assertEqual(self.lua.globals()["__mock_state"].vegetationOptions.expectedTileSizeM, 500)
        self.assertEqual(bundle.cache.limit, 37)

        result = bundle.resolve(bundle, 4.5, 51.2, -3, 8)
        self.assertEqual(result.status, "resolved")
        args = self.lua.globals()["__mock_state"].runtimeArgs
        self.assertEqual([args[i] for i in range(1, 6)], [4.5, 51.2, -3, 8, 500])

    def test_close_is_idempotent_and_invalidates_cache_once(self):
        bundle = self.bootstrap.open(self.config, self.decoder)
        self.assertTrue(bundle.close(bundle))
        self.assertTrue(bundle.close(bundle))
        state = self.lua.globals()["__mock_state"]
        self.assertEqual(state.cacheClear, 1)
        self.assertEqual(state.ecoregionClose, 1)
        self.assertTrue(bundle.closed)
        result = bundle.resolve(bundle, 0, 0, 0, 0)
        self.assertEqual(result.reason, "vegetation_runtime_closed")

    def test_failed_dataset_open_closes_ecoregion_resources(self):
        self.lua.globals()["__mock_state"].vegetationFailure = True
        bundle, error = self.bootstrap.open(self.config, self.decoder)
        self.assertIsNone(bundle)
        self.assertEqual(error, "mock_vegetation_open_failed")
        self.assertEqual(self.lua.globals()["__mock_state"].ecoregionClose, 1)

    def test_failed_runtime_creation_closes_ecoregion_resources(self):
        self.lua.globals()["__mock_state"].runtimeFailure = True
        bundle, error = self.bootstrap.open(self.config, self.decoder)
        self.assertIsNone(bundle)
        self.assertEqual(error, "mock_runtime_create_failed")
        self.assertEqual(self.lua.globals()["__mock_state"].ecoregionClose, 1)


    def test_thrown_dataset_loader_error_closes_ecoregion_resources(self):
        self.lua.globals()["__mock_state"].vegetationThrow = True
        bundle, error = self.bootstrap.open(self.config, self.decoder)
        self.assertIsNone(bundle)
        self.assertEqual(error, "vegetation_context_loader_error")
        self.assertEqual(self.lua.globals()["__mock_state"].ecoregionClose, 1)

    def test_thrown_runtime_constructor_error_closes_ecoregion_resources(self):
        self.lua.globals()["__mock_state"].runtimeThrow = True
        bundle, error = self.bootstrap.open(self.config, self.decoder)
        self.assertIsNone(bundle)
        self.assertEqual(error, "vegetation_runtime_construction_error")
        self.assertEqual(self.lua.globals()["__mock_state"].ecoregionClose, 1)

    def test_rejects_missing_artifact_paths_before_loading(self):
        bundle, error = self.bootstrap.open(
            self.lua.table_from({"ecoregionPaths": self.config.ecoregionPaths}),
            self.decoder,
        )
        self.assertIsNone(bundle)
        self.assertEqual(error, "invalid_vegetation_bootstrap_config")
        self.assertEqual(self.lua.globals()["__mock_state"].ecoregionClose, 0)


if __name__ == "__main__":
    unittest.main()
