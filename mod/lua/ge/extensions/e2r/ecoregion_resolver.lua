-- Bounded coarse-index + exact-geometry RESOLVE query facade.
-- Inputs are already-loaded and independently validated by their reader modules.
local M = {}

function M.new(coarseIndex, exactGeometry)
  if type(coarseIndex) ~= 'table' or type(coarseIndex.candidatesAt) ~= 'function'
      or type(exactGeometry) ~= 'table' or type(exactGeometry.resolve) ~= 'function'
      or type(exactGeometry.featureBounds) ~= 'function' then
    return nil, 'invalid_ecoregion_resolver_dependencies'
  end

  if type(coarseIndex.sourceSha256) ~= 'string'
      or type(exactGeometry.sourceSha256) ~= 'string'
      or coarseIndex.sourceSha256 ~= exactGeometry.sourceSha256 then
    return nil, 'ecoregion_artifact_source_mismatch'
  end

  local self = {
    sourceSha256 = coarseIndex.sourceSha256,
    boundsEncoding = 'earthng-picodegree-v1',
  }

  function self:resolve(longitude, latitude)
    local candidates, candidateError = coarseIndex:candidatesAt(longitude, latitude)
    if not candidates then
      return {status = 'unresolved', reason = candidateError or 'coarse_index_query_failed'}
    end
    local result = exactGeometry:resolve(longitude, latitude, candidates)
    if type(result) ~= 'table' then
      return {status = 'unresolved', reason = 'exact_geometry_invalid_result'}
    end
    if result.status == 'resolved' then
      local feature = coarseIndex:feature(result.featureIndex)
      local exactBounds = exactGeometry:featureBounds(result.featureIndex)
      if not feature or feature.eco ~= result.ecoId or type(exactBounds) ~= 'table'
          or #exactBounds ~= 4 then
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
    return result
  end

  return self
end

return M
