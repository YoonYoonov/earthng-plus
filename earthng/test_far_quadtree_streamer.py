"""Lifecycle tests for the experimental EGFT streamer (no BeamNG engine required)."""
from pathlib import Path
import unittest

from lupa.luajit21 import LuaRuntime


ROOT = Path(__file__).resolve().parents[1]
STREAM = ROOT / "mod/lua/ge/extensions/e2r/far_quadtree_stream.lua"
PACK = ROOT / "mod/lua/ge/extensions/e2r/far_tile_pack.lua"
PREPARE = ROOT / "mod/lua/ge/extensions/e2r/far_quadtree_prepare.lua"
MESH = ROOT / "mod/lua/ge/extensions/e2r/far_quadtree_runtime.lua"
MODULE = ROOT / "mod/lua/ge/extensions/e2r/far_quadtree_streamer.lua"
SELECTOR = ROOT / "mod/lua/ge/extensions/e2r/far_quadtree.lua"


class FarQuadtreeStreamerTests(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(encoding="latin-1", unpack_returned_tuples=True)
        for name, path in [
            ("ge.extensions.e2r.far_quadtree", SELECTOR),
            ("ge.extensions.e2r.far_quadtree_stream", STREAM),
            ("ge.extensions.e2r.far_tile_pack", PACK),
            ("ge.extensions.e2r.far_quadtree_prepare", PREPARE),
            ("ge.extensions.e2r.far_quadtree_runtime", MESH),
        ]:
            self.lua.execute(
                "package.preload[%r] = function() return dofile(%r) end" % (name, str(path))
            )
        self.lua.execute("""
          package.preload['ge.extensions.e2r.far'] = function()
            return {
              meshConstructors = function()
                return function(x,y,z) return {x=x,y=y,z=z} end,
                  function(v,n,u) return {v=v,n=n,u=u} end,
                  function(u,v) return {u=u,v=v} end
              end,
              textureBinding = function(region)
                return {material = 'region_colour', uvAt = function(x,y) return x/1000,y/1000 end}
              end
            }
          end
        """)
        self.streamer = self.lua.execute(MODULE.read_text(encoding="utf-8"))

    def fixture(self):
        descriptor = self.lua.table_from({
            "id": "test-region",
            "manifest": "/earthng/countries/ua/regions/test-region/manifest.json",
            "farQuadtree": self.lua.table_from({
                "schema": "earthng-far-quadtree-v1", "level": 2,
                "gridAnchor": self.lua.table_from([0, 0]),
            }),
        })
        records = []
        for x in range(-1, 2):
            for y in range(-1, 2):
                records.append(self.lua.table_from({
                    "level": 2, "x": x, "y": y,
                    "path": f"earthng/countries/ua/far/v1/regions/test-region/tiles/2/{x}/{y}.egft",
                    "bounds": self.lua.table_from([x * 1024, y * 1024, (x + 1) * 1024, (y + 1) * 1024]),
                    "zOrigin": 100,
                }))
        manifest = self.lua.table_from({
            "schema": "earthng-far-quadtree-v1", "formatVersion": 1,
            "tileCount": len(records), "tiles": self.lua.table_from(records),
        })
        return descriptor, manifest

    def test_regional_tile_readiness_does_not_certify_horizon_coverage(self):
        descriptor, manifest = self.fixture()
        config = self.lua.table_from({
            "descriptor": descriptor, "manifest": manifest,
            "material": "e2rfar_grass", "radius": 80000,
        })
        instance, error = self.streamer.new(config)
        self.assertIsNone(error)
        self.assertFalse(instance.horizonReady)
        self.assertEqual(instance.horizonRadius, 0)

    def test_horizon_coverage_requires_explicit_complete_radius_certificate(self):
        descriptor, manifest = self.fixture()
        descriptor.farQuadtree.horizonComplete = True
        descriptor.farQuadtree.horizonRadius = 80000
        config = self.lua.table_from({
            "descriptor": descriptor, "manifest": manifest,
            "material": "e2rfar_grass", "radius": 80000,
        })
        instance, error = self.streamer.new(config)
        self.assertIsNone(error)
        self.assertTrue(instance.horizonReady)
        self.assertEqual(instance.horizonRadius, 80000)

    def test_horizon_certificate_must_cover_requested_runtime_radius(self):
        descriptor, manifest = self.fixture()
        descriptor.farQuadtree.horizonComplete = True
        descriptor.farQuadtree.horizonRadius = 20000
        config = self.lua.table_from({
            "descriptor": descriptor, "manifest": manifest,
            "material": "e2rfar_grass", "radius": 80000,
        })
        instance, error = self.streamer.new(config)
        self.assertIsNone(error)
        self.assertFalse(instance.horizonReady)

    def test_beamng_engine_disables_collision_before_creating_far_mesh(self):
        log = self.lua.execute("""
          local events = {}
          scenetree = {findObject = function() return nil end}
          createObject = function(class)
            local obj = {obj = {}}
            function obj:registerObject(name) events[#events + 1] = 'register:' .. name end
            function obj:addObject(child) events[#events + 1] = 'addObject' end
            function obj:setField(name, index, value)
              events[#events + 1] = 'field:' .. name .. '=' .. value
            end
            function obj:setHidden(hidden) events[#events + 1] = 'hidden:' .. tostring(hidden) end
            function obj:createMesh(meshes) events[#events + 1] = 'createMesh' end
            function obj:setPosition(position) events[#events + 1] = 'setPosition' end
            function obj:delete() end
            return obj
          end
          vec3 = function(x, y, z) return {x, y, z} end
          local engine = require('ge.extensions.e2r.far_quadtree_streamer').beamNGEngine('test-far')
          engine:create('tile', {}, {0, 0, 0})
          return events
        """)
        events = [log[i] for i in range(1, len(log) + 1)]
        collision = events.index("field:collisionType=None")
        create_mesh = events.index("createMesh")
        self.assertLess(collision, create_mesh)

    def test_beamng_constructor_reuses_far_mesh_value_types(self):
        descriptor, manifest = self.fixture()
        config = self.lua.table_from({
            "descriptor": descriptor, "manifest": manifest,
            "material": "e2rfar_grass", "uvMode": "planar",
        })
        instance, error = self.streamer.newBeamNG(config)
        self.assertIsNone(error)
        self.assertIsNotNone(instance)
        self.assertIsNotNone(instance.meshOptions.point)
        self.assertIsNotNone(instance.meshOptions.corner)
        self.assertIsNotNone(instance.meshOptions.uv)

    def test_beamng_constructor_uses_active_region_colour_binding(self):
        descriptor, manifest = self.fixture()
        source_descriptor = self.lua.table_from({
            "id": descriptor.id, "manifest": descriptor.manifest,
        })
        region_data = self.lua.table_from({"farQuadtree": descriptor.farQuadtree})
        region = self.lua.table_from({"descriptor": source_descriptor, "data": region_data})
        config = self.lua.table_from({"manifest": manifest, "region": region})
        instance, error = self.streamer.newBeamNG(config)
        self.assertIsNone(error)
        self.assertIsNotNone(instance)
        self.assertEqual(instance.descriptor.id, "test-region")
        self.assertEqual(instance.meshOptions.material, "region_colour")
        self.assertIsNotNone(instance.meshOptions.uvAt)

    def test_streamer_creates_tiles_with_bounded_budget(self):
        descriptor, manifest = self.fixture()
        engine = self.lua.execute("""
          local E = {created = {}, visible = {}, deleted = {}}
          function E:create(name, mesh, position)
            local obj = {name = name, mesh = mesh, position = position}
            self.created[#self.created + 1] = obj
            return obj
          end
          function E:setVisible(obj, visible) self.visible[obj.name] = visible end
          function E:destroy(obj) self.deleted[#self.deleted + 1] = obj.name end
          return E
        """)
        tile_payload = self.lua.execute("""
          local ffi = require('ffi')
          return {
            level = 2, x = 0, y = 0, vertexCount = 3, triangleCount = 1,
            positions = ffi.new('float[9]', {0,0,0, 100,0,0, 0,100,0}),
            normals = ffi.new('float[9]', {0,0,1, 0,0,1, 0,0,1}),
            paletteUV = ffi.new('float[6]', {0,0, 1,0, 0,1}),
            planarUV = ffi.new('float[6]', {0,0, 1,0, 0,1}),
            indices = ffi.new('uint32_t[3]', {0,1,2})
          }
        """)
        read = self.lua.eval("function(payload) return function() return payload end end")(tile_payload)
        config = self.lua.table_from({
            "descriptor": descriptor, "manifest": manifest, "engine": engine,
            "material": "e2rfar_grass", "radius": 120,
            "createBudget": 1, "removeBudget": 1, "readTile": read,
        })
        instance, error = self.streamer.new(config)
        self.assertIsNone(error)
        stats, update_error = instance.update(instance, 0, 0)
        self.assertIsNone(update_error)
        self.assertEqual(stats.created, 1)
        self.assertEqual(len(engine.created), 1)
        self.assertEqual(engine.visible[engine.created[1].name], True)
        self.assertLessEqual(stats.created, 1)
        self.assertEqual(stats.readCalls, 1)
        self.assertEqual(stats.meshCalls, 1)
        self.assertEqual(stats.createCalls, 1)
        self.assertGreaterEqual(stats.readMs, 0)
        self.assertGreaterEqual(stats.meshMs, 0)
        self.assertGreaterEqual(stats.createMs, 0)
        self.assertGreaterEqual(stats.updateMs, 0)

    def test_mesh_creation_budget_adapts_to_measured_scene_cost(self):
        descriptor, manifest = self.fixture()
        engine = self.lua.execute("""
          local E = {created = {}, visible = {}}
          function E:create(name, mesh, position)
            local obj = {name = name, mesh = mesh}
            self.created[#self.created + 1] = obj
            return obj
          end
          function E:setVisible(obj, visible) self.visible[obj.name] = visible end
          function E:destroy(obj) end
          return E
        """)
        tile_payload = self.lua.execute("""
          local ffi = require('ffi')
          return {
            level = 2, x = 0, y = 0, vertexCount = 3, triangleCount = 1,
            positions = ffi.new('float[9]', {0,0,0, 100,0,0, 0,100,0}),
            normals = ffi.new('float[9]', {0,0,1, 0,0,1, 0,0,1}),
            paletteUV = ffi.new('float[6]', {0,0, 1,0, 0,1}),
            planarUV = ffi.new('float[6]', {0,0, 1,0, 0,1}),
            indices = ffi.new('uint32_t[3]', {0,1,2})
          }
        """)
        read = self.lua.eval("function(payload) return function() return payload end end")(tile_payload)
        config = self.lua.table_from({
            "descriptor": descriptor, "manifest": manifest, "engine": engine,
            "material": "e2rfar_grass", "radius": 120, "readTile": read,
            "createBudgetMs": 4, "removeBudget": 0,
        })
        instance, error = self.streamer.new(config)
        self.assertIsNone(error)
        self.lua.execute("""
          local ticks = 0
          os.clock = function() ticks = ticks + 0.0001; return ticks end
          local stream = require('ge.extensions.e2r.far_quadtree_stream')
          stream.selectAvailable = function()
            local tiles = {}
            for i = 1, 3 do
              tiles[i] = {key = 'adaptive-' .. i, level = 2, i = i, j = 0, distance = i,
                record = {bounds = {(i - 1) * 100, 0, i * 100, 100}, zOrigin = 0}}
            end
            return tiles, {missing = 0, availableCount = 3}
          end
        """)
        first, update_error = instance.update(instance, 0, 0)
        self.assertIsNone(update_error)
        self.assertEqual(len(engine.created), 1, "start conservatively with one scene object")
        self.assertEqual(first.createBudget, 1)
        second, update_error = instance.update(instance, 0, 0)
        self.assertIsNone(update_error)
        self.assertGreaterEqual(second.createBudget, 1)
        self.assertLessEqual(second.createBudget, second.createBudgetMax)
        self.assertEqual(len(engine.created), 3, "cheap scene creation should use the measured budget")
        self.assertGreaterEqual(second.createBudgetMs, 4)

        disabled_config = self.lua.table_from({
            "descriptor": descriptor, "manifest": manifest, "engine": engine,
            "material": "e2rfar_grass", "radius": 120, "readTile": read,
            "createBudget": 0, "removeBudget": 0,
        })
        disabled, error = self.streamer.new(disabled_config)
        self.assertIsNone(error)
        disabled_stats, update_error = disabled.update(disabled, 0, 0)
        self.assertIsNone(update_error)
        self.assertEqual(disabled_stats.createBudget, 0)
        self.assertEqual(disabled_stats.created, 0)

    def test_worker_preparation_applies_height_offset_and_affine_colour_uv(self):
        result = self.lua.execute("""
          local ffi = require('ffi')
          local prepare = require('ge.extensions.e2r.far_quadtree_prepare')
          local tile = {
            level = 3, x = -2, y = 4, vertexCount = 1, triangleCount = 1,
            positions = ffi.new('float[3]', {10, 20, 5}),
            normals = ffi.new('float[3]', {0, 0, 1}),
            paletteUV = ffi.new('float[2]', {0.25, 0.5}),
            planarUV = ffi.new('float[2]', {0.1, 0.2}),
            indices = ffi.new('uint32_t[3]', {0, 0, 0}),
          }
          local chunks = assert(prepare.encode(tile,
            {bounds = {1000, 2000, 2024, 3024}, zOrigin = 50},
            {sink = 2, uvMode = 'planar',
             uvTransform = {u0 = 0.1, v0 = 0.2, ux = 0.001, vx = 0,
                            uy = 0, vy = -0.001}}))
          local decoded = assert(prepare.parse(table.concat(chunks),
            {level = 3, x = -2, y = 4}))
          return decoded.positions[0], decoded.positions[1], decoded.positions[2],
            decoded.uvs[0], decoded.uvs[1], decoded.prepared
        """)
        self.assertAlmostEqual(result[0], 10)
        self.assertAlmostEqual(result[1], 20)
        self.assertAlmostEqual(result[2], 53)
        self.assertAlmostEqual(result[3], 1.11, places=5)
        self.assertAlmostEqual(result[4], -1.82, places=5)
        self.assertTrue(result[5])

    def test_decoded_tile_cache_is_byte_bounded_and_evicts_oldest(self):
        cache = self.lua.table()
        stats = self.lua.table()
        owner = self.lua.table_from({
            "dataCache": cache, "dataCacheBytes": 0, "dataCacheClock": 0,
            "dataCacheLimit": 52, "stats": stats,
        })
        tile_a = self.lua.table_from({"vertexCount": 1, "triangleCount": 1})
        tile_b = self.lua.table_from({"vertexCount": 1, "triangleCount": 1})
        self.assertTrue(self.streamer.cacheDecoded(owner, "a", tile_a))
        self.assertTrue(self.streamer.cacheDecoded(owner, "b", tile_b))
        self.assertEqual(owner.dataCacheBytes, 52)
        self.assertIsNone(cache["a"])
        self.assertIsNotNone(cache["b"])
        self.assertEqual(stats.dataCacheEvictions, 1)
        restored = self.streamer.takeDecoded(owner, "b")
        self.assertEqual(restored.vertexCount, 1)
        self.assertEqual(owner.dataCacheBytes, 0)
        self.assertEqual(stats.dataCacheHits, 1)

    def test_worker_pool_stages_egft_before_ge_creates_mesh(self):
        descriptor, manifest = self.fixture()
        engine = self.lua.execute("""
          local E = {created = {}, visible = {}}
          function E:create(name, mesh, position)
            local obj = {name = name, mesh = mesh, position = position}
            self.created[#self.created + 1] = obj
            return obj
          end
          function E:setVisible(obj, visible) self.visible[obj.name] = visible end
          function E:destroy(obj) end
          return E
        """)
        tile_payload = self.lua.execute("""
          local ffi = require('ffi')
          return {
            level = 2, x = 0, y = 0, vertexCount = 3, triangleCount = 1,
            positions = ffi.new('float[9]', {0,0,0, 100,0,0, 0,100,0}),
            normals = ffi.new('float[9]', {0,0,1, 0,0,1, 0,0,1}),
            paletteUV = ffi.new('float[6]', {0,0, 1,0, 0,1}),
            planarUV = ffi.new('float[6]', {0,0, 1,0, 0,1}),
            indices = ffi.new('uint32_t[3]', {0,1,2})
          }
        """)
        support = self.lua.execute("""
          local payload = ...
          local source = {}
          function source.tilePath(descriptor, level, x, y) return '/mounted/source.egft' end
          local prepare = require('ge.extensions.e2r.far_quadtree_prepare')
          local record = {bounds = {0, 0, 1024, 1024}, zOrigin = 100}
          local chunks = assert(prepare.encode(payload, record, {sink = 2, uvMode = 'planar'}))
          local staged = table.concat(chunks)
          local pool = {submitted = 0, forgotten = {}}
          function pool.submit(args) pool.submitted = pool.submitted + 1; pool.args = args; return 91 end
          function pool.parts(id)
            return {
              {kind = 'farPrepared', a = '/temp/e2r_tiles/worker/5_0_91.egm', bytes = #staged},
              {kind = 'done', a = '', bytes = #staged},
            }
          end
          function pool.forget(path) pool.forgotten[#pool.forgotten + 1] = path end
          function pool.cancel(id) end
          local oldOpen = io.open
          io.open = function(path, mode)
            if path == '/temp/e2r_tiles/worker/5_0_91.egm' and mode == 'rb' then
              return {read = function() return staged end, close = function() end}
            end
            return oldOpen(path, mode)
          end
          return source, pool
        """, tile_payload)
        reader, pool = support[1], support[2]
        config = self.lua.table_from({
            "descriptor": descriptor, "manifest": manifest, "engine": engine,
            "reader": reader, "workerPool": pool, "workerReadBudget": 1,
            "material": "e2rfar_grass", "radius": 120, "sink": 2,
            "createBudget": 1, "removeBudget": 1,
        })
        instance, error = self.streamer.new(config)
        self.assertIsNone(error)
        first, update_error = instance.update(instance, 0, 0)
        self.assertIsNone(update_error)
        self.assertEqual(first.created, 0)
        self.assertEqual(first.pending, 1)
        self.assertEqual(pool.submitted, 1)
        second, update_error = instance.update(instance, 0, 0)
        self.assertIsNone(update_error)
        self.assertEqual(second.created, 1)
        self.assertEqual(second.workerCompleted, 1)
        self.assertEqual(len(engine.created), 1)
        self.assertAlmostEqual(engine.created[1].mesh.verts[1].z, 98)
        self.assertEqual(len(pool.forgotten), 1)
        self.assertEqual(pool.args.kind, "farPrepare")
        self.assertEqual(pool.args.i, 2)
        self.assertEqual(pool.args.j, 0)
        self.assertEqual(pool.args.k, 0)
        self.assertEqual(pool.args.sink, 2)

    def test_empty_selection_is_never_ready_for_handoff(self):
        descriptor, manifest = self.fixture()
        engine = self.lua.execute("""
          local E = {}
          function E:create(name, mesh, position) return {name = name} end
          function E:setVisible(obj, visible) end
          function E:destroy(obj) end
          return E
        """)
        config = self.lua.table_from({
            "descriptor": descriptor, "manifest": manifest, "engine": engine,
            "material": "e2rfar_grass", "visible": False,
        })
        instance, error = self.streamer.new(config)
        self.assertIsNone(error)
        stream = self.lua.eval("require('ge.extensions.e2r.far_quadtree_stream')")
        stream.selectAvailable = self.lua.eval(
            "function() return {}, {missing = 0, availableCount = 0} end"
        )
        stats, update_error = instance.update(instance, 0, 0)
        self.assertIsNone(update_error)
        self.assertEqual(stats.selected, 0)
        self.assertFalse(stats.ready)

    def test_update_readiness_stays_false_when_tile_visibility_fails(self):
        descriptor, manifest = self.fixture()
        engine = self.lua.execute("""
          local E = {created = {}}
          function E:create(name, mesh, position)
            local obj = {name = name}; self.created[#self.created + 1] = obj; return obj
          end
          function E:setVisible(obj, visible)
            if visible then error('synthetic update visibility failure') end
          end
          function E:destroy(obj) end
          return E
        """)
        tile_payload = self.lua.execute("""
          local ffi = require('ffi')
          return {
            vertexCount = 3, triangleCount = 1,
            positions = ffi.new('float[9]', {0,0,0, 100,0,0, 0,100,0}),
            normals = ffi.new('float[9]', {0,0,1, 0,0,1, 0,0,1}),
            paletteUV = ffi.new('float[6]', {0,0, 1,0, 0,1}),
            planarUV = ffi.new('float[6]', {0,0, 1,0, 0,1}),
            indices = ffi.new('uint32_t[3]', {0,1,2})
          }
        """)
        read = self.lua.eval("function(payload) return function() return payload end end")(tile_payload)
        config = self.lua.table_from({
            "descriptor": descriptor, "manifest": manifest, "engine": engine,
            "material": "e2rfar_grass", "radius": 120,
            "createBudget": 1, "visible": True, "readTile": read,
        })
        instance, error = self.streamer.new(config)
        self.assertIsNone(error)
        stream = self.lua.eval("require('ge.extensions.e2r.far_quadtree_stream')")
        stream.selectAvailable = self.lua.eval("""
          function()
            return {{key = 'only', level = 2, i = 0, j = 0,
              record = {bounds = {0, 0, 100, 100}, zOrigin = 0}}},
              {missing = 0, availableCount = 1}
          end
        """)
        stats, update_error = instance.update(instance, 0, 0)
        self.assertIsNone(update_error)
        self.assertFalse(stats.ready)
        self.assertFalse(stats.visibilityConsistent)
        self.assertIn('synthetic update visibility failure', stats.lastError)

    def test_visibility_failure_does_not_claim_handoff_success(self):
        descriptor, manifest = self.fixture()
        engine = self.lua.execute("""
          local E = {created = {}}
          function E:create(name, mesh, position)
            local obj = {name = name}; self.created[#self.created + 1] = obj; return obj
          end
          function E:setVisible(obj, visible)
            if visible then error('synthetic reveal failure') end
          end
          function E:destroy(obj) end
          return E
        """)
        tile_payload = self.lua.execute("""
          local ffi = require('ffi')
          return {
            vertexCount = 3, triangleCount = 1,
            positions = ffi.new('float[9]', {0,0,0, 100,0,0, 0,100,0}),
            normals = ffi.new('float[9]', {0,0,1, 0,0,1, 0,0,1}),
            paletteUV = ffi.new('float[6]', {0,0, 1,0, 0,1}),
            planarUV = ffi.new('float[6]', {0,0, 1,0, 0,1}),
            indices = ffi.new('uint32_t[3]', {0,1,2})
          }
        """)
        read = self.lua.eval("function(payload) return function() return payload end end")(tile_payload)
        config = self.lua.table_from({
            "descriptor": descriptor, "manifest": manifest, "engine": engine,
            "material": "e2rfar_grass", "radius": 120,
            "createBudget": 1, "visible": False, "readTile": read,
        })
        instance, error = self.streamer.new(config)
        self.assertIsNone(error)
        instance.update(instance, 0, 0)
        ok, errors = instance.setVisible(instance, True)
        self.assertFalse(ok)
        self.assertGreater(errors, 0)
        self.assertFalse(instance.visible)
        # A failed operation is retried even when the last tracked state already
        # equals the requested value; the engine's actual state may be unknown.
        recovered, recovery_errors = instance.setVisible(instance, False)
        self.assertTrue(recovered)
        self.assertEqual(recovery_errors, 0)

    def test_visible_lod_swap_keeps_old_coverage_until_replacement_is_complete(self):
        descriptor, manifest = self.fixture()
        engine = self.lua.execute("""
          local E = {created = {}, visible = {}, deleted = {}}
          function E:create(name, mesh, position)
            local obj = {name = name}; self.created[name] = obj; return obj
          end
          function E:setVisible(obj, visible) self.visible[obj.name] = visible end
          function E:destroy(obj) self.deleted[#self.deleted + 1] = obj.name end
          return E
        """)
        tile_payload = self.lua.execute("""
          local ffi = require('ffi')
          return {
            vertexCount = 3, triangleCount = 1,
            positions = ffi.new('float[9]', {0,0,0, 100,0,0, 0,100,0}),
            normals = ffi.new('float[9]', {0,0,1, 0,0,1, 0,0,1}),
            paletteUV = ffi.new('float[6]', {0,0, 1,0, 0,1}),
            planarUV = ffi.new('float[6]', {0,0, 1,0, 0,1}),
            indices = ffi.new('uint32_t[3]', {0,1,2})
          }
        """)
        read = self.lua.eval("function(payload) return function() return payload end end")(tile_payload)
        config = self.lua.table_from({
            "descriptor": descriptor, "manifest": manifest, "engine": engine,
            "material": "e2rfar_grass", "radius": 120,
            "createBudget": 1, "removeBudget": 8, "visible": True, "readTile": read,
        })
        instance, error = self.streamer.new(config)
        self.assertIsNone(error)
        stream = self.lua.eval("require('ge.extensions.e2r.far_quadtree_stream')")
        stream.selectAvailable = self.lua.eval("""
          function(index, x, y)
            local function tile(key, i)
              return {key = key, level = 2, i = i, j = 0, distance = i,
                record = {bounds = {i * 10, 0, (i + 1) * 10, 10}, zOrigin = 0}}
            end
            if x == 0 then return {tile('old', 0)}, {missing = 0, availableCount = 1} end
            return {tile('new-a', 1), tile('new-b', 2)}, {missing = 0, availableCount = 2}
          end
        """)
        stats, update_error = instance.update(instance, 0, 0)
        self.assertIsNone(update_error)
        self.assertTrue(stats.ready)
        self.assertTrue(engine.visible["E2R_NG_test-region_old"])

        stats, update_error = instance.update(instance, 1, 0)
        self.assertIsNone(update_error)
        self.assertFalse(stats.ready)
        self.assertTrue(engine.visible["E2R_NG_test-region_old"])
        self.assertFalse(engine.visible["E2R_NG_test-region_new_a"])
        self.assertGreater(stats.staleCached, 0)
        self.assertEqual(len(engine.deleted), 0)

        stats, update_error = instance.update(instance, 1, 0)
        self.assertIsNone(update_error)
        self.assertTrue(stats.ready)
        self.assertFalse(engine.visible["E2R_NG_test-region_old"])
        self.assertTrue(engine.visible["E2R_NG_test-region_new_a"])
        self.assertTrue(engine.visible["E2R_NG_test-region_new_b"])
        self.assertIn("E2R_NG_test-region_old", engine.deleted)

    def test_readiness_waits_for_every_selected_tile(self):
        descriptor, manifest = self.fixture()
        engine = self.lua.execute("""
          local E = {created = {}, visible = {}}
          function E:create(name, mesh, position)
            local obj = {name = name}; self.created[#self.created + 1] = obj; return obj
          end
          function E:setVisible(obj, visible) self.visible[obj.name] = visible end
          function E:destroy(obj) end
          return E
        """)
        tile_payload = self.lua.execute("""
          local ffi = require('ffi')
          return {
            level = 2, x = 0, y = 0, vertexCount = 3, triangleCount = 1,
            positions = ffi.new('float[9]', {0,0,0, 100,0,0, 0,100,0}),
            normals = ffi.new('float[9]', {0,0,1, 0,0,1, 0,0,1}),
            paletteUV = ffi.new('float[6]', {0,0, 1,0, 0,1}),
            planarUV = ffi.new('float[6]', {0,0, 1,0, 0,1}),
            indices = ffi.new('uint32_t[3]', {0,1,2})
          }
        """)
        read = self.lua.eval("function(payload) return function() return payload end end")(tile_payload)
        config = self.lua.table_from({
            "descriptor": descriptor, "manifest": manifest, "engine": engine,
            "material": "e2rfar_grass", "radius": 120,
            "createBudget": 1, "visible": False, "readTile": read,
        })
        instance, error = self.streamer.new(config)
        self.assertIsNone(error)
        stats, update_error = instance.update(instance, 0, 0)
        self.assertIsNone(update_error)
        self.assertFalse(stats.ready)
        self.assertGreater(stats.selected, stats.selectedCached)
        for _ in range(8):
            stats, update_error = instance.update(instance, 0, 0)
            self.assertIsNone(update_error)
            if stats.ready:
                break
        self.assertTrue(stats.ready)
        self.assertEqual(stats.selected, stats.selectedCached)
        self.assertEqual(stats.pending, 0)
        self.assertEqual(stats.queuedCreate, 0)

    def test_readiness_waits_for_stale_tile_cleanup_after_camera_move(self):
        descriptor, manifest = self.fixture()
        engine = self.lua.execute("""
          local E = {created = {}, deleted = {}}
          function E:create(name, mesh, position)
            local obj = {name = name}; self.created[#self.created + 1] = obj; return obj
          end
          function E:setVisible(obj, visible) end
          function E:destroy(obj) self.deleted[#self.deleted + 1] = obj.name end
          return E
        """)
        tile_payload = self.lua.execute("""
          local ffi = require('ffi')
          return {
            vertexCount = 3, triangleCount = 1,
            positions = ffi.new('float[9]', {0,0,0, 100,0,0, 0,100,0}),
            normals = ffi.new('float[9]', {0,0,1, 0,0,1, 0,0,1}),
            paletteUV = ffi.new('float[6]', {0,0, 1,0, 0,1}),
            planarUV = ffi.new('float[6]', {0,0, 1,0, 0,1}),
            indices = ffi.new('uint32_t[3]', {0,1,2})
          }
        """)
        read = self.lua.eval("function(payload) return function() return payload end end")(tile_payload)
        config = self.lua.table_from({
            "descriptor": descriptor, "manifest": manifest, "engine": engine,
            "material": "e2rfar_grass", "radius": 120,
            "createBudget": 8, "removeBudget": 0, "visible": False, "readTile": read,
        })
        instance, error = self.streamer.new(config)
        self.assertIsNone(error)
        stats, update_error = instance.update(instance, 0, 0)
        self.assertIsNone(update_error)
        self.assertTrue(stats.ready)
        stats, update_error = instance.update(instance, 1024, 0)
        self.assertIsNone(update_error)
        self.assertFalse(stats.ready)
        self.assertGreater(stats.staleCached, 0)
        instance.removeBudget = 8
        stats, update_error = instance.update(instance, 1024, 0)
        self.assertIsNone(update_error)
        self.assertTrue(stats.ready)
        self.assertEqual(stats.staleCached, 0)
        self.assertGreater(len(engine.deleted), 0)

    def test_readiness_rejects_missing_selected_coverage(self):
        descriptor, manifest = self.fixture()
        # Rebuild the Lua array without one root tile (avoid sparse Lua arrays).
        kept = [manifest.tiles[i] for i in range(2, len(manifest.tiles) + 1)]
        manifest.tiles = self.lua.table_from(kept)
        manifest.tileCount = len(kept)
        engine = self.lua.execute("""
          local E = {}
          function E:create(name, mesh, position) return {name = name} end
          function E:setVisible(obj, visible) end
          function E:destroy(obj) end
          return E
        """)
        tile_payload = self.lua.execute("""
          local ffi = require('ffi')
          return {
            vertexCount = 3, triangleCount = 1,
            positions = ffi.new('float[9]', {0,0,0, 100,0,0, 0,100,0}),
            normals = ffi.new('float[9]', {0,0,1, 0,0,1, 0,0,1}),
            paletteUV = ffi.new('float[6]', {0,0, 1,0, 0,1}),
            planarUV = ffi.new('float[6]', {0,0, 1,0, 0,1}),
            indices = ffi.new('uint32_t[3]', {0,1,2})
          }
        """)
        read = self.lua.eval("function(payload) return function() return payload end end")(tile_payload)
        config = self.lua.table_from({
            "descriptor": descriptor, "manifest": manifest, "engine": engine,
            "material": "e2rfar_grass", "radius": 120,
            "createBudget": 8, "visible": False, "readTile": read,
        })
        instance, error = self.streamer.new(config)
        self.assertIsNone(error)
        stats, update_error = instance.update(instance, 0, 0)
        self.assertIsNone(update_error)
        self.assertGreater(stats.missing, 0)
        self.assertFalse(stats.ready)

    def test_hidden_preload_does_not_reveal_new_meshes(self):
        descriptor, manifest = self.fixture()
        engine = self.lua.execute("""
          local E = {created = {}, visible = {}}
          function E:create(name, mesh, position)
            local obj = {name = name}; self.created[#self.created + 1] = obj; return obj
          end
          function E:setVisible(obj, visible) self.visible[obj.name] = visible end
          function E:destroy(obj) end
          return E
        """)
        tile_payload = self.lua.execute("""
          local ffi = require('ffi')
          return {
            level = 2, x = 0, y = 0, vertexCount = 3, triangleCount = 1,
            positions = ffi.new('float[9]', {0,0,0, 100,0,0, 0,100,0}),
            normals = ffi.new('float[9]', {0,0,1, 0,0,1, 0,0,1}),
            paletteUV = ffi.new('float[6]', {0,0, 1,0, 0,1}),
            planarUV = ffi.new('float[6]', {0,0, 1,0, 0,1}),
            indices = ffi.new('uint32_t[3]', {0,1,2})
          }
        """)
        read = self.lua.eval("function(payload) return function() return payload end end")(tile_payload)
        config = self.lua.table_from({
            "descriptor": descriptor, "manifest": manifest, "engine": engine,
            "material": "e2rfar_grass", "radius": 120,
            "createBudget": 1, "visible": False, "readTile": read,
        })
        instance, error = self.streamer.new(config)
        self.assertIsNone(error)
        stats, update_error = instance.update(instance, 0, 0)
        self.assertIsNone(update_error)
        self.assertEqual(stats.created, 1)
        self.assertEqual(len(engine.visible), 0)
        self.assertFalse(instance.visible)
        ok, errors = instance.setVisible(instance, True)
        self.assertTrue(ok)
        self.assertEqual(errors, 0)
        self.assertTrue(instance.visible)
        self.assertTrue(engine.visible[engine.created[1].name])

    def test_retries_failed_reads_and_does_not_cache_partial_objects(self):
        descriptor, manifest = self.fixture()
        engine = self.lua.execute("""
          local E = {created = {}, visible = {}, deleted = {}}
          function E:create(name, mesh, position) error('synthetic create failure') end
          function E:setVisible(obj, visible) self.visible[obj.name] = visible end
          function E:destroy(obj) self.deleted[#self.deleted + 1] = obj.name end
          return E
        """)
        read = self.lua.eval("function() return nil, 'missing tile' end")
        config = self.lua.table_from({
            "descriptor": descriptor, "manifest": manifest, "engine": engine,
            "material": "e2rfar_grass", "radius": 120,
            "createBudget": 1, "readTile": read,
        })
        instance, error = self.streamer.new(config)
        self.assertIsNone(error)
        stats, update_error = instance.update(instance, 0, 0)
        self.assertIsNone(update_error)
        self.assertEqual(stats.failed, 1)
        self.assertEqual(stats.cached, 0)
        self.assertEqual(len(engine.created), 0)

    def test_shutdown_destroys_cached_objects(self):
        descriptor, manifest = self.fixture()
        engine = self.lua.execute("""
          local E = {created = {}, visible = {}, deleted = {}}
          function E:create(name, mesh, position)
            local obj = {name = name}; self.created[#self.created + 1] = obj; return obj
          end
          function E:setVisible(obj, visible) self.visible[obj.name] = visible end
          function E:destroy(obj) self.deleted[#self.deleted + 1] = obj.name end
          return E
        """)
        tile_payload = self.lua.execute("""
          local ffi = require('ffi')
          return {
            vertexCount = 3, triangleCount = 1,
            positions = ffi.new('float[9]', {0,0,0, 100,0,0, 0,100,0}),
            normals = ffi.new('float[9]', {0,0,1, 0,0,1, 0,0,1}),
            paletteUV = ffi.new('float[6]', {0,0, 1,0, 0,1}),
            planarUV = ffi.new('float[6]', {0,0, 1,0, 0,1}),
            indices = ffi.new('uint32_t[3]', {0,1,2})
          }
        """)
        read = self.lua.eval("function(payload) return function() return payload end end")(tile_payload)
        config = self.lua.table_from({
            "descriptor": descriptor, "manifest": manifest, "engine": engine,
            "material": "e2rfar_grass", "radius": 120,
            "createBudget": 1, "readTile": read,
        })
        instance, error = self.streamer.new(config)
        self.assertIsNone(error)
        instance.update(instance, 0, 0)
        ok, count = instance.shutdown(instance)
        self.assertTrue(ok)
        self.assertEqual(count, 0)
        self.assertEqual(len(engine.deleted), 1)


    def test_camera_motion_prediction_is_bounded_and_resets_on_teleport(self):
        descriptor, manifest = self.fixture()
        config = self.lua.table_from({
            "descriptor": descriptor, "manifest": manifest,
            "material": "e2rfar_grass", "radius": 80000,
            "visible": False,
        })
        instance, error = self.streamer.new(config)
        self.assertIsNone(error)
        stream = self.lua.eval("require('ge.extensions.e2r.far_quadtree_stream')")
        stream.selectAvailable = self.lua.eval(
            "function() return {}, {missing = 0, availableCount = 0} end"
        )
        instance.update(instance, 0, 0)
        instance.update(instance, 0.01, 0)
        prediction = instance.cameraPrediction
        self.assertIsNotNone(prediction)
        self.assertGreater(prediction.x, 0.01)
        self.assertLessEqual(prediction.horizon, 2.0)
        instance.update(instance, 10000, 10000)
        self.assertIsNone(instance.cameraPrediction)


    def test_speculative_prefetch_stays_hidden_and_does_not_block_selected_readiness(self):
        descriptor, manifest = self.fixture()
        engine = self.lua.execute("""
          local E = {}
          function E:create(name, mesh, position) error('speculative tile must not create a scene mesh') end
          function E:setVisible(obj, visible) end
          function E:destroy(obj) end
          return E
        """)
        support = self.lua.execute("""
          local pool = {submitted = {}, forgotten = {}}
          function pool.submit(args)
            self.submitted[#self.submitted + 1] = args
            return #self.submitted
          end
          function pool.parts(id) return {} end
          function pool.cancel(id) end
          function pool.forget(path) self.forgotten[#self.forgotten + 1] = path end
          return pool
        """)
        config = self.lua.table_from({
            "descriptor": descriptor, "manifest": manifest, "engine": engine,
            "workerPool": support, "workerReadBudget": 2, "prefetchBudget": 1,
            "prefetchRadius": 500, "material": "e2rfar_grass",
            "radius": 120, "visible": False,
        })
        instance, error = self.streamer.new(config)
        self.assertIsNone(error)
        instance.cache["current"] = self.lua.table_from({
            "handle": self.lua.table(), "name": "current",
            "record": self.lua.table(), "visible": False,
        })
        instance.lastCamera = self.lua.table_from({
            "x": 0, "y": 0, "time": self.lua.eval("os.clock() * 1000") - 1000,
        })
        stream = self.lua.eval("require('ge.extensions.e2r.far_quadtree_stream')")
        stream.selectAvailable = self.lua.eval("""
          function(index, x, y, opts)
            local function tile(key, i, distance)
              return {{key = key, level = 2, i = i, j = 0, distance = distance,
                record = {bounds = {i * 1024, 0, (i + 1) * 1024, 1024}, zOrigin = 0}}}
            end
            if x >= 100 then return tile('ahead', 1, 0), {missing = 0, availableCount = 1} end
            return tile('current', 0, 0), {missing = 0, availableCount = 1}
          end
        """)
        stats, update_error = instance.update(instance, 20, 0)
        self.assertIsNone(update_error)
        self.assertTrue(stats.ready)
        self.assertEqual(stats.selected, 1)
        self.assertEqual(stats.selectedCached, 1)
        self.assertEqual(stats.pending, 1)
        self.assertEqual(stats.prefetchCandidates, 1)
        self.assertEqual(stats.prefetchSubmitted, 1)
        self.assertEqual(len(support.submitted), 1)
        self.assertEqual(support.submitted[1].i, 2)
        self.assertEqual(support.submitted[1].j, 1)


    def test_worker_jobs_survive_camera_turn_away(self):
        descriptor, manifest = self.fixture()
        engine = self.lua.execute("""
          local E = {}
          function E:create(name, mesh, position) return {name = name} end
          function E:setVisible(obj, visible) end
          function E:destroy(obj) end
          return E
        """)
        support = self.lua.execute("""
          local pool = {submitted = {}, cancelled = {}, forgotten = {}}
          function pool.submit(args)
            self.submitted[#self.submitted + 1] = args
            return #self.submitted
          end
          function pool.parts(id) return {} end
          function pool.cancel(id) self.cancelled[#self.cancelled + 1] = id end
          function pool.forget(path) self.forgotten[#self.forgotten + 1] = path end
          return pool
        """)
        config = self.lua.table_from({
            "descriptor": descriptor, "manifest": manifest, "engine": engine,
            "workerPool": support, "workerReadBudget": 2,
            "prefetchBudget": 0, "material": "e2rfar_grass",
            "radius": 120, "visible": False,
        })
        instance, error = self.streamer.new(config)
        self.assertIsNone(error)
        stream = self.lua.eval("require('ge.extensions.e2r.far_quadtree_stream')")
        stream.selectAvailable = self.lua.eval("""
          function(index, x)
            local key = x == 0 and 'tile-a' or 'tile-b'
            local i = x == 0 and 0 or 1
            return {{key = key, level = 2, i = i, j = 0, distance = 0,
              record = {bounds = {i * 100, 0, (i + 1) * 100, 100}, zOrigin = 0}}},
              {missing = 0, availableCount = 1}
          end
        """)
        first, update_error = instance.update(instance, 0, 0)
        self.assertIsNone(update_error)
        self.assertTrue(instance.pending["tile-a"])
        second, update_error = instance.update(instance, 1, 0)
        self.assertIsNone(update_error)
        self.assertTrue(instance.pending["tile-a"],
                        "turning away must not discard an in-flight tile job")
        self.assertTrue(instance.pending["tile-b"])
        self.assertEqual(len(support.cancelled), 0)
        self.assertEqual(len(support.submitted), 2)


if __name__ == "__main__":
    unittest.main()
