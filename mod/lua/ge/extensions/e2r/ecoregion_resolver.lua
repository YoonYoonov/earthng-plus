-- Bounded coarse-index + exact-geometry RESOLVE query facade.
-- Inputs are already-loaded and independently validated by their reader modules.
local M = {}

local function finiteInteger(value, minimum, maximum)
  return type(value) == 'number' and value == value
      and value > -math.huge and value < math.huge
      and value % 1 == 0 and value >= minimum and value <= maximum
end

local function validBounds(bounds)
  if type(bounds) ~= 'table' then return false end
  local count, maximum = 0, 0
  for index, value in pairs(bounds) do
    if type(index) ~= 'number' or index < 1 or index > 4
        or index % 1 ~= 0 or type(value) ~= 'number'
        or value ~= value or value <= -math.huge or value >= math.huge then
      return false
    end
    count = count + 1
    if index > maximum then maximum = index end
  end
  if count ~= 4 or maximum ~= 4 then return false end
  return bounds[1] >= -180 and bounds[3] <= 180
      and bounds[2] >= -90 and bounds[4] <= 90
      and bounds[1] <= bounds[3] and bounds[2] <= bounds[4]
end

function M.new(coarseIndex, exactGeometry)
  if type(coarseIndex) ~= 'table' or type(coarseIndex.candidatesAt) ~= 'function'
      or type(coarseIndex.feature) ~= 'function'
      or type(exactGeometry) ~= 'table' or type(exactGeometry.resolve) ~= 'function'
      or type(exactGeometry.featureBounds) ~= 'function' then
    return nil, 'invalid_ecoregion_resolver_dependencies'
  end

  local sourceSha256 = coarseIndex.sourceSha256
  if type(sourceSha256) ~= 'string' or #sourceSha256 ~= 64
      or sourceSha256:match('^[0-9a-f]+    if not candidates then
      return {status = 'unresolved', reason = candidateError or 'coarse_index_query_failed'}
    end
    local result = exactResolve(exactGeometry, longitude, latitude, candidates)
    if type(result) ~= 'table' then
      return {status = 'unresolved', reason = 'exact_geometry_invalid_result'}
    end
    if result.status == 'resolved' then
      if not finiteInteger(result.featureIndex, 0, 4294967295)
          or not finiteInteger(result.ecoId, 1, 65535) then
        return {status = 'unresolved', reason = 'exact_geometry_invalid_identity'}
      end
      local feature = featureAt(coarseIndex, result.featureIndex)
      local exactBounds = exactFeatureBounds(exactGeometry, result.featureIndex)
      if type(feature) ~= 'table' or feature.i ~= result.featureIndex
          or feature.eco ~= result.ecoId or not validBounds(feature.b)
          or not validBounds(exactBounds) then
        return {status = 'unresolved', reason = 'coarse_exact_feature_mismatch'}
      end
      for i = 1, 4 do
        if feature.b[i] ~= exactBounds[i] then
          return {status = 'unresolved', reason = 'coarse_exact_bounds_mismatch'}
        end
      end
      return {
        status = 'resolved',
        ecoId = result.ecoId,
        featureIndex = result.featureIndex,
        featureBounds = {
          minLongitude = feature.b[1],
          minLatitude = feature.b[2],
          maxLongitude = feature.b[3],
          maxLatitude = feature.b[4],
        },
      }
    end
    if result.status == 'no_match' then return {status = 'no_match'} end
    if result.status == 'ambiguous' then
      if type(result.reason) ~= 'string' or result.reason == '' then
        return {status = 'unresolved', reason = 'exact_geometry_invalid_ambiguous_result'}
      end
      return {status = 'ambiguous', reason = result.reason}
    end
    if result.status == 'unresolved' then
      if type(result.reason) ~= 'string' or result.reason == '' then
        return {status = 'unresolved', reason = 'exact_geometry_missing_failure_reason'}
      end
      return {status = 'unresolved', reason = result.reason}
    end
    return {status = 'unresolved', reason = 'exact_geometry_unknown_status'}
  end

  return self
end

return M
) == nil
      or exactGeometry.sourceSha256 ~= sourceSha256 then
    return nil, 'ecoregion_artifact_source_mismatch'
  end

  -- Capture the validated methods once. Callers retaining the reader objects
  -- cannot replace a method later and silently alter this resolver's behavior.
  local candidatesAt = coarseIndex.candidatesAt
  local featureAt = coarseIndex.feature
  local exactResolve = exactGeometry.resolve
  local exactFeatureBounds = exactGeometry.featureBounds

  local self = {
    sourceSha256 = sourceSha256,
    boundsEncoding = 'earthng-picodegree-v1',
  }

  function self:resolve(longitude, latitude)
    local candidates, candidateError = candidatesAt(coarseIndex, longitude, latitude)
    if not candidates then
      return {status = 'unresolved', reason = candidateError or 'coarse_index_query_failed'}
    end
    local result = exactResolve(exactGeometry, longitude, latitude, candidates)
    if type(result) ~= 'table' then
      return {status = 'unresolved', reason = 'exact_geometry_invalid_result'}
    end
    if result.status == 'resolved' then
      if not finiteInteger(result.featureIndex, 0, 4294967295)
          or not finiteInteger(result.ecoId, 1, 65535) then
        return {status = 'unresolved', reason = 'exact_geometry_invalid_identity'}
      end
      local feature = featureAt(coarseIndex, result.featureIndex)
      local exactBounds = exactFeatureBounds(exactGeometry, result.featureIndex)
      if type(feature) ~= 'table' or feature.i ~= result.featureIndex
          or feature.eco ~= result.ecoId or not validBounds(feature.b)
          or not validBounds(exactBounds) then
        return {status = 'unresolved', reason = 'coarse_exact_feature_mismatch'}
      end
      for i = 1, 4 do
        if feature.b[i] ~= exactBounds[i] then
          return {status = 'unresolved', reason = 'coarse_exact_bounds_mismatch'}
        end
      end
      return {
        status = 'resolved',
        ecoId = result.ecoId,
        featureIndex = result.featureIndex,
        featureBounds = {
          minLongitude = feature.b[1],
          minLatitude = feature.b[2],
          maxLongitude = feature.b[3],
          maxLatitude = feature.b[4],
        },
      }
    end
    if result.status == 'no_match' then return {status = 'no_match'} end
    if result.status == 'ambiguous' then
      if type(result.reason) ~= 'string' or result.reason == '' then
        return {status = 'unresolved', reason = 'exact_geometry_invalid_ambiguous_result'}
      end
      return {status = 'ambiguous', reason = result.reason}
    end
    if result.status == 'unresolved' then
      if type(result.reason) ~= 'string' or result.reason == '' then
        return {status = 'unresolved', reason = 'exact_geometry_missing_failure_reason'}
      end
      return {status = 'unresolved', reason = result.reason}
    end
    return {status = 'unresolved', reason = 'exact_geometry_unknown_status'}
  end

  return self
end

return M
