-- Local VFS loader for a packaged schema-v2 habitat context shard and sidecar.
-- This is an opt-in adapter only; it is not connected to generator.lua or spawn paths.
-- The entire compact JSON shard is read under an explicit byte cap, hashed, decoded,
-- and schema/evidence-validated before a dataset reader is returned.
local M = {}

local DEFAULT_SHARD_LIMIT = 256 * 1024 * 1024
local HARD_SHARD_LIMIT = 512 * 1024 * 1024
local MANIFEST_LIMIT = 1024 * 1024

local function nonEmpty(value)
  return type(value) == 'string' and value ~= '' and not value:match('^%s*$')
end

local function finiteInteger(value, minimum, maximum)
  return type(value) == 'number' and value == value
      and value > -math.huge and value < math.huge
      and value % 1 == 0 and value >= minimum and value <= maximum
end

local function basename(path)
  return path:match('([^/]+)$') or path
end

local function resolveRealPath(fs, virtualPath)
  local existsOk, exists = pcall(fs.fileExists, fs, virtualPath)
  if not existsOk or not exists then
    return nil, 'habitat_artifact_file_missing:' .. virtualPath
  end
  local ok, realPath = pcall(fs.getFileRealPath, fs, virtualPath)
  if not ok or not nonEmpty(realPath) then
    return nil, 'habitat_artifact_real_path_unavailable:' .. virtualPath
  end
  return realPath
end

local function readBoundedFile(fs, virtualPath, limit)
  local realPath, pathError = resolveRealPath(fs, virtualPath)
  if not realPath then return nil, pathError end

  local openOk, handle, openError = pcall(io.open, realPath, 'rb')
  if not openOk or not handle then
    return nil, 'habitat_artifact_open_failed:' .. tostring(openError or virtualPath)
  end

  local sizeOk, size = pcall(handle.seek, handle, 'end')
  if not sizeOk or not finiteInteger(size, 0, limit) then
    pcall(handle.close, handle)
    return nil, 'habitat_artifact_size_invalid:' .. virtualPath
  end
  local seekOk, position = pcall(handle.seek, handle, 'set', 0)
  if not seekOk or position ~= 0 then
    pcall(handle.close, handle)
    return nil, 'habitat_artifact_seek_failed:' .. virtualPath
  end

  local readOk, raw = pcall(handle.read, handle, '*a')
  local closeOk, closeResult = pcall(handle.close, handle)
  if not readOk or not closeOk or closeResult == nil
      or type(raw) ~= 'string' or #raw ~= size then
    return nil, 'habitat_artifact_read_failed:' .. virtualPath
  end
  return raw
end

local function decodeJson(jsonDecode, raw, label)
  local ok, value = pcall(jsonDecode, raw)
  if not ok or type(value) ~= 'table' then
    return nil, 'habitat_artifact_json_decode_failed:' .. label
  end
  return value
end

function M.open(paths, jsonDecode, options)
  options = type(options) == 'table' and options or {}
  if type(paths) ~= 'table' or not nonEmpty(paths.shard)
      or not nonEmpty(paths.manifest) or type(jsonDecode) ~= 'function' then
    return nil, 'invalid_habitat_artifact_paths_or_decoder'
  end
  if type(io) ~= 'table' or type(io.open) ~= 'function' then
    return nil, 'binary_io_unavailable'
  end
  local fs = rawget(_G, 'FS')
  if (type(fs) ~= 'table' and type(fs) ~= 'userdata')
      or type(fs.fileExists) ~= 'function'
      or type(fs.getFileRealPath) ~= 'function' then
    return nil, 'beamng_vfs_api_unavailable'
  end

  local shardLimit = options.maxShardBytes or DEFAULT_SHARD_LIMIT
  if not finiteInteger(shardLimit, 1, HARD_SHARD_LIMIT) then
    return nil, 'invalid_habitat_shard_size_limit'
  end
  local expectedSource = options.expectedEcoregionSourceSha256
  if type(expectedSource) ~= 'string' or #expectedSource ~= 64
      or expectedSource:match('^[0-9a-f]+$') == nil then
    return nil, 'missing_expected_ecoregion_source_fingerprint'
  end
  local expectedTileSizeM = options.expectedTileSizeM
  if expectedTileSizeM ~= nil and (type(expectedTileSizeM) ~= 'number'
      or expectedTileSizeM ~= expectedTileSizeM or expectedTileSizeM <= 0
      or expectedTileSizeM >= math.huge) then
    return nil, 'invalid_expected_habitat_tile_size'
  end

  local manifestRaw, manifestReadError =
    readBoundedFile(fs, paths.manifest, MANIFEST_LIMIT)
  if not manifestRaw then return nil, manifestReadError end
  local manifest, manifestError = decodeJson(jsonDecode, manifestRaw, paths.manifest)
  if not manifest then return nil, manifestError end
  if manifest.artifactFile ~= basename(paths.shard) then
    return nil, 'habitat_manifest_artifact_name_mismatch'
  end

  local shardRaw, shardReadError = readBoundedFile(fs, paths.shard, shardLimit)
  if not shardRaw then return nil, shardReadError end

  local sha256 = require('ge/extensions/e2r/sha256')
  local datasetModule = require('ge/extensions/e2r/vegetation_context_dataset')
  return datasetModule.loadVerified(
    shardRaw,
    jsonDecode,
    manifest,
    sha256.digest,
    expectedTileSizeM,
    expectedSource
  )
end

return M
) or path
  return normalized:match('([^/]+)$')
end

local function resolveRealPath(fs, virtualPath)
  local existsOk, exists = pcall(fs.fileExists, fs, virtualPath)
  if not existsOk or not exists then
    return nil, 'habitat_artifact_file_missing:' .. virtualPath
  end
  local ok, realPath = pcall(fs.getFileRealPath, fs, virtualPath)
  if not ok or not nonEmpty(realPath) then
    return nil, 'habitat_artifact_real_path_unavailable:' .. virtualPath
  end
  return realPath
end

local function readBoundedFile(fs, virtualPath, limit)
  local realPath, pathError = resolveRealPath(fs, virtualPath)
  if not realPath then return nil, pathError end

  local openOk, handle, openError = pcall(io.open, realPath, 'rb')
  if not openOk or not handle then
    return nil, 'habitat_artifact_open_failed:' .. tostring(openError or virtualPath)
  end

  local sizeOk, size = pcall(handle.seek, handle, 'end')
  if not sizeOk or not finiteInteger(size, 0, limit) then
    pcall(handle.close, handle)
    return nil, 'habitat_artifact_size_invalid:' .. virtualPath
  end
  local seekOk, position = pcall(handle.seek, handle, 'set', 0)
  if not seekOk or position ~= 0 then
    pcall(handle.close, handle)
    return nil, 'habitat_artifact_seek_failed:' .. virtualPath
  end

  local readOk, raw = pcall(handle.read, handle, '*a')
  local closeOk = pcall(handle.close, handle)
  if not readOk or not closeOk or type(raw) ~= 'string' or #raw ~= size then
    return nil, 'habitat_artifact_read_failed:' .. virtualPath
  end
  return raw
end

local function decodeJson(jsonDecode, raw, label)
  local ok, value = pcall(jsonDecode, raw)
  if not ok or type(value) ~= 'table' then
    return nil, 'habitat_artifact_json_decode_failed:' .. label
  end
  return value
end

function M.open(paths, jsonDecode, options)
  options = type(options) == 'table' and options or {}
  if type(paths) ~= 'table' or not nonEmpty(paths.shard)
      or not nonEmpty(paths.manifest) or type(jsonDecode) ~= 'function' then
    return nil, 'invalid_habitat_artifact_paths_or_decoder'
  end
  if type(io) ~= 'table' or type(io.open) ~= 'function' then
    return nil, 'binary_io_unavailable'
  end
  local fs = rawget(_G, 'FS')
  if (type(fs) ~= 'table' and type(fs) ~= 'userdata')
      or type(fs.fileExists) ~= 'function'
      or type(fs.getFileRealPath) ~= 'function' then
    return nil, 'beamng_vfs_api_unavailable'
  end

  local shardLimit = options.maxShardBytes or DEFAULT_SHARD_LIMIT
  if not finiteInteger(shardLimit, 1, HARD_SHARD_LIMIT) then
    return nil, 'invalid_habitat_shard_size_limit'
  end
  local expectedSource = options.expectedEcoregionSourceSha256
  if type(expectedSource) ~= 'string' or #expectedSource ~= 64
      or expectedSource:match('^[0-9a-f]+$') == nil then
    return nil, 'missing_expected_ecoregion_source_fingerprint'
  end
  local expectedTileSizeM = options.expectedTileSizeM
  if expectedTileSizeM ~= nil and (type(expectedTileSizeM) ~= 'number'
      or expectedTileSizeM ~= expectedTileSizeM or expectedTileSizeM <= 0
      or expectedTileSizeM >= math.huge) then
    return nil, 'invalid_expected_habitat_tile_size'
  end

  local manifestRaw, manifestReadError =
    readBoundedFile(fs, paths.manifest, MANIFEST_LIMIT)
  if not manifestRaw then return nil, manifestReadError end
  local manifest, manifestError = decodeJson(jsonDecode, manifestRaw, paths.manifest)
  if not manifest then return nil, manifestError end
  if manifest.artifactFile ~= basename(paths.shard) then
    return nil, 'habitat_manifest_artifact_name_mismatch'
  end

  local shardRaw, shardReadError = readBoundedFile(fs, paths.shard, shardLimit)
  if not shardRaw then return nil, shardReadError end

  local sha256 = require('ge/extensions/e2r/sha256')
  local datasetModule = require('ge/extensions/e2r/vegetation_context_dataset')
  return datasetModule.loadVerified(
    shardRaw,
    jsonDecode,
    manifest,
    sha256.digest,
    expectedTileSizeM,
    expectedSource
  )
end

return M
