-- Local unpacked-artifact loader for the RESOLVE index and EGR1 geometry.
-- Uses BeamNG VFS path resolution plus standard binary io file handles.
-- JSON decoding is injected so this module does not assume a particular engine JSON API.
local M = {}

local INDEX_JSON_LIMIT = 16 * 1024 * 1024
local MANIFEST_JSON_LIMIT = 32 * 1024 * 1024
local HASH_CHUNK_BYTES = 1024 * 1024

local function fail(reason)
  return nil, reason
end

local function validPath(value)
  return type(value) == 'string' and value ~= '' and not value:match('^%s*$')
end

local function resolveRealPath(fs, virtualPath)
  local existsOk, exists = pcall(fs.fileExists, fs, virtualPath)
  if not existsOk or not exists then return nil, 'artifact_file_missing:' .. virtualPath end
  local ok, realPath = pcall(fs.getFileRealPath, fs, virtualPath)
  if not ok or not validPath(realPath) then
    return nil, 'artifact_real_path_unavailable:' .. virtualPath
  end
  return realPath
end

local function readSmallFile(fs, virtualPath, limit)
  local realPath, err = resolveRealPath(fs, virtualPath)
  if not realPath then return nil, err end
  local openOk, handle, openError = pcall(io.open, realPath, 'rb')
  if not openOk or not handle then
    return nil, 'artifact_open_failed:' .. tostring(openError or virtualPath)
  end
  local ok, size = pcall(handle.seek, handle, 'end')
  if not ok or type(size) ~= 'number' or size < 0 or size > limit then
    pcall(handle.close, handle)
    return nil, 'artifact_json_size_invalid:' .. virtualPath
  end
  local seekOk, position = pcall(handle.seek, handle, 'set', 0)
  if not seekOk or position ~= 0 then
    pcall(handle.close, handle)
    return nil, 'artifact_seek_failed:' .. virtualPath
  end
  local readOk, data = pcall(handle.read, handle, '*a')
  pcall(handle.close, handle)
  if not readOk or type(data) ~= 'string' or #data ~= size then
    return nil, 'artifact_read_failed:' .. virtualPath
  end
  return data
end

local function decodeJson(decoder, raw, path)
  local ok, value = pcall(decoder, raw)
  if not ok or type(value) ~= 'table' then
    return nil, 'artifact_json_decode_failed:' .. path
  end
  return value
end

local function openRandomAccess(fs, virtualPath)
  local realPath, err = resolveRealPath(fs, virtualPath)
  if not realPath then return nil, err end
  local openOk, handle, openError = pcall(io.open, realPath, 'rb')
  if not openOk or not handle then
    return nil, 'geometry_open_failed:' .. tostring(openError or virtualPath)
  end
  local seekOk, size = pcall(handle.seek, handle, 'end')
  if not seekOk or type(size) ~= 'number' or size < 42 or size % 1 ~= 0 then
    pcall(handle.close, handle)
    return nil, 'geometry_file_size_invalid'
  end
  local resetOk, position = pcall(handle.seek, handle, 'set', 0)
  if not resetOk or position ~= 0 then
    pcall(handle.close, handle)
    return nil, 'geometry_initial_seek_failed'
  end

  local source = {size = size, closed = false}
  function source:readAt(offset, length)
    if self.closed or type(offset) ~= 'number' or type(length) ~= 'number'
        or offset < 0 or length < 0 or offset % 1 ~= 0 or length % 1 ~= 0
        or offset + length > self.size then
      return nil
    end
    local okSeek, actual = pcall(handle.seek, handle, 'set', offset)
    if not okSeek or actual ~= offset then return nil end
    local okRead, data = pcall(handle.read, handle, length)
    if not okRead or type(data) ~= 'string' or #data ~= length then return nil end
    return data
  end

  function source:close()
    if self.closed then return true end
    self.closed = true
    local okClose, result = pcall(handle.close, handle)
    return okClose and result ~= nil
  end

  return source
end

local function hashSource(source, sha256)
  local context, err = sha256.new()
  if not context then return nil, err end
  local offset = 0
  while offset < source.size do
    local count = math.min(HASH_CHUNK_BYTES, source.size - offset)
    local chunk = source:readAt(offset, count)
    if type(chunk) ~= 'string' or #chunk ~= count then
      return nil, 'geometry_hash_read_failed'
    end
    local ok, updateError = context:update(chunk)
    if not ok then return nil, updateError end
    offset = offset + count
  end
  return context:final()
end

function M.open(paths, jsonDecode, cacheOptions)
  if type(paths) ~= 'table' or not validPath(paths.index)
      or not validPath(paths.indexManifest) or not validPath(paths.geometry)
      or not validPath(paths.geometryManifest) or type(jsonDecode) ~= 'function' then
    return fail('invalid_ecoregion_artifact_paths_or_decoder')
  end
  local fs = rawget(_G, 'FS')
  if (type(fs) ~= 'table' and type(fs) ~= 'userdata') or type(fs.fileExists) ~= 'function'
      or type(fs.getFileRealPath) ~= 'function' then
    return fail('beamng_vfs_api_unavailable')
  end
  if type(io) ~= 'table' or type(io.open) ~= 'function' then
    return fail('binary_io_unavailable')
  end

  local indexRaw, indexReadError = readSmallFile(fs, paths.index, INDEX_JSON_LIMIT)
  if not indexRaw then return fail(indexReadError) end
  local indexManifestRaw, indexManifestReadError =
    readSmallFile(fs, paths.indexManifest, MANIFEST_JSON_LIMIT)
  if not indexManifestRaw then return fail(indexManifestReadError) end
  local geometryManifestRaw, geometryManifestReadError =
    readSmallFile(fs, paths.geometryManifest, MANIFEST_JSON_LIMIT)
  if not geometryManifestRaw then return fail(geometryManifestReadError) end

  local index, indexDecodeError = decodeJson(jsonDecode, indexRaw, paths.index)
  if not index then return fail(indexDecodeError) end
  local indexManifest, indexManifestDecodeError =
    decodeJson(jsonDecode, indexManifestRaw, paths.indexManifest)
  if not indexManifest then return fail(indexManifestDecodeError) end
  local geometryManifest, geometryManifestDecodeError =
    decodeJson(jsonDecode, geometryManifestRaw, paths.geometryManifest)
  if not geometryManifest then return fail(geometryManifestDecodeError) end

  local sha256 = require('ge/extensions/e2r/sha256')
  local indexReaderModule = require('ge/extensions/e2r/ecoregion_index')
  local geometryReaderModule = require('ge/extensions/e2r/ecoregion_geometry')
  local resolverModule = require('ge/extensions/e2r/ecoregion_resolver')

  local indexReader, indexError =
    indexReaderModule.new(index, indexRaw, indexManifest, sha256.digest)
  if not indexReader then return fail(indexError) end

  local geometrySource, sourceError = openRandomAccess(fs, paths.geometry)
  if not geometrySource then return fail(sourceError) end

  local function verifyGeometry(source)
    return hashSource(source, sha256)
  end
  local geometryReader, geometryError =
    geometryReaderModule.new(geometrySource, geometryManifest, verifyGeometry, cacheOptions)
  if not geometryReader then
    geometrySource:close()
    return fail(geometryError)
  end

  local resolver, resolverError = resolverModule.new(indexReader, geometryReader)
  if not resolver then
    geometrySource:close()
    return fail(resolverError)
  end

  -- Do not expose the mutable random-access source handle. The geometry
  -- reader owns its read closure; this bundle owns only its close lifecycle.
  local isClosed = false
  local clearGeometryCache = geometryReader.clearCache
  local closeGeometrySource = geometrySource.close
  local bundle = {
    index = indexReader,
    geometry = geometryReader,
    resolver = resolver,
    closed = false,
  }
  function bundle:close()
    if isClosed then return true end
    isClosed = true
    self.closed = true
    clearGeometryCache(geometryReader)
    return closeGeometrySource(geometrySource)
  end
  return bundle
end

return M
