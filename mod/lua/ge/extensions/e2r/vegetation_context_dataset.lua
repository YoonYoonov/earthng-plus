-- Reader for compact, preprocessed per-tile habitat-context datasets.
-- The caller owns file loading (for example, one small JSON shard); this module performs
-- no filesystem, network, coordinate or GIS operations.
local M = {}
local providerModule = require('ge/extensions/e2r/vegetation_context_provider')

local function nonEmpty(value)
  return type(value) == 'string' and value ~= '' and not value:match('^%s*$')
end

local function finitePositive(value)
  return type(value) == 'number' and value == value
      and value > 0 and value < math.huge
end

local MAX_SAFE_INTEGER = 9007199254740991

local function tileKey(i, j)
  if type(i) ~= 'number' or type(j) ~= 'number'
      or i ~= i or j ~= j or i == math.huge or i == -math.huge
      or j == math.huge or j == -math.huge
      or math.abs(i) > MAX_SAFE_INTEGER or math.abs(j) > MAX_SAFE_INTEGER
      or i % 1 ~= 0 or j % 1 ~= 0 then return nil end
  -- Canonicalize negative zero so semantically identical tile coordinates
  -- cannot generate two distinct cache/dataset keys.
  if i == 0 then i = 0 end
  if j == 0 then j = 0 end
  return tostring(i) .. '_' .. tostring(j)
end

local function cacheKeyPart(value)
  local text = tostring(value)
  return tostring(#text) .. ':' .. text
end

local function evidencePresent(evidence)
  if type(evidence) ~= 'table' then return false end
  for _, dimension in ipairs({'community', 'habitat', 'landUse'}) do
    if type(evidence[dimension]) ~= 'table' then return false end
  end
  return true
end

-- Dataset schema:
-- {
--   schemaVersion = 1,
--   dataset = {id = '...', version = '...'},
--   provider = {id = '...', version = '...'},
--   tileSizeM = 500,
--   tiles = {
--     ['12_-8'] = {
--       values = {communityKey = '...', habitatKey = '...', landUseKey = '...'},
--       evidence = {community = {...}, habitat = {...}, landUse = {...}}
--     }
--   }
-- }
function M.new(dataset, expectedTileSizeM)
  if type(dataset) ~= 'table' then return nil, 'invalid_dataset' end
  if dataset.schemaVersion ~= 1 then return nil, 'unsupported_dataset_schema' end
  if type(dataset.dataset) ~= 'table' or not nonEmpty(dataset.dataset.id)
      or not nonEmpty(dataset.dataset.version) then return nil, 'invalid_dataset_identity' end
  if type(dataset.provider) ~= 'table' or not nonEmpty(dataset.provider.id)
      or not nonEmpty(dataset.provider.version) then return nil, 'invalid_provider_identity' end
  if not finitePositive(dataset.tileSizeM) then return nil, 'invalid_dataset_tile_size' end
  if expectedTileSizeM ~= nil and (not finitePositive(expectedTileSizeM)
      or expectedTileSizeM ~= dataset.tileSizeM) then
    return nil, 'tile_size_mismatch'
  end
  if type(dataset.tiles) ~= 'table' then return nil, 'missing_tile_index' end

  local datasetId = dataset.dataset.id
  local datasetVersion = dataset.dataset.version
  local provider = {id = dataset.provider.id, version = dataset.provider.version}
  local tileSizeM = dataset.tileSizeM
  local tiles = dataset.tiles
  local self = {
    datasetId = datasetId,
    datasetVersion = datasetVersion,
    tileSizeM = tileSizeM,
    providerId = provider.id,
    providerVersion = provider.version,
  }

  function self:resolveTile(i, j, requestedTileSizeM)
    if requestedTileSizeM ~= nil and (not finitePositive(requestedTileSizeM)
        or requestedTileSizeM ~= tileSizeM) then
      return {status = 'unresolved', reason = 'tile_size_mismatch'}
    end
    local key = tileKey(i, j)
    if not key then return {status = 'unresolved', reason = 'invalid_tile_coordinates'} end
    local record = tiles[key]
    if type(record) ~= 'table' then
      return {status = 'unresolved', reason = 'tile_data_missing', tileKey = key}
    end
    if type(record.values) ~= 'table' or not evidencePresent(record.evidence) then
      return {status = 'unresolved', reason = 'tile_record_incomplete', tileKey = key}
    end
    local result = providerModule.resolve({
      provider = provider,
      values = record.values,
      evidence = record.evidence,
    })
    if result.status ~= 'resolved' then
      result.tileKey = key
      result.dataset = {id = datasetId, version = datasetVersion}
      return result
    end
    result.dataset = {id = datasetId, version = datasetVersion}
    result.tileKey = key
    result.context.provenance.tileIndex = {
      datasetId = datasetId,
      datasetVersion = datasetVersion,
      tileKey = key,
      tileSizeM = tileSizeM,
    }
    return result
  end

  function self:cacheKey(i, j)
    local key = tileKey(i, j)
    if not key then return nil end
    return table.concat({
      cacheKeyPart(datasetId),
      cacheKeyPart(datasetVersion),
      cacheKeyPart(provider.id),
      cacheKeyPart(provider.version),
      cacheKeyPart(tileSizeM),
      cacheKeyPart(key),
    }, '|')
  end

  return self
end

M.SCHEMA_VERSION = 1
return M
