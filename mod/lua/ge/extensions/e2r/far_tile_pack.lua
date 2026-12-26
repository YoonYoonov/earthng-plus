-- Reader for the offline EGFT v1 far-tile pack.
-- This module only decodes and validates assets; it does not switch the active far renderer.
local M = {}
local okFfi, ffi = pcall(require, 'ffi')
if not okFfi then ffi = nil end

local function u16(data, at)
  local a, b = data:byte(at, at + 1)
  if not b then return nil end
  return a + b * 256
end

local function u32(data, at)
  local a, b, c, d = data:byte(at, at + 3)
  if not d then return nil end
  return a + b * 256 + c * 65536 + d * 16777216
end

local function i32(data, at)
  local value = u32(data, at)
  if not value then return nil end
  return value >= 2147483648 and value - 4294967296 or value
end

local function finiteArray(values, count)
  for i = 0, count - 1 do
    local value = tonumber(values[i])
    if value ~= value or value == math.huge or value == -math.huge then return false end
  end
  return true
end

local function copyArray(data, at, ctype, count, stride)
  local bytes = count * stride
  if bytes < 0 or at + bytes - 1 > #data then return nil, at end
  local values = ffi.new(ctype .. '[?]', count)
  ffi.copy(values, data:sub(at, at + bytes - 1), bytes)
  return values, at + bytes
end

function M.parse(data, expected)
  if type(data) ~= 'string' then return nil, 'tile payload must be a byte string' end
  if not ffi then return nil, 'LuaJIT FFI is unavailable' end
  if #data < 28 or data:sub(1, 4) ~= 'EGFT' then return nil, 'invalid EGFT header' end
  local version, flags = u16(data, 5), u16(data, 7)
  local level, x, y = i32(data, 9), i32(data, 13), i32(data, 17)
  local vertices, triangles = u32(data, 21), u32(data, 25)
  if version ~= 1 or flags ~= 0 then return nil, 'unsupported EGFT version or flags' end
  if not level or not x or not y or not vertices or not triangles then return nil, 'truncated EGFT header' end
  if level < -2 or level > 10 or vertices < 1 or vertices > 1000000
      or triangles < 1 or triangles > 2000000 then
    return nil, 'EGFT geometry counts or tile level are out of range'
  end
  if expected then
    if expected.level ~= nil and expected.level ~= level then return nil, 'EGFT level mismatch' end
    if expected.x ~= nil and expected.x ~= x then return nil, 'EGFT X coordinate mismatch' end
    if expected.y ~= nil and expected.y ~= y then return nil, 'EGFT Y coordinate mismatch' end
  end

  local at = 29
  local positions
  positions, at = copyArray(data, at, 'float', vertices * 3, 4)
  if not positions then return nil, 'truncated EGFT positions' end
  local normals
  normals, at = copyArray(data, at, 'float', vertices * 3, 4)
  if not normals then return nil, 'truncated EGFT normals' end
  local paletteUV
  paletteUV, at = copyArray(data, at, 'float', vertices * 2, 4)
  if not paletteUV then return nil, 'truncated EGFT palette UVs' end
  local planarUV
  planarUV, at = copyArray(data, at, 'float', vertices * 2, 4)
  if not planarUV then return nil, 'truncated EGFT planar UVs' end
  local indices
  indices, at = copyArray(data, at, 'uint32_t', triangles * 3, 4)
  if not indices then return nil, 'truncated EGFT triangle indices' end
  if at ~= #data + 1 then return nil, 'EGFT payload has trailing bytes' end

  if not finiteArray(positions, vertices * 3) or not finiteArray(normals, vertices * 3)
      or not finiteArray(paletteUV, vertices * 2) or not finiteArray(planarUV, vertices * 2) then
    return nil, 'EGFT contains non-finite vertex data'
  end
  for i = 0, triangles * 3 - 1 do
    if indices[i] >= vertices then return nil, 'EGFT triangle index exceeds vertex count' end
  end

  return {
    version = version, flags = flags, level = level, x = x, y = y,
    vertexCount = vertices, triangleCount = triangles,
    positions = positions, normals = normals,
    paletteUV = paletteUV, planarUV = planarUV, indices = indices,
  }
end

local function regionRoot(descriptor)
  if type(descriptor) ~= 'table' or type(descriptor.manifest) ~= 'string'
      or type(descriptor.id) ~= 'string'
      or not descriptor.id:match('^[a-z0-9][a-z0-9-]*('^(.*)/regions/[^/]+/manifest%.json$')
  if not root then return nil, 'region manifest path has an unsupported layout' end
  return root
end

function M.manifestPath(descriptor)
  local root, err = regionRoot(descriptor)
  if not root then return nil, err end
  return root .. '/far/v1/regions/' .. descriptor.id .. '/manifest.json'
end

function M.tilePath(descriptor, level, x, y)
  if type(level) ~= 'number' or level ~= math.floor(level) or level < -2 or level > 10
      or type(x) ~= 'number' or x ~= math.floor(x)
      or type(y) ~= 'number' or y ~= math.floor(y) then
    return nil, 'invalid EGFT tile key'
  end
  local root, err = regionRoot(descriptor)
  if not root then return nil, err end
  return root .. '/far/v1/regions/' .. descriptor.id .. '/tiles/'
    .. tostring(level) .. '/' .. tostring(x) .. '/' .. tostring(y) .. '.egft'
end

function M.readManifest(descriptor)
  local path, err = M.manifestPath(descriptor)
  if not path then return nil, err end
  local reader = rawget(_G, 'jsonReadFile')
  if type(reader) ~= 'function' then return nil, 'jsonReadFile is unavailable' end
  local ok, manifest = pcall(reader, path)
  if not ok or type(manifest) ~= 'table' then return nil, 'cannot read EGFT manifest: ' .. tostring(manifest) end
  if manifest.schema ~= 'earthng-far-quadtree-v1' or manifest.formatVersion ~= 1
      or type(manifest.tiles) ~= 'table' or manifest.tileCount ~= #manifest.tiles then
    return nil, 'unsupported or invalid EGFT manifest'
  end
  return manifest, path
end

function M.readTile(descriptor, level, x, y)
  local path, err = M.tilePath(descriptor, level, x, y)
  if not path then return nil, err end
  local fs = rawget(_G, 'FS')
  if fs and type(fs.fileExists) == 'function' then
    local ok, exists = pcall(function() return fs:fileExists(path) end)
    if not ok or not exists then return nil, 'EGFT tile is not mounted: ' .. path end
  end
  local file, openError = io.open(path, 'rb')
  if not file then return nil, tostring(openError) end
  local data = file:read('*a')
  file:close()
  local tile, parseError = M.parse(data, {level = level, x = x, y = y})
  if not tile then return nil, parseError end
  tile.path = path
  return tile
end

return M
) then
    return nil, 'region descriptor needs a safe id and manifest path'
  end
  local root = descriptor.manifest:match('^(.*)/regions/[^/]+/manifest%.json$')
  if not root then return nil, 'region manifest path has an unsupported layout' end
  return root
end

function M.manifestPath(descriptor)
  local root, err = regionRoot(descriptor)
  if not root then return nil, err end
  return root .. '/far/v1/regions/' .. descriptor.id .. '/manifest.json'
end

function M.tilePath(descriptor, level, x, y)
  if type(level) ~= 'number' or level ~= math.floor(level) or level < -2 or level > 10
      or type(x) ~= 'number' or x ~= math.floor(x)
      or type(y) ~= 'number' or y ~= math.floor(y) then
    return nil, 'invalid EGFT tile key'
  end
  local root, err = regionRoot(descriptor)
  if not root then return nil, err end
  return root .. '/far/v1/regions/' .. descriptor.id .. '/tiles/'
    .. tostring(level) .. '/' .. tostring(x) .. '/' .. tostring(y) .. '.egft'
end

function M.readManifest(descriptor)
  local path, err = M.manifestPath(descriptor)
  if not path then return nil, err end
  local reader = rawget(_G, 'jsonReadFile')
  if type(reader) ~= 'function' then return nil, 'jsonReadFile is unavailable' end
  local ok, manifest = pcall(reader, path)
  if not ok or type(manifest) ~= 'table' then return nil, 'cannot read EGFT manifest: ' .. tostring(manifest) end
  if manifest.schema ~= 'earthng-far-quadtree-v1' or manifest.formatVersion ~= 1
      or type(manifest.tiles) ~= 'table' or manifest.tileCount ~= #manifest.tiles then
    return nil, 'unsupported or invalid EGFT manifest'
  end
  return manifest, path
end

function M.readTile(descriptor, level, x, y)
  local path, err = M.tilePath(descriptor, level, x, y)
  if not path then return nil, err end
  local fs = rawget(_G, 'FS')
  if fs and type(fs.fileExists) == 'function' then
    local ok, exists = pcall(function() return fs:fileExists(path) end)
    if not ok or not exists then return nil, 'EGFT tile is not mounted: ' .. path end
  end
  local file, openError = io.open(path, 'rb')
  if not file then return nil, tostring(openError) end
  local data = file:read('*a')
  file:close()
  local tile, parseError = M.parse(data, {level = level, x = x, y = y})
  if not tile then return nil, parseError end
  tile.path = path
  return tile
end

return M
