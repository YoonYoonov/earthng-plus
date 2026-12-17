-- Reader for compact, preprocessed per-tile, per-ecoregion habitat-context datasets.
-- The caller owns file loading. This module performs no filesystem, network or GIS operations.
local M = {}
local providerModule = require('ge/extensions/e2r/vegetation_context_provider')

local function nonEmpty(value)
  return type(value) == 'string' and value ~= '' and not value:match('^%s*$')
end

local function finitePositive(value)
  return type(value) == 'number' and value == value and value > 0 and value < math.huge
end

local function finiteInteger(value, minimum, maximum)
  return type(value) == 'number' and value == value and value > -math.huge
      and value < math.huge and value % 1 == 0
      and value >= minimum and value <= maximum
end

local function validSha256(value)
  return type(value) == 'string' and #value == 64 and value:match('^[0-9a-f]+$') ~= nil
end

local MAX_SAFE_INTEGER = 9007199254740991

local function integerText(value)
  return string.format('%.0f', value)
end

local function tileKey(i, j)
  if not finiteInteger(i, -MAX_SAFE_INTEGER, MAX_SAFE_INTEGER)
      or not finiteInteger(j, -MAX_SAFE_INTEGER, MAX_SAFE_INTEGER) then return nil end
  if i == 0 then i = 0 end
  if j == 0 then j = 0 end
  return integerText(i) .. '_' .. integerText(j)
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

local function regionKey(ecoId, featureIndex)
  if not finiteInteger(ecoId, 1, 65535)
      or not finiteInteger(featureIndex, 0, 4294967295) then return nil end
  return integerText(ecoId) .. '_' .. integerText(featureIndex)
end

local function parseTileKey(value)
  if type(value) ~= 'string' then return nil end
  local iText, jText = value:match('^(-?%d+)_(-?%d+)-- exact RESOLVE ECO_ID + source feature index. A tile crossing an ecoregion border
-- must never collapse both sides into one ecological context.
function M.new(dataset, expectedTileSizeM)
  if type(dataset) ~= 'table' then return nil, 'invalid_dataset' end
  if dataset.schemaVersion ~= 2 then return nil, 'unsupported_dataset_schema' end
  if type(dataset.dataset) ~= 'table' or not nonEmpty(dataset.dataset.id)
      or not nonEmpty(dataset.dataset.version) then return nil, 'invalid_dataset_identity' end
  if type(dataset.provider) ~= 'table' or not nonEmpty(dataset.provider.id)
      or not nonEmpty(dataset.provider.version) then return nil, 'invalid_provider_identity' end
  if not validSha256(dataset.ecoregionSourceSha256) then
    return nil, 'invalid_ecoregion_source_fingerprint'
  end
  if not finitePositive(dataset.tileSizeM) then return nil, 'invalid_dataset_tile_size' end
  if expectedTileSizeM ~= nil and (not finitePositive(expectedTileSizeM)
      or expectedTileSizeM ~= dataset.tileSizeM) then
    return nil, 'tile_size_mismatch'
  end
  if type(dataset.tiles) ~= 'table' then return nil, 'missing_tile_index' end

  local datasetId, datasetVersion = dataset.dataset.id, dataset.dataset.version
  local provider = {id = dataset.provider.id, version = dataset.provider.version}
  local tileSizeM, ecoregionSourceSha256 = dataset.tileSizeM, dataset.ecoregionSourceSha256
  local tiles = dataset.tiles
  local self = {
    datasetId = datasetId,
    datasetVersion = datasetVersion,
    tileSizeM = tileSizeM,
    providerId = provider.id,
    providerVersion = provider.version,
    ecoregionSourceSha256 = ecoregionSourceSha256,
  }

  function self:matchesEcoregionSource(sourceSha256)
    return validSha256(sourceSha256) and sourceSha256 == ecoregionSourceSha256
  end

  function self:resolveTile(i, j, requestedTileSizeM, ecoId, featureIndex)
    if requestedTileSizeM ~= nil and (not finitePositive(requestedTileSizeM)
        or requestedTileSizeM ~= tileSizeM) then
      return {status = 'unresolved', reason = 'tile_size_mismatch'}
    end
    local key = tileKey(i, j)
    if not key then return {status = 'unresolved', reason = 'invalid_tile_coordinates'} end
    local region = regionKey(ecoId, featureIndex)
    if not region then return {status = 'unresolved', reason = 'invalid_ecoregion_identity'} end
    local tile = tiles[key]
    if type(tile) ~= 'table' or type(tile.regions) ~= 'table' then
      return {status = 'unresolved', reason = 'tile_data_missing', tileKey = key}
    end
    local record = tile.regions[region]
    if type(record) ~= 'table' then
      return {status = 'unresolved', reason = 'tile_ecoregion_record_missing',
        tileKey = key, ecoregionKey = region}
    end
    if type(record.ecoregion) ~= 'table'
        or record.ecoregion.ecoId ~= ecoId
        or record.ecoregion.featureIndex ~= featureIndex
        or record.ecoregion.sourceSha256 ~= ecoregionSourceSha256 then
      return {status = 'unresolved', reason = 'tile_ecoregion_identity_mismatch',
        tileKey = key, ecoregionKey = region}
    end
    if type(record.values) ~= 'table' or not evidencePresent(record.evidence) then
      return {status = 'unresolved', reason = 'tile_record_incomplete',
        tileKey = key, ecoregionKey = region}
    end
    local result = providerModule.resolve({
      provider = provider,
      values = record.values,
      evidence = record.evidence,
    })
    if result.status ~= 'resolved' then
      result.tileKey = key
      result.ecoregionKey = region
      result.dataset = {id = datasetId, version = datasetVersion}
      return result
    end
    result.dataset = {id = datasetId, version = datasetVersion}
    result.tileKey = key
    result.ecoregionKey = region
    result.context.provenance.tileIndex = {
      datasetId = datasetId,
      datasetVersion = datasetVersion,
      tileKey = key,
      tileSizeM = tileSizeM,
      ecoregionKey = region,
      ecoregionSourceSha256 = ecoregionSourceSha256,
    }
    return result
  end

  function self:cacheKey(i, j, ecoId, featureIndex)
    local key = tileKey(i, j)
    local region = regionKey(ecoId, featureIndex)
    if not key or not region then return nil end
    return table.concat({
      cacheKeyPart(datasetId),
      cacheKeyPart(datasetVersion),
      cacheKeyPart(provider.id),
      cacheKeyPart(provider.version),
      cacheKeyPart(tileSizeM),
      cacheKeyPart(ecoregionSourceSha256),
      cacheKeyPart(key),
      cacheKeyPart(region),
    }, '|')
  end

  return self
end

-- Verify raw shard bytes and sidecar metadata before decoding. The caller injects
-- the engine JSON decoder and SHA-256 function so this module remains filesystem-agnostic.
-- A matching digest proves byte/manifest consistency; it is not a digital signature.
function M.loadVerified(rawJson, jsonDecode, manifest, sha256, expectedTileSizeM,
    expectedEcoregionSourceSha256)
  if type(rawJson) ~= 'string' or type(jsonDecode) ~= 'function'
      or type(manifest) ~= 'table' or type(sha256) ~= 'function' then
    return nil, 'invalid_verified_dataset_inputs'
  end
  if manifest.format ~= 'earthng-vegetation-context-dataset-manifest'
      or not finiteInteger(manifest.version, 1, 1)
      or manifest.schemaVersion ~= M.SCHEMA_VERSION
      or not nonEmpty(manifest.artifactFile)
      or not finiteInteger(manifest.artifactBytes, 0, MAX_SAFE_INTEGER)
      or manifest.artifactBytes ~= #rawJson
      or not validSha256(manifest.artifactSha256)
      or not validSha256(manifest.sourceSha256)
      or not validSha256(manifest.ecoregionSourceSha256)
      or type(manifest.dataset) ~= 'table'
      or not nonEmpty(manifest.dataset.id) or not nonEmpty(manifest.dataset.version)
      or type(manifest.provider) ~= 'table'
      or not nonEmpty(manifest.provider.id) or not nonEmpty(manifest.provider.version)
      or not finitePositive(manifest.tileSizeM)
      or not finiteInteger(manifest.tileCount, 0, MAX_SAFE_INTEGER)
      or not finiteInteger(manifest.tileRegionCount, 0, MAX_SAFE_INTEGER) then
    return nil, 'invalid_dataset_manifest'
  end
  if expectedTileSizeM ~= nil and (not finitePositive(expectedTileSizeM)
      or expectedTileSizeM ~= manifest.tileSizeM) then
    return nil, 'dataset_manifest_tile_size_mismatch'
  end
  if expectedEcoregionSourceSha256 ~= nil
      and (not validSha256(expectedEcoregionSourceSha256)
        or expectedEcoregionSourceSha256 ~= manifest.ecoregionSourceSha256) then
    return nil, 'dataset_manifest_ecoregion_source_mismatch'
  end

  local okHash, digest = pcall(sha256, rawJson)
  if not okHash or not validSha256(digest)
      or digest ~= manifest.artifactSha256 then
    return nil, 'dataset_artifact_fingerprint_mismatch'
  end

  local okDecode, dataset = pcall(jsonDecode, rawJson)
  if not okDecode or type(dataset) ~= 'table' then
    return nil, 'dataset_json_decode_failed'
  end
  if dataset.schemaVersion ~= M.SCHEMA_VERSION
      or type(dataset.dataset) ~= 'table'
      or type(dataset.provider) ~= 'table'
      or dataset.dataset.id ~= manifest.dataset.id
      or dataset.dataset.version ~= manifest.dataset.version
      or dataset.provider.id ~= manifest.provider.id
      or dataset.provider.version ~= manifest.provider.version
      or dataset.ecoregionSourceSha256 ~= manifest.ecoregionSourceSha256
      or dataset.tileSizeM ~= manifest.tileSizeM
      or type(dataset.tiles) ~= 'table' then
    return nil, 'dataset_manifest_metadata_mismatch'
  end

  local tileCount, regionCount = 0, 0
  for tileKey, tile in pairs(dataset.tiles) do
    if not parseTileKey(tileKey) then return nil, 'invalid_dataset_tile_key' end
    if type(tile) ~= 'table' or type(tile.regions) ~= 'table' then
      return nil, 'invalid_dataset_tile_regions'
    end
    local tileRegionCount = 0
    for key, record in pairs(tile.regions) do
      local ecoId, featureIndex = parseRegionKey(key)
      if not ecoId or type(record) ~= 'table' then
        return nil, 'invalid_dataset_region_key_or_record'
      end
      if type(record.ecoregion) ~= 'table'
          or record.ecoregion.ecoId ~= ecoId
          or record.ecoregion.featureIndex ~= featureIndex
          or record.ecoregion.sourceSha256 ~= dataset.ecoregionSourceSha256
          or type(record.values) ~= 'table'
          or type(record.evidence) ~= 'table' then
        return nil, 'dataset_region_identity_mismatch'
      end
      tileRegionCount = tileRegionCount + 1
    end
    if tileRegionCount == 0 then return nil, 'empty_dataset_tile_regions' end
    tileCount = tileCount + 1
    regionCount = regionCount + tileRegionCount
  end
  if tileCount ~= manifest.tileCount or regionCount ~= manifest.tileRegionCount then
    return nil, 'dataset_manifest_record_count_mismatch'
  end

  return M.new(dataset, expectedTileSizeM or manifest.tileSizeM)
end

M.SCHEMA_VERSION = 2
return M
)
  if not iText or not jText then return nil end
  local i, j = tonumber(iText), tonumber(jText)
  if not finiteInteger(i, -MAX_SAFE_INTEGER, MAX_SAFE_INTEGER)
      or not finiteInteger(j, -MAX_SAFE_INTEGER, MAX_SAFE_INTEGER)
      or integerText(i) ~= iText or integerText(j) ~= jText then return nil end
  return i, j
end

local function parseRegionKey(value)
  if type(value) ~= 'string' then return nil end
  local ecoText, featureText = value:match('^(%d+)_(%d+)-- exact RESOLVE ECO_ID + source feature index. A tile crossing an ecoregion border
-- must never collapse both sides into one ecological context.
function M.new(dataset, expectedTileSizeM)
  if type(dataset) ~= 'table' then return nil, 'invalid_dataset' end
  if dataset.schemaVersion ~= 2 then return nil, 'unsupported_dataset_schema' end
  if type(dataset.dataset) ~= 'table' or not nonEmpty(dataset.dataset.id)
      or not nonEmpty(dataset.dataset.version) then return nil, 'invalid_dataset_identity' end
  if type(dataset.provider) ~= 'table' or not nonEmpty(dataset.provider.id)
      or not nonEmpty(dataset.provider.version) then return nil, 'invalid_provider_identity' end
  if not validSha256(dataset.ecoregionSourceSha256) then
    return nil, 'invalid_ecoregion_source_fingerprint'
  end
  if not finitePositive(dataset.tileSizeM) then return nil, 'invalid_dataset_tile_size' end
  if expectedTileSizeM ~= nil and (not finitePositive(expectedTileSizeM)
      or expectedTileSizeM ~= dataset.tileSizeM) then
    return nil, 'tile_size_mismatch'
  end
  if type(dataset.tiles) ~= 'table' then return nil, 'missing_tile_index' end

  local datasetId, datasetVersion = dataset.dataset.id, dataset.dataset.version
  local provider = {id = dataset.provider.id, version = dataset.provider.version}
  local tileSizeM, ecoregionSourceSha256 = dataset.tileSizeM, dataset.ecoregionSourceSha256
  local tiles = dataset.tiles
  local self = {
    datasetId = datasetId,
    datasetVersion = datasetVersion,
    tileSizeM = tileSizeM,
    providerId = provider.id,
    providerVersion = provider.version,
    ecoregionSourceSha256 = ecoregionSourceSha256,
  }

  function self:matchesEcoregionSource(sourceSha256)
    return validSha256(sourceSha256) and sourceSha256 == ecoregionSourceSha256
  end

  function self:resolveTile(i, j, requestedTileSizeM, ecoId, featureIndex)
    if requestedTileSizeM ~= nil and (not finitePositive(requestedTileSizeM)
        or requestedTileSizeM ~= tileSizeM) then
      return {status = 'unresolved', reason = 'tile_size_mismatch'}
    end
    local key = tileKey(i, j)
    if not key then return {status = 'unresolved', reason = 'invalid_tile_coordinates'} end
    local region = regionKey(ecoId, featureIndex)
    if not region then return {status = 'unresolved', reason = 'invalid_ecoregion_identity'} end
    local tile = tiles[key]
    if type(tile) ~= 'table' or type(tile.regions) ~= 'table' then
      return {status = 'unresolved', reason = 'tile_data_missing', tileKey = key}
    end
    local record = tile.regions[region]
    if type(record) ~= 'table' then
      return {status = 'unresolved', reason = 'tile_ecoregion_record_missing',
        tileKey = key, ecoregionKey = region}
    end
    if type(record.ecoregion) ~= 'table'
        or record.ecoregion.ecoId ~= ecoId
        or record.ecoregion.featureIndex ~= featureIndex
        or record.ecoregion.sourceSha256 ~= ecoregionSourceSha256 then
      return {status = 'unresolved', reason = 'tile_ecoregion_identity_mismatch',
        tileKey = key, ecoregionKey = region}
    end
    if type(record.values) ~= 'table' or not evidencePresent(record.evidence) then
      return {status = 'unresolved', reason = 'tile_record_incomplete',
        tileKey = key, ecoregionKey = region}
    end
    local result = providerModule.resolve({
      provider = provider,
      values = record.values,
      evidence = record.evidence,
    })
    if result.status ~= 'resolved' then
      result.tileKey = key
      result.ecoregionKey = region
      result.dataset = {id = datasetId, version = datasetVersion}
      return result
    end
    result.dataset = {id = datasetId, version = datasetVersion}
    result.tileKey = key
    result.ecoregionKey = region
    result.context.provenance.tileIndex = {
      datasetId = datasetId,
      datasetVersion = datasetVersion,
      tileKey = key,
      tileSizeM = tileSizeM,
      ecoregionKey = region,
      ecoregionSourceSha256 = ecoregionSourceSha256,
    }
    return result
  end

  function self:cacheKey(i, j, ecoId, featureIndex)
    local key = tileKey(i, j)
    local region = regionKey(ecoId, featureIndex)
    if not key or not region then return nil end
    return table.concat({
      cacheKeyPart(datasetId),
      cacheKeyPart(datasetVersion),
      cacheKeyPart(provider.id),
      cacheKeyPart(provider.version),
      cacheKeyPart(tileSizeM),
      cacheKeyPart(ecoregionSourceSha256),
      cacheKeyPart(key),
      cacheKeyPart(region),
    }, '|')
  end

  return self
end

M.SCHEMA_VERSION = 2
return M
)
  if not ecoText or not featureText then return nil end
  local ecoId, featureIndex = tonumber(ecoText), tonumber(featureText)
  if not finiteInteger(ecoId, 1, 65535)
      or not finiteInteger(featureIndex, 0, 4294967295)
      or integerText(ecoId) ~= ecoText or integerText(featureIndex) ~= featureText then
    return nil
  end
  return ecoId, featureIndex
end

-- Schema v2: each game tile contains independently evidenced records keyed by the
-- exact RESOLVE ECO_ID + source feature index. A tile crossing an ecoregion border
-- must never collapse both sides into one ecological context.
function M.new(dataset, expectedTileSizeM)
  if type(dataset) ~= 'table' then return nil, 'invalid_dataset' end
  if dataset.schemaVersion ~= 2 then return nil, 'unsupported_dataset_schema' end
  if type(dataset.dataset) ~= 'table' or not nonEmpty(dataset.dataset.id)
      or not nonEmpty(dataset.dataset.version) then return nil, 'invalid_dataset_identity' end
  if type(dataset.provider) ~= 'table' or not nonEmpty(dataset.provider.id)
      or not nonEmpty(dataset.provider.version) then return nil, 'invalid_provider_identity' end
  if not validSha256(dataset.ecoregionSourceSha256) then
    return nil, 'invalid_ecoregion_source_fingerprint'
  end
  if not finitePositive(dataset.tileSizeM) then return nil, 'invalid_dataset_tile_size' end
  if expectedTileSizeM ~= nil and (not finitePositive(expectedTileSizeM)
      or expectedTileSizeM ~= dataset.tileSizeM) then
    return nil, 'tile_size_mismatch'
  end
  if type(dataset.tiles) ~= 'table' then return nil, 'missing_tile_index' end

  local datasetId, datasetVersion = dataset.dataset.id, dataset.dataset.version
  local provider = {id = dataset.provider.id, version = dataset.provider.version}
  local tileSizeM, ecoregionSourceSha256 = dataset.tileSizeM, dataset.ecoregionSourceSha256
  local tiles = dataset.tiles
  local self = {
    datasetId = datasetId,
    datasetVersion = datasetVersion,
    tileSizeM = tileSizeM,
    providerId = provider.id,
    providerVersion = provider.version,
    ecoregionSourceSha256 = ecoregionSourceSha256,
  }

  function self:matchesEcoregionSource(sourceSha256)
    return validSha256(sourceSha256) and sourceSha256 == ecoregionSourceSha256
  end

  function self:resolveTile(i, j, requestedTileSizeM, ecoId, featureIndex)
    if requestedTileSizeM ~= nil and (not finitePositive(requestedTileSizeM)
        or requestedTileSizeM ~= tileSizeM) then
      return {status = 'unresolved', reason = 'tile_size_mismatch'}
    end
    local key = tileKey(i, j)
    if not key then return {status = 'unresolved', reason = 'invalid_tile_coordinates'} end
    local region = regionKey(ecoId, featureIndex)
    if not region then return {status = 'unresolved', reason = 'invalid_ecoregion_identity'} end
    local tile = tiles[key]
    if type(tile) ~= 'table' or type(tile.regions) ~= 'table' then
      return {status = 'unresolved', reason = 'tile_data_missing', tileKey = key}
    end
    local record = tile.regions[region]
    if type(record) ~= 'table' then
      return {status = 'unresolved', reason = 'tile_ecoregion_record_missing',
        tileKey = key, ecoregionKey = region}
    end
    if type(record.ecoregion) ~= 'table'
        or record.ecoregion.ecoId ~= ecoId
        or record.ecoregion.featureIndex ~= featureIndex
        or record.ecoregion.sourceSha256 ~= ecoregionSourceSha256 then
      return {status = 'unresolved', reason = 'tile_ecoregion_identity_mismatch',
        tileKey = key, ecoregionKey = region}
    end
    if type(record.values) ~= 'table' or not evidencePresent(record.evidence) then
      return {status = 'unresolved', reason = 'tile_record_incomplete',
        tileKey = key, ecoregionKey = region}
    end
    local result = providerModule.resolve({
      provider = provider,
      values = record.values,
      evidence = record.evidence,
    })
    if result.status ~= 'resolved' then
      result.tileKey = key
      result.ecoregionKey = region
      result.dataset = {id = datasetId, version = datasetVersion}
      return result
    end
    result.dataset = {id = datasetId, version = datasetVersion}
    result.tileKey = key
    result.ecoregionKey = region
    result.context.provenance.tileIndex = {
      datasetId = datasetId,
      datasetVersion = datasetVersion,
      tileKey = key,
      tileSizeM = tileSizeM,
      ecoregionKey = region,
      ecoregionSourceSha256 = ecoregionSourceSha256,
    }
    return result
  end

  function self:cacheKey(i, j, ecoId, featureIndex)
    local key = tileKey(i, j)
    local region = regionKey(ecoId, featureIndex)
    if not key or not region then return nil end
    return table.concat({
      cacheKeyPart(datasetId),
      cacheKeyPart(datasetVersion),
      cacheKeyPart(provider.id),
      cacheKeyPart(provider.version),
      cacheKeyPart(tileSizeM),
      cacheKeyPart(ecoregionSourceSha256),
      cacheKeyPart(key),
      cacheKeyPart(region),
    }, '|')
  end

  return self
end

M.SCHEMA_VERSION = 2
return M
