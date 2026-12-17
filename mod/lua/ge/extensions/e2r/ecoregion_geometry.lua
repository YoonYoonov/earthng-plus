-- Offline RESOLVE EGR1 geometry reader and exact point-query prototype.
-- The caller supplies already-loaded binary bytes, manifest metadata and coarse candidates.
-- No filesystem, network, JSON, compression or generator dependency lives here.
local M = {}

local HEADER_BYTES = 42
local RECORD_HEADER_BYTES = 42
local FORMAT_VERSION = 1
local COORDINATE_SCALE = 1000000000000
local BOUNDARY_EPSILON = 1e-12
local MAX_SAFE_INTEGER = 9007199254740991

local function fail(reason)
  return {status = 'unresolved', reason = reason}
end

local function finiteNumber(value)
  return type(value) == 'number' and value == value
      and value > -math.huge and value < math.huge
end

local function denseArrayLength(values)
  if type(values) ~= 'table' then return nil end
  local count, maximum = 0, 0
  for index in pairs(values) do
    if not finiteNumber(index) or index < 1 or index % 1 ~= 0 then return nil end
    count = count + 1
    if index > maximum then maximum = index end
  end
  if count ~= maximum then return nil end
  return count
end

local function hexBytes(value)
  if type(value) ~= 'string' or #value ~= 64 or value:find('[^%x]') then return nil end
  local out = {}
  for i = 1, 64, 2 do out[#out + 1] = string.char(tonumber(value:sub(i, i + 1), 16)) end
  return table.concat(out)
end

local function readU16(data, offset)
  local a, b = data:byte(offset, offset + 1)
  if not b then return nil end
  return a * 256 + b
end

local function readU32(data, offset)
  local a, b, c, d = data:byte(offset, offset + 3)
  if not d then return nil end
  return ((a * 256 + b) * 256 + c) * 256 + d
end

-- Decode an IEEE-754 binary64 value using arithmetic only, avoiding string.unpack.
local function readF64(data, offset)
  local bytes = {data:byte(offset, offset + 7)}
  if #bytes ~= 8 then return nil end
  local sign = bytes[1] >= 128 and -1 or 1
  local exponent = (bytes[1] % 128) * 16 + math.floor(bytes[2] / 16)
  local fraction = (bytes[2] % 16) * 2 ^ 48
  for i = 3, 8 do fraction = fraction + bytes[i] * 2 ^ ((8 - i) * 8) end
  if exponent == 2047 then return nil end
  if exponent == 0 then
    if fraction == 0 then return sign * 0 end
    return sign * (fraction / 2 ^ 52) * 2 ^ -1022
  end
  return sign * (1 + fraction / 2 ^ 52) * 2 ^ (exponent - 1023)
end

local function readVaruint(data, offset, limit)
  local value, multiplier = 0, 1
  while offset <= limit do
    local byte = data:byte(offset)
    offset = offset + 1
    local part = byte % 128
    if part > 0 and multiplier > MAX_SAFE_INTEGER / part then return nil end
    value = value + part * multiplier
    if value > MAX_SAFE_INTEGER then return nil end
    if byte < 128 then return value, offset end
    multiplier = multiplier * 128
    if multiplier > MAX_SAFE_INTEGER then return nil end
  end
  return nil
end

local function readZigzag(data, offset, limit)
  local value, nextOffset = readVaruint(data, offset, limit)
  if not value then return nil end
  if value % 2 == 0 then return value / 2, nextOffset end
  return -(value + 1) / 2, nextOffset
end

local function decodeGeometry(data, first, last, maxDecodedPoints)
  local totalPoints = 0
  local kindCode = data:byte(first)
  if kindCode ~= 1 and kindCode ~= 2 then return nil, 'unknown_geometry_type' end
  local offset = first + 1
  local polygonCount
  polygonCount, offset = readVaruint(data, offset, last)
  if not polygonCount or polygonCount < 1 or polygonCount > 100000 then
    return nil, 'invalid_polygon_count'
  end
  local polygons = {}
  for p = 1, polygonCount do
    local ringCount
    ringCount, offset = readVaruint(data, offset, last)
    if not ringCount or ringCount < 1 or ringCount > 100000 then
      return nil, 'invalid_ring_count'
    end
    local rings = {}
    for r = 1, ringCount do
      local pointCount
      pointCount, offset = readVaruint(data, offset, last)
      if not pointCount or pointCount < 4 or pointCount > 10000000 then
        return nil, 'invalid_point_count'
      end
      if totalPoints + pointCount > maxDecodedPoints then
        return nil, 'geometry_decoded_point_budget_exceeded'
      end
      totalPoints = totalPoints + pointCount
      local points, x, y = {}, 0, 0
      for i = 1, pointCount do
        local dx, dy
        dx, offset = readZigzag(data, offset, last)
        if dx == nil then return nil, 'invalid_longitude_delta' end
        dy, offset = readZigzag(data, offset, last)
        if dy == nil then return nil, 'invalid_latitude_delta' end
        x, y = x + dx, y + dy
        if math.abs(x) > MAX_SAFE_INTEGER or math.abs(y) > MAX_SAFE_INTEGER then
          return nil, 'coordinate_integer_overflow'
        end
        local lon, lat = x / COORDINATE_SCALE, y / COORDINATE_SCALE
        if lon < -180 or lon > 180 or lat < -90 or lat > 90 then
          return nil, 'coordinate_outside_wgs84'
        end
        points[i] = {lon, lat}
      end
      local a, b = points[1], points[#points]
      if a[1] ~= b[1] or a[2] ~= b[2] then return nil, 'ring_not_closed' end
      rings[r] = points
    end
    polygons[p] = rings
  end
  if offset ~= last + 1 then return nil, 'geometry_payload_trailing_bytes' end
  if kindCode == 1 and polygonCount ~= 1 then return nil, 'invalid_polygon_payload' end
  return polygons, nil, totalPoints
end

local function pointOnSegment(x, y, a, b)
  local dx, dy = b[1] - a[1], b[2] - a[2]
  local lengthSquared = dx * dx + dy * dy
  local epsilonSquared = BOUNDARY_EPSILON * BOUNDARY_EPSILON
  if lengthSquared == 0 then
    local offsetX, offsetY = x - a[1], y - a[2]
    return offsetX * offsetX + offsetY * offsetY <= epsilonSquared
  end

  -- Distance to the finite segment (not its infinite supporting line).
  -- Clamping the projection makes endpoint behavior match GEOS line distance.
  local projection = ((x - a[1]) * dx + (y - a[2]) * dy) / lengthSquared
  if projection < 0 then projection = 0
  elseif projection > 1 then projection = 1 end
  local closestX = a[1] + projection * dx
  local closestY = a[2] + projection * dy
  local offsetX, offsetY = x - closestX, y - closestY
  return offsetX * offsetX + offsetY * offsetY <= epsilonSquared
end

local function ringRelation(x, y, ring)
  local inside = false
  local previous = ring[#ring]
  for i = 1, #ring do
    local current = ring[i]
    if pointOnSegment(x, y, previous, current) then return 'boundary' end
    if (current[2] > y) ~= (previous[2] > y) then
      local crossingX = current[1] + (y - current[2])
          * (previous[1] - current[1]) / (previous[2] - current[2])
      if x < crossingX then inside = not inside end
    end
    previous = current
  end
  return inside and 'inside' or 'outside'
end

local function hasAntimeridianEdge(polygons)
  for _, rings in ipairs(polygons) do
    for _, ring in ipairs(rings) do
      for i = 2, #ring do
        if math.abs(ring[i][1] - ring[i - 1][1]) > 180 then return true end
      end
    end
  end
  return false
end

local function geometryRelation(x, y, polygons)
  local anyInside = false
  for _, rings in ipairs(polygons) do
    local outer = ringRelation(x, y, rings[1])
    if outer == 'boundary' then return 'boundary' end

    -- GEOS boundary distance considers every ring, including holes, even
    -- when the query point is just outside the polygon's exterior ring.
    -- Check all hole boundaries before applying the exterior/hole interior
    -- relationship, otherwise epsilon-near hole points can diverge from GEOS.
    local inHole = false
    for i = 2, #rings do
      local hole = ringRelation(x, y, rings[i])
      if hole == 'boundary' then return 'boundary' end
      if hole == 'inside' then inHole = true end
    end

    if outer == 'inside' and not inHole then anyInside = true end
  end
  return anyInside and 'inside' or 'outside'
end

function M.new(source, manifest, sha256, cacheOptions)
  if type(manifest) ~= 'table' then return nil, 'invalid_geometry_inputs' end
  local binarySize, readAt, hashTarget
  if type(source) == 'string' then
    binarySize = #source
    readAt = function(offset, length) return source:sub(offset + 1, offset + length) end
    hashTarget = source
  elseif type(source) == 'table' and finiteNumber(source.size)
      and source.size >= HEADER_BYTES and source.size % 1 == 0
      and type(source.readAt) == 'function' then
    binarySize = source.size
    readAt = function(offset, length)
      local ok, bytes = pcall(source.readAt, source, offset, length)
      if not ok then return nil end
      return bytes
    end
    hashTarget = source
  else
    return nil, 'invalid_geometry_source'
  end
  if type(sha256) ~= 'function' then return nil, 'artifact_sha256_verifier_required' end
  if manifest.format ~= 'earthng-resolve-exact-geometry'
      or manifest.formatVersion ~= FORMAT_VERSION
      or manifest.recordEncoding ~= 'earthng-ecoregion-feature-record-v1'
      or manifest.boundsEncoding ~= 'earthng-picodegree-v1'
      or manifest.topologyPolicy ~= 'source-and-quantized-valid-non-antimeridian-v1' then
    return nil, 'unsupported_geometry_manifest'
  end
  if type(manifest.source) ~= 'table' or type(manifest.source.sha256) ~= 'string' then
    return nil, 'missing_source_fingerprint'
  end
  if manifest.source.crs ~= 'EPSG:4326'
      or manifest.source.geometryModified ~= true
      or manifest.source.geometryTransformation
        ~= '2D longitude/latitude coordinates rounded to 1e-12 degrees for deterministic integer encoding'
      or manifest.source.geometrySimplified ~= false
      or manifest.source.geometryRepaired ~= false then
    return nil, 'geometry_source_transformation_provenance_invalid'
  end
  local expectedSource = hexBytes(manifest.source.sha256)
  if not expectedSource then return nil, 'invalid_source_fingerprint' end
  local header = readAt(0, HEADER_BYTES)
  if type(header) ~= 'string' or #header ~= HEADER_BYTES or header:sub(1, 4) ~= 'EGR1' then
    return nil, 'invalid_geometry_header'
  end
  local version, count = readU16(header, 5), readU32(header, 7)
  if version ~= FORMAT_VERSION then return nil, 'unsupported_geometry_version' end
  if count == nil or header:sub(11, 42) ~= expectedSource then
    return nil, 'geometry_source_fingerprint_mismatch'
  end
  local manifestRecordCount = denseArrayLength(manifest.records)
  if manifestRecordCount == nil or manifestRecordCount ~= count then
    return nil, 'geometry_directory_count_mismatch'
  end
  if type(manifest.geometryFileBytes) ~= 'number' or manifest.geometryFileBytes ~= binarySize then
    return nil, 'geometry_file_size_mismatch'
  end
  if type(manifest.geometryFileSha256) ~= 'string' then return nil, 'missing_artifact_fingerprint' end
  local digestOk, actualDigest = pcall(sha256, hashTarget)
  if not digestOk or type(actualDigest) ~= 'string'
      or actualDigest:lower() ~= manifest.geometryFileSha256:lower() then
    return nil, 'geometry_artifact_fingerprint_mismatch'
  end

  local directory = {}
  local expectedOffset = HEADER_BYTES
  local previousFeatureIndex = nil
  for recordPosition = 1, manifestRecordCount do
    local row = manifest.records[recordPosition]
    if type(row) ~= 'table' or not finiteNumber(row.featureIndex)
        or row.featureIndex < 0 or row.featureIndex > 4294967295 or row.featureIndex % 1 ~= 0
        or not finiteNumber(row.ecoId) or row.ecoId <= 0 or row.ecoId > 65535 or row.ecoId % 1 ~= 0
        or not finiteNumber(row.offset) or not finiteNumber(row.length)
        or denseArrayLength(row.bounds) ~= 4
        or type(row.sourceValid) ~= 'boolean'
        or type(row.quantizedTopologyValid) ~= 'boolean'
        or type(row.sourceAntimeridianCrossing) ~= 'boolean'
        or type(row.antimeridianCrossing) ~= 'boolean'
        or type(row.topologyAccepted) ~= 'boolean' then
      return nil, 'invalid_geometry_directory_entry'
    end
    local expectedTopologyAcceptance = row.sourceValid
        and row.quantizedTopologyValid
        and not row.sourceAntimeridianCrossing and not row.antimeridianCrossing
    if row.topologyAccepted ~= expectedTopologyAcceptance then
      return nil, 'geometry_topology_metadata_mismatch'
    end

    if row.quantizedTopologyValid then
      if row.quantizedTopologyReason ~= nil then
        return nil, 'spurious_quantized_topology_reason'
      end
    elseif type(row.quantizedTopologyReason) ~= 'string'
        or row.quantizedTopologyReason == '' then
      return nil, 'missing_quantized_topology_reason'
    end

    local expectedTopologyReason = nil
    if not row.sourceValid then
      if type(row.invalidityReason) ~= 'string' or row.invalidityReason == '' then
        return nil, 'missing_source_invalidity_reason'
      end
      expectedTopologyReason = row.invalidityReason
    elseif row.sourceAntimeridianCrossing or row.antimeridianCrossing then
      expectedTopologyReason = 'antimeridian_unwrap_required'
    elseif not row.quantizedTopologyValid then
      expectedTopologyReason = 'quantization_topology_invalid'
    end
    if row.sourceValid and row.invalidityReason ~= nil then
      return nil, 'spurious_source_invalidity_reason'
    end
    if row.topologyReason ~= expectedTopologyReason then
      return nil, 'geometry_topology_reason_mismatch'
    end

    for i = 1, 4 do
      if not finiteNumber(row.bounds[i]) then return nil, 'invalid_geometry_directory_bounds' end
    end
    if row.bounds[1] < -180 or row.bounds[3] > 180
        or row.bounds[2] < -90 or row.bounds[4] > 90
        or row.bounds[1] > row.bounds[3] or row.bounds[2] > row.bounds[4] then
      return nil, 'geometry_directory_bounds_outside_wgs84'
    end
    if directory[row.featureIndex] then return nil, 'duplicate_geometry_feature_index' end
    local offset, length = row.offset, row.length
    if offset ~= expectedOffset or offset % 1 ~= 0 or length < RECORD_HEADER_BYTES
        or length % 1 ~= 0 or offset + length > binarySize then
      return nil, 'geometry_directory_range_invalid'
    end
    if previousFeatureIndex ~= nil and row.featureIndex <= previousFeatureIndex then
      return nil, 'geometry_directory_feature_order_invalid'
    end
    expectedOffset = offset + length
    previousFeatureIndex = row.featureIndex
    directory[row.featureIndex] = row
  end
  if expectedOffset ~= binarySize then
    return nil, 'geometry_directory_trailing_or_unreferenced_bytes'
  end

  cacheOptions = type(cacheOptions) == 'table' and cacheOptions or {}
  local maxCacheEntries = cacheOptions.maxEntries or 64
  local maxCachePoints = cacheOptions.maxPoints or 250000
  local maxDecodedPoints = cacheOptions.maxDecodedPoints or 2000000
  local maxRecordBytes = cacheOptions.maxRecordBytes or 134217728
  if not finiteNumber(maxCacheEntries) or maxCacheEntries < 0 or maxCacheEntries > 128
      or maxCacheEntries % 1 ~= 0 or not finiteNumber(maxCachePoints)
      or maxCachePoints < 0 or maxCachePoints > 500000 or maxCachePoints % 1 ~= 0
      or not finiteNumber(maxDecodedPoints) or maxDecodedPoints < 1
      or maxDecodedPoints > 2000000 or maxDecodedPoints % 1 ~= 0
      or not finiteNumber(maxRecordBytes) or maxRecordBytes < RECORD_HEADER_BYTES
      or maxRecordBytes > 268435456 or maxRecordBytes % 1 ~= 0 then
    return nil, 'invalid_geometry_cache_limits'
  end
  local cache, cacheClock, cachedPoints, cachedEntries = {}, 0, 0, 0
  -- Keep the validated source, manifest and directory private to this reader.
  -- Public methods close over these values so callers cannot mutate the query index.
  local self = {sourceSha256 = manifest.source.sha256:lower()}

  local function cacheGet(featureIndex)
    local entry = cache[featureIndex]
    if not entry then return nil end
    cacheClock = cacheClock + 1
    entry.used = cacheClock
    return entry.polygons
  end

  local function cachePut(featureIndex, polygons, pointCount)
    if maxCacheEntries == 0 or pointCount > maxCachePoints then return end
    local previous = cache[featureIndex]
    if previous then
      cachedPoints = cachedPoints - previous.pointCount
      cachedEntries = cachedEntries - 1
    end
    cacheClock = cacheClock + 1
    cache[featureIndex] = {polygons = polygons, pointCount = pointCount, used = cacheClock}
    cachedPoints = cachedPoints + pointCount
    cachedEntries = cachedEntries + 1
    while cachedEntries > maxCacheEntries or cachedPoints > maxCachePoints do
      local oldestKey, oldestUse
      for key, entry in pairs(cache) do
        if oldestUse == nil or entry.used < oldestUse then
          oldestKey, oldestUse = key, entry.used
        end
      end
      if oldestKey == nil then break end
      local evicted = cache[oldestKey]
      cache[oldestKey] = nil
      cachedPoints = cachedPoints - evicted.pointCount
      cachedEntries = cachedEntries - 1
    end
  end

  local function decodeRecord(row)
    local length = row.length
    if length > maxRecordBytes then return nil, 'geometry_record_byte_budget_exceeded' end
    local record = readAt(row.offset, length)
    if type(record) ~= 'string' or #record ~= length then
      return nil, 'geometry_record_read_failed'
    end
    if readU32(record, 1) ~= row.featureIndex
        or readU16(record, 5) ~= row.ecoId then return nil, 'geometry_record_identity_mismatch' end
    local bounds = {}
    for i = 1, 4 do
      bounds[i] = readF64(record, 7 + (i - 1) * 8)
      if bounds[i] == nil then return nil, 'invalid_geometry_record_bounds' end
    end
    local payloadLength = readU32(record, 39)
    if not payloadLength or payloadLength ~= length - RECORD_HEADER_BYTES then
      return nil, 'geometry_record_payload_length_mismatch'
    end
    for i = 1, 4 do
      if bounds[i] ~= row.bounds[i] then
        return nil, 'geometry_record_bounds_mismatch'
      end
    end
    return decodeGeometry(record, RECORD_HEADER_BYTES + 1, length, maxDecodedPoints)
  end

  function self:resolve(longitude, latitude, candidateFeatureIndices)
    longitude, latitude = tonumber(longitude), tonumber(latitude)
    if not longitude or not latitude or longitude ~= longitude or latitude ~= latitude
        or longitude < -180 or longitude > 180 or latitude < -90 or latitude > 90 then
      return fail('invalid_query_coordinate')
    end
    if type(candidateFeatureIndices) ~= 'table' then
      return fail('coarse_candidates_required')
    end
    local candidateCount, maxCandidatePosition = 0, 0
    for position, featureIndex in pairs(candidateFeatureIndices) do
      if not finiteNumber(position) or position < 1 or position % 1 ~= 0
          or not finiteNumber(featureIndex) or featureIndex < 0
          or featureIndex > 4294967295 or featureIndex % 1 ~= 0 then
        return fail('invalid_coarse_candidate')
      end
      candidateCount = candidateCount + 1
      if position > maxCandidatePosition then maxCandidatePosition = position end
    end
    if candidateCount ~= maxCandidatePosition then
      return fail('sparse_coarse_candidate_list')
    end

    local matches, boundary = {}, false
    local previousFeatureIndex = -1
    for position = 1, maxCandidatePosition do
      local featureIndex = candidateFeatureIndices[position]
      if featureIndex <= previousFeatureIndex then
        return fail('coarse_candidates_not_sorted_unique')
      end
      previousFeatureIndex = featureIndex
      local row = directory[featureIndex]
      if not row then return fail('coarse_candidate_missing_geometry_record') end
      if row.topologyAccepted == true then
        local b = row.bounds
        if longitude >= b[1] - BOUNDARY_EPSILON and longitude <= b[3] + BOUNDARY_EPSILON
            and latitude >= b[2] - BOUNDARY_EPSILON and latitude <= b[4] + BOUNDARY_EPSILON then
          local polygons = cacheGet(featureIndex)
          if not polygons then
            local pointCount, reason
            polygons, reason, pointCount = decodeRecord(row)
            if not polygons then return fail(reason) end
            if hasAntimeridianEdge(polygons) then
              return fail('antimeridian_geometry_requires_unwrap')
            end
            cachePut(featureIndex, polygons, pointCount)
          end
          local relation = geometryRelation(longitude, latitude, polygons)
          if relation == 'boundary' then boundary = true
          elseif relation == 'inside' then
            matches[#matches + 1] = {ecoId = row.ecoId, featureIndex = row.featureIndex}
          end
        end
      end
    end
    if boundary or #matches > 1 then
      return {status = 'ambiguous', reason = boundary and 'point_on_ecoregion_boundary' or 'multiple_ecoregion_matches'}
    end
    if #matches == 0 then return {status = 'no_match'} end
    return {status = 'resolved', ecoId = matches[1].ecoId, featureIndex = matches[1].featureIndex}
  end

  function self:featureBounds(featureIndex)
    local row = directory[featureIndex]
    if not row then return nil end
    return {row.bounds[1], row.bounds[2], row.bounds[3], row.bounds[4]}
  end

  function self:cacheStats()
    return {entries = cachedEntries, points = cachedPoints,
      maxEntries = maxCacheEntries, maxPoints = maxCachePoints,
      maxDecodedPoints = maxDecodedPoints, maxRecordBytes = maxRecordBytes}
  end

  function self:clearCache()
    cache = {}
    cachedEntries, cachedPoints = 0, 0
  end

  return self
end

M.FORMAT_VERSION = FORMAT_VERSION
M.COORDINATE_SCALE = COORDINATE_SCALE
M.HEADER_BYTES = HEADER_BYTES
return M
