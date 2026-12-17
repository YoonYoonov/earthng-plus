-- Join exact RESOLVE ecoregion lookup with evidence-gated per-tile habitat context.
-- This is an opt-in adapter only: it is not loaded by generator.lua and changes no spawn path.
local M = {}

local contextModule = require('ge/extensions/e2r/vegetation_context')
local defaultRegistry = require('ge/extensions/e2r/vegetation_registry')

local function nonEmpty(value)
  return type(value) == 'string' and value ~= '' and not value:match('^%s*$')
end

local function finiteInteger(value, minimum, maximum)
  return type(value) == 'number' and value == value
      and value > -math.huge and value < math.huge
      and value % 1 == 0 and value >= minimum and value <= maximum
end

local function unresolved(reason, extra)
  local result = {status = 'unresolved', reason = reason}
  if type(extra) == 'table' then
    for key, value in pairs(extra) do result[key] = value end
  end
  return result
end

local function deepCopy(value, seen)
  if type(value) ~= 'table' then return value end
  seen = seen or {}
  if seen[value] then return seen[value] end
  local output = {}
  seen[value] = output
  for key, child in pairs(value) do
    output[deepCopy(key, seen)] = deepCopy(child, seen)
  end
  return output
end

function M.new(ecoregionResolver, dataset, cache, registry)
  if type(ecoregionResolver) ~= 'table' or type(ecoregionResolver.resolve) ~= 'function'
      or type(dataset) ~= 'table' or type(dataset.resolveTile) ~= 'function'
      or type(dataset.cacheKey) ~= 'function'
      or type(dataset.matchesEcoregionSource) ~= 'function'
      or type(dataset.matchesTileSize) ~= 'function'
      or type(cache) ~= 'table' or type(cache.resolve) ~= 'function'
      or type(registry or defaultRegistry) ~= 'table' then
    return nil, 'invalid_vegetation_context_runtime_dependencies'
  end
  local sourceSha256 = ecoregionResolver.sourceSha256
  local resolveEcoregion = ecoregionResolver.resolve
  local datasetResolveTile = dataset.resolveTile
  local datasetCacheKey = dataset.cacheKey
  local datasetMatchesEcoregionSource = dataset.matchesEcoregionSource
  local datasetMatchesTileSize = dataset.matchesTileSize
  local cacheResolve = cache.resolve
  if not nonEmpty(sourceSha256)
      or not datasetMatchesEcoregionSource(dataset, sourceSha256) then
    return nil, 'ecoregion_source_fingerprint_mismatch'
  end
  local registrySnapshot = deepCopy(registry or defaultRegistry)

  local self = {}

  -- lon/lat are used only for the exact RESOLVE polygon query.
  -- tileI/tileJ are the caller's existing deterministic game-tile indices.
  function self:resolve(longitude, latitude, tileI, tileJ, tileSizeM)
    if not datasetMatchesTileSize(dataset, tileSizeM) then
      return unresolved('habitat_tile_size_mismatch')
    end
    local eco = resolveEcoregion(ecoregionResolver, longitude, latitude)
    if type(eco) ~= 'table' or eco.status ~= 'resolved' then
      return unresolved(
        type(eco) == 'table' and (eco.reason or ('ecoregion_' .. tostring(eco.status))) or
          'invalid_ecoregion_result',
        {ecoregion = eco}
      )
    end
    if not finiteInteger(eco.ecoId, 1, 65535)
        or not finiteInteger(eco.featureIndex, 0, 4294967295) then
      return unresolved('invalid_ecoregion_identity')
    end

    -- Schema-v2 dataset records are selected by both game tile and the exact
    -- RESOLVE feature. A tile crossing a regional boundary has separate records.
    local key = datasetCacheKey(dataset, tileI, tileJ, eco.ecoId, eco.featureIndex)
    if not nonEmpty(key) then
      return unresolved('invalid_habitat_dataset_cache_key')
    end

    local tileResult = cacheResolve(cache, key, function()
      return datasetResolveTile(dataset, tileI, tileJ, tileSizeM, eco.ecoId, eco.featureIndex)
    end)
    if type(tileResult) ~= 'table' or tileResult.status ~= 'resolved'
        or type(tileResult.context) ~= 'table' then
      return unresolved(
        type(tileResult) == 'table' and (tileResult.reason or 'habitat_context_unresolved')
          or 'invalid_habitat_context_result',
        {ecoregion = eco, tile = tileResult}
      )
    end

    local input = {}
    for keyName, value in pairs(tileResult.context) do input[keyName] = value end
    input.ecoregionId = eco.ecoId
    input.ecoregionFeatureIndex = eco.featureIndex
    input.ecoregionSourceSha256 = sourceSha256

    local resolution = contextModule.resolve(input, registrySnapshot)
    if type(resolution) ~= 'table' or resolution.status ~= 'resolved' then
      return unresolved(
        type(resolution) == 'table' and (resolution.reason or 'community_profile_unresolved')
          or 'invalid_community_resolution',
        {ecoregion = eco, tile = tileResult, context = resolution and resolution.context}
      )
    end

    return {
      status = 'resolved',
      ecoregion = {
        ecoId = eco.ecoId,
        featureIndex = eco.featureIndex,
        sourceSha256 = sourceSha256,
      },
      tileKey = tileResult.tileKey,
      ecoregionKey = tileResult.ecoregionKey,
      dataset = tileResult.dataset,
      communityKey = resolution.communityKey,
      habitatKey = resolution.habitatKey,
      landUseKey = resolution.landUseKey,
      profile = resolution.profile,
      context = resolution.context,
    }
  end

  return self
end

return M
