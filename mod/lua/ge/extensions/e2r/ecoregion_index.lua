-- Reader for the compact RESOLVE coarse tile-to-feature candidate index.
-- The caller owns local JSON loading. This module never scans polygons or infers ecology.
local M = {}

local function finite(value)
  return type(value) == 'number' and value == value
      and value > -math.huge and value < math.huge
end

local function denseArrayLength(values)
  if type(values) ~= 'table' then return nil end
  local count, maximum = 0, 0
  for index in pairs(values) do
    if not finite(index) or index < 1 or index % 1 ~= 0 then return nil end
    count = count + 1
    if index > maximum then maximum = index end
  end
  if count ~= maximum then return nil end
  return count
end

local function copyArray(values)
  local out = {}
  for index = 1, denseArrayLength(values) or 0 do out[index] = values[index] end
  return out
end

local function validIndexList(values, featureCount, allowEmpty, featureByIndex)
  local count = denseArrayLength(values)
  if count == nil or (not allowEmpty and count == 0) then return false end
  local previous = -1
  for index = 1, count do
    local value = values[index]
    if not finite(value) or value % 1 ~= 0 or value < 0
        or value >= featureCount or value <= previous then
      return false
    end
    if featureByIndex and (not featureByIndex[value] or featureByIndex[value].eco == 0) then
      return false
    end
    previous = value
  end
  return true
end

local function tileKey(x, y)
  return tostring(x) .. ',' .. tostring(y)
end

function M.new(index, rawJson, manifest, sha256)
  if type(rawJson) ~= 'string' or type(manifest) ~= 'table'
      or type(sha256) ~= 'function' then
    return nil, 'coarse_index_integrity_inputs_required'
  end
  if manifest.format ~= 'earthng-ecoregion-tile-index-manifest' or manifest.version ~= 1
      or manifest.boundsEncoding ~= 'earthng-picodegree-v1' then
    return nil, 'unsupported_coarse_index_manifest'
  end
  if manifest.indexBytes ~= #rawJson or type(manifest.indexSha256) ~= 'string'
      or type(manifest.sourceSha256) ~= 'string' then
    return nil, 'invalid_coarse_index_manifest'
  end
  local ok, digest = pcall(sha256, rawJson)
  if not ok or type(digest) ~= 'string'
      or digest:lower() ~= manifest.indexSha256:lower() then
    return nil, 'coarse_index_fingerprint_mismatch'
  end
  if type(index) ~= 'table' or index.format ~= 'earthng-ecoregion-tile-index'
      or index.version ~= 1 or index.crs ~= 'EPSG:4326'
      or index.bounds_encoding ~= 'earthng-picodegree-v1' then
    return nil, 'unsupported_ecoregion_index'
  end
  if not finite(index.tile_degrees) or index.tile_degrees < 0.25
      or index.tile_degrees > 30 then return nil, 'invalid_ecoregion_tile_size' end
  if type(index.grid) ~= 'table' or not finite(index.grid.columns)
      or not finite(index.grid.rows) or index.grid.columns < 1 or index.grid.rows < 1
      or index.grid.columns % 1 ~= 0 or index.grid.rows % 1 ~= 0 then
    return nil, 'invalid_ecoregion_grid'
  end
  local expectedColumns = math.ceil(360 / index.tile_degrees)
  local expectedRows = math.ceil(180 / index.tile_degrees)
  if index.grid.columns ~= expectedColumns or index.grid.rows ~= expectedRows then
    return nil, 'ecoregion_grid_dimension_mismatch'
  end
  if type(index.source) ~= 'table' or type(index.source.sha256) ~= 'string'
      or index.source.sha256:lower() ~= manifest.sourceSha256:lower() then
    return nil, 'coarse_index_source_fingerprint_mismatch'
  end
  if type(index.features) ~= 'table' or type(index.tiles) ~= 'table'
      or type(index.global_candidates) ~= 'table' then
    return nil, 'incomplete_ecoregion_index'
  end

  local featureCount = denseArrayLength(index.features)
  if featureCount == nil then return nil, 'invalid_ecoregion_feature_array' end
  if manifest.featureCount ~= featureCount or manifest.tileDegrees ~= index.tile_degrees then
    return nil, 'coarse_index_manifest_metadata_mismatch'
  end
  local featureByIndex = {}
  for position = 1, featureCount do
    local row = index.features[position]
    if type(row) ~= 'table' or not finite(row.i) or row.i ~= position - 1
        or row.i < 0 or row.i >= featureCount
        or row.i % 1 ~= 0 or not finite(row.eco) or row.eco < 0
        or row.eco > 65535 or row.eco % 1 ~= 0
        or denseArrayLength(row.b) ~= 4 then
      return nil, 'invalid_ecoregion_feature_row'
    end
    if featureByIndex[row.i] then return nil, 'duplicate_ecoregion_feature_index' end
    for i = 1, 4 do
      if not finite(row.b[i]) then return nil, 'invalid_ecoregion_feature_bounds' end
    end
    if row.b[1] < -180 or row.b[3] > 180 or row.b[2] < -90 or row.b[4] > 90
        or row.b[1] > row.b[3] or row.b[2] > row.b[4] then
      return nil, 'ecoregion_feature_bounds_outside_wgs84'
    end
    featureByIndex[row.i] = {
      i = row.i,
      eco = row.eco,
      b = {row.b[1], row.b[2], row.b[3], row.b[4]},
    }
  end
  for featureIndex = 0, featureCount - 1 do
    if not featureByIndex[featureIndex] then return nil, 'non_contiguous_ecoregion_feature_indices' end
  end
  if not validIndexList(index.global_candidates, featureCount, true, featureByIndex) then
    return nil, 'invalid_ecoregion_global_candidates'
  end

  local tiles = {}
  for key, candidates in pairs(index.tiles) do
    if type(key) ~= 'string' then return nil, 'invalid_ecoregion_tile_key' end
    local xText, yText = key:match('^(%d+),(%d+)$')
    local x, y = tonumber(xText), tonumber(yText)
    if not x or not y or tostring(x) ~= xText or tostring(y) ~= yText
        or x < 0 or y < 0
        or x >= expectedColumns or y >= expectedRows
        or not validIndexList(candidates, featureCount, true, featureByIndex) then
      return nil, 'invalid_ecoregion_tile_candidates'
    end
    tiles[key] = copyArray(candidates)
  end

  local globalCandidates = copyArray(index.global_candidates)
  local tileDegrees = index.tile_degrees
  local sourceSha256 = index.source.sha256:lower()
  local self = {
    tileDegrees = tileDegrees,
    sourceSha256 = sourceSha256,
    columns = expectedColumns,
    rows = expectedRows,
    featureCount = featureCount,
  }

  function self:candidatesAt(longitude, latitude)
    longitude, latitude = tonumber(longitude), tonumber(latitude)
    if not finite(longitude) or not finite(latitude)
        or longitude < -180 or longitude > 180 or latitude < -90 or latitude > 90 then
      return nil, 'invalid_query_coordinate'
    end
    -- Match Python's upper-edge clamp without relying on nextafter in LuaJIT.
    local x = math.min(expectedColumns - 1, math.max(0,
      math.floor((longitude + 180) / tileDegrees)))
    local y = math.min(expectedRows - 1, math.max(0,
      math.floor((latitude + 90) / tileDegrees)))
    local localCandidates = tiles[tileKey(x, y)] or {}
    local merged, seen = {}, {}
    for _, featureIndex in ipairs(globalCandidates) do
      if not seen[featureIndex] then
        seen[featureIndex] = true
        merged[#merged + 1] = featureIndex
      end
    end
    for _, featureIndex in ipairs(localCandidates) do
      if not seen[featureIndex] then
        seen[featureIndex] = true
        merged[#merged + 1] = featureIndex
      end
    end
    table.sort(merged)
    return merged
  end

  function self:feature(featureIndex)
    if not finite(featureIndex) or featureIndex % 1 ~= 0 then return nil end
    local row = featureByIndex[featureIndex]
    if not row then return nil end
    return {i = row.i, eco = row.eco, b = {row.b[1], row.b[2], row.b[3], row.b[4]}}
  end

  return self
end

return M
)
    local x, y = tonumber(xText), tonumber(yText)
    if not x or not y or x < 0 or y < 0
        or x >= expectedColumns or y >= expectedRows
        or not validIndexList(candidates, featureCount, true) then
      return nil, 'invalid_ecoregion_tile_candidates'
    end
    tiles[key] = candidates
  end

  local self = {
    tileDegrees = index.tile_degrees,
    sourceSha256 = index.source.sha256:lower(),
    columns = expectedColumns,
    rows = expectedRows,
    featureCount = featureCount,
    featureByIndex = featureByIndex,
    tiles = tiles,
    globalCandidates = index.global_candidates,
  }

  function self:candidatesAt(longitude, latitude)
    longitude, latitude = tonumber(longitude), tonumber(latitude)
    if not finite(longitude) or not finite(latitude)
        or longitude < -180 or longitude > 180 or latitude < -90 or latitude > 90 then
      return nil, 'invalid_query_coordinate'
    end
    -- Match Python's upper-edge clamp without relying on nextafter in LuaJIT.
    local x = math.min(self.columns - 1, math.max(0,
      math.floor((longitude + 180) / self.tileDegrees)))
    local y = math.min(self.rows - 1, math.max(0,
      math.floor((latitude + 90) / self.tileDegrees)))
    local localCandidates = self.tiles[tileKey(x, y)] or {}
    local merged, seen = {}, {}
    for _, featureIndex in ipairs(self.globalCandidates) do
      if not seen[featureIndex] then
        seen[featureIndex] = true
        merged[#merged + 1] = featureIndex
      end
    end
    for _, featureIndex in ipairs(localCandidates) do
      if not seen[featureIndex] then
        seen[featureIndex] = true
        merged[#merged + 1] = featureIndex
      end
    end
    table.sort(merged)
    return merged
  end

  function self:feature(featureIndex)
    if not finite(featureIndex) or featureIndex % 1 ~= 0 then return nil end
    return self.featureByIndex[featureIndex]
  end

  return self
end

return M
)
    local x, y = tonumber(xText), tonumber(yText)
    if not x or not y or tostring(x) ~= xText or tostring(y) ~= yText
        or x < 0 or y < 0
        or x >= expectedColumns or y >= expectedRows
        or not validIndexList(candidates, featureCount, true, featureByIndex) then
      return nil, 'invalid_ecoregion_tile_candidates'
    end
    tiles[key] = candidates
  end

  local self = {
    tileDegrees = index.tile_degrees,
    sourceSha256 = index.source.sha256:lower(),
    columns = expectedColumns,
    rows = expectedRows,
    featureCount = featureCount,
    featureByIndex = featureByIndex,
    tiles = tiles,
    globalCandidates = index.global_candidates,
  }

  function self:candidatesAt(longitude, latitude)
    longitude, latitude = tonumber(longitude), tonumber(latitude)
    if not finite(longitude) or not finite(latitude)
        or longitude < -180 or longitude > 180 or latitude < -90 or latitude > 90 then
      return nil, 'invalid_query_coordinate'
    end
    -- Match Python's upper-edge clamp without relying on nextafter in LuaJIT.
    local x = math.min(self.columns - 1, math.max(0,
      math.floor((longitude + 180) / self.tileDegrees)))
    local y = math.min(self.rows - 1, math.max(0,
      math.floor((latitude + 90) / self.tileDegrees)))
    local localCandidates = self.tiles[tileKey(x, y)] or {}
    local merged, seen = {}, {}
    for _, featureIndex in ipairs(self.globalCandidates) do
      if not seen[featureIndex] then
        seen[featureIndex] = true
        merged[#merged + 1] = featureIndex
      end
    end
    for _, featureIndex in ipairs(localCandidates) do
      if not seen[featureIndex] then
        seen[featureIndex] = true
        merged[#merged + 1] = featureIndex
      end
    end
    table.sort(merged)
    return merged
  end

  function self:feature(featureIndex)
    if not finite(featureIndex) or featureIndex % 1 ~= 0 then return nil end
    return self.featureByIndex[featureIndex]
  end

  return self
end

return M
)
    local x, y = tonumber(xText), tonumber(yText)
    if not x or not y or x < 0 or y < 0
        or x >= expectedColumns or y >= expectedRows
        or not validIndexList(candidates, featureCount, true) then
      return nil, 'invalid_ecoregion_tile_candidates'
    end
    tiles[key] = candidates
  end

  local self = {
    tileDegrees = index.tile_degrees,
    sourceSha256 = index.source.sha256:lower(),
    columns = expectedColumns,
    rows = expectedRows,
    featureCount = featureCount,
    featureByIndex = featureByIndex,
    tiles = tiles,
    globalCandidates = index.global_candidates,
  }

  function self:candidatesAt(longitude, latitude)
    longitude, latitude = tonumber(longitude), tonumber(latitude)
    if not finite(longitude) or not finite(latitude)
        or longitude < -180 or longitude > 180 or latitude < -90 or latitude > 90 then
      return nil, 'invalid_query_coordinate'
    end
    -- Match Python's upper-edge clamp without relying on nextafter in LuaJIT.
    local x = math.min(self.columns - 1, math.max(0,
      math.floor((longitude + 180) / self.tileDegrees)))
    local y = math.min(self.rows - 1, math.max(0,
      math.floor((latitude + 90) / self.tileDegrees)))
    local localCandidates = self.tiles[tileKey(x, y)] or {}
    local merged, seen = {}, {}
    for _, featureIndex in ipairs(self.globalCandidates) do
      if not seen[featureIndex] then
        seen[featureIndex] = true
        merged[#merged + 1] = featureIndex
      end
    end
    for _, featureIndex in ipairs(localCandidates) do
      if not seen[featureIndex] then
        seen[featureIndex] = true
        merged[#merged + 1] = featureIndex
      end
    end
    table.sort(merged)
    return merged
  end

  function self:feature(featureIndex)
    if not finite(featureIndex) or featureIndex % 1 ~= 0 then return nil end
    return self.featureByIndex[featureIndex]
  end

  return self
end

return M
