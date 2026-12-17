-- One-shot owner for the packaged RESOLVE + vegetation-context runtime.
-- Call once when a level's local artifact paths are known; no shell/Python work is
-- required at game time. This module deliberately does not alter any spawn path.
local M = {}

local DEFAULT_TILE_SIZE_M = 500

local function nonEmpty(value)
  return type(value) == 'string' and value ~= '' and not value:match('^%s*$')
end

function M.open(config, jsonDecode, options)
  options = type(options) == 'table' and options or {}
  if type(config) ~= 'table' or type(config.ecoregionPaths) ~= 'table'
      or type(config.vegetationPaths) ~= 'table' or type(jsonDecode) ~= 'function' then
    return nil, 'invalid_vegetation_bootstrap_config'
  end

  local tileSizeM = config.tileSizeM or DEFAULT_TILE_SIZE_M
  if type(tileSizeM) ~= 'number' or tileSizeM ~= tileSizeM
      or tileSizeM <= 0 or tileSizeM >= math.huge then
    return nil, 'invalid_vegetation_bootstrap_tile_size'
  end

  local ecoregionLoader = require('ge/extensions/e2r/ecoregion_asset_loader')
  local vegetationLoader = require('ge/extensions/e2r/vegetation_context_asset_loader')
  local cacheModule = require('ge/extensions/e2r/vegetation_context_cache')
  local runtimeModule = require('ge/extensions/e2r/vegetation_context_runtime')

  local ecoregions, ecoregionError =
    ecoregionLoader.open(config.ecoregionPaths, jsonDecode, options.ecoregionCache)
  if not ecoregions then return nil, ecoregionError end

  local dataset, datasetError = vegetationLoader.open(
    config.vegetationPaths,
    jsonDecode,
    {
      expectedTileSizeM = tileSizeM,
      expectedEcoregionSourceSha256 = ecoregions.resolver.sourceSha256,
      maxShardBytes = options.maxShardBytes,
    }
  )
  if not dataset then
    ecoregions:close()
    return nil, datasetError
  end

  local cache = cacheModule.new(options.maxCacheEntries)
  local runtime, runtimeError = runtimeModule.new(ecoregions.resolver, dataset, cache)
  if not runtime then
    ecoregions:close()
    return nil, runtimeError
  end

  local closed = false
  local bundle = {
    resolver = runtime,
    ecoregions = ecoregions,
    dataset = dataset,
    cache = cache,
    tileSizeM = tileSizeM,
    sourceSha256 = ecoregions.resolver.sourceSha256,
    closed = false,
  }

  function bundle:resolve(longitude, latitude, tileI, tileJ)
    if closed then return {status = 'unresolved', reason = 'vegetation_runtime_closed'} end
    return runtime:resolve(longitude, latitude, tileI, tileJ, tileSizeM)
  end

  function bundle:close()
    if closed then return true end
    closed = true
    self.closed = true
    cache:clear()
    return ecoregions:close()
  end

  return bundle
end

return M
