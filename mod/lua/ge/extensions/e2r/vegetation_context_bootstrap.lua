-- One-shot owner for the packaged RESOLVE + vegetation-context runtime.
-- Call once when a level's local artifact paths are known; no shell/Python work is
-- required at game time. This module deliberately does not alter any spawn path.
local M = {}

local DEFAULT_TILE_SIZE_M = 500

local function nonEmpty(value)
  return type(value) == 'string' and value ~= '' and not value:match('^%s*$')
end

local function closeEcoregions(bundle)
  if type(bundle) == 'table' and type(bundle.close) == 'function' then
    pcall(bundle.close, bundle)
  end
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

  local ecoregionCallOk, ecoregions, ecoregionError =
    pcall(ecoregionLoader.open, config.ecoregionPaths, jsonDecode, options.ecoregionCache)
  if not ecoregionCallOk then return nil, 'ecoregion_asset_loader_error' end
  if not ecoregions then return nil, ecoregionError end

  local vegetationCallOk, dataset, datasetError = pcall(
    vegetationLoader.open,
    config.vegetationPaths,
    jsonDecode,
    {
      expectedTileSizeM = tileSizeM,
      expectedEcoregionSourceSha256 = ecoregions.resolver.sourceSha256,
      maxShardBytes = options.maxShardBytes,
    }
  )
  if not vegetationCallOk then
    closeEcoregions(ecoregions)
    return nil, 'vegetation_context_loader_error'
  end
  if not dataset then
    closeEcoregions(ecoregions)
    return nil, datasetError
  end

  local constructionOk, cache, runtime, runtimeError = pcall(function()
    local createdCache = cacheModule.new(options.maxCacheEntries)
    local createdRuntime, createError =
      runtimeModule.new(ecoregions.resolver, dataset, createdCache)
    if not createdRuntime then return nil, nil, createError end
    return createdCache, createdRuntime
  end)
  if not constructionOk then
    closeEcoregions(ecoregions)
    return nil, 'vegetation_runtime_construction_error'
  end
  if not runtime then
    closeEcoregions(ecoregions)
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
