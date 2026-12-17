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

local function cacheKeyPart(value)
  local text = tostring(value)
  return tostring(#text) .. ':' .. text
end

local function unresolved(reason, extra)
  local result = {status = 'unresolved', reason = reason}
  if type(extra) == 'table' then
    for key, value in pairs(extra) do result[key] = value end
  end
  return result
end

-- Dependencies are constructed by the caller after the RESOLVE artifact bundle,
-- offline tile shard and bounded cache have each been loaded and validated.
function M.new(ecoregionResolver, dataset, cache, registry)
  if type(ecoregionResolver) ~= 'table' or type(ecoregionResolver.resolve) ~= 'function'
      or type(dataset) ~= 'table' or type(dataset.resolveTile) ~= 'function'
      or type(dataset.cacheKey) ~= 'function'
      or type(cache) ~= 'table' or type(cache.resolve) ~= 'function'
      or type(registry or defaultRegistry) ~= 'table' then
    return nil, 'invalid_vegetation_context_runtime_dependencies'
  end

  registry = registry or defaultRegistry

  local self = {}

  -- lon/lat are used only for the exact RESOLVE polygon query.
  -- tileI/tileJ are the caller's existing deterministic game-tile indices.
  function self:resolve(longitude, latitude, tileI, tileJ, tileSizeM)
    local eco = ecoregionResolver:resolve(longitude, latitude)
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

    local baseKey = dataset:cacheKey(tileI, tileJ)
    if not nonEmpty(baseKey) then
      return unresolved('invalid_habitat_dataset_cache_key')
    end

    -- A game tile can straddle an ecoregion boundary. Include the exact RESOLVE
    -- feature in the cache key so one side cannot reuse the other side's profile.
    local key = table.concat({
      cacheKeyPart(baseKey),
      cacheKeyPart(eco.ecoId),
      cacheKeyPart(eco.featureIndex),
    }, '|')

    local tileResult = cache:resolve(key, function()
      return dataset:resolveTile(tileI, tileJ, tileSizeM)
    end)
    if type(tileResult) ~= 'table' or tileResult.status ~= 'resolved'
        or type(tileResult.context) ~= 'table' then
      return unresolved(
        type(tileResult) == 'table' and (tileResult.reason or 'habitat_context_unresolved')
          or 'invalid_habitat_context_result',
        {ecoregion = eco, tile = tileResult}
      )
    end

    -- The provider's evidence-backed community/habitat values are still authoritative.
    -- RESOLVE contributes a geographic constraint, never a habitat or species guess.
    local input = {}
    for keyName, value in pairs(tileResult.context) do input[keyName] = value end
    input.ecoregionId = eco.ecoId
    input.ecoregionFeatureIndex = eco.featureIndex
    input.ecoregionSourceSha256 = ecoregionResolver.sourceSha256

    local resolution = contextModule.resolve(input, registry)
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
        sourceSha256 = ecoregionResolver.sourceSha256,
      },
      tileKey = tileResult.tileKey,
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
