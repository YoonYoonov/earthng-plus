-- Worker-safe EGFT preparation. Produces a compact EGM1 payload containing
-- validated, tile-local geometry with vertical offset and colour UVs already applied.
local M = {}
local okFfi, ffi = pcall(require, 'ffi')
if not okFfi then ffi = nil end

local function finite(n)
  return type(n) == 'number' and n == n and n ~= math.huge and n ~= -math.huge
end
local function u16(n) return string.char(n % 256, math.floor(n / 256) % 256) end
local function u32(n)
  n = n % 4294967296
  return string.char(n % 256, math.floor(n / 256) % 256,
    math.floor(n / 65536) % 256, math.floor(n / 16777216) % 256)
end
local function i32(n) return u32(n < 0 and n + 4294967296 or n) end
local function get16(s, p)
  local a, b = s:byte(p, p + 1)
  if not b then return nil end
  return a + b * 256
end
local function get32(s, p)
  local a, b, c, d = s:byte(p, p + 3)
  if not d then return nil end
  return a + b * 256 + c * 65536 + d * 16777216
end
local function signed32(n) return n >= 2147483648 and n - 4294967296 or n end
local function chunks(data, size)
  local out = {}
  for at = 1, #data, size do out[#out + 1] = data:sub(at, at + size - 1) end
  return out
end

function M.encode(tile, record, opts)
  opts = opts or {}
  if not ffi then return nil, 'LuaJIT FFI is unavailable' end
  if type(tile) ~= 'table' or type(record) ~= 'table' or type(record.bounds) ~= 'table' then
    return nil, 'tile and manifest record are required'
  end
  local vertices, triangles = tonumber(tile.vertexCount), tonumber(tile.triangleCount)
  local bounds, zOrigin = record.bounds, tonumber(record.zOrigin)
  local sink, level, x, y = tonumber(opts.sink) or 0, tonumber(tile.level), tonumber(tile.x), tonumber(tile.y)
  if not vertices or not triangles or vertices < 1 or vertices > 1000000
      or triangles < 1 or triangles > 2000000
      or vertices ~= math.floor(vertices) or triangles ~= math.floor(triangles)
      or not finite(zOrigin) or not finite(sink) or not level or not x or not y
      or level ~= math.floor(level) or x ~= math.floor(x) or y ~= math.floor(y)
      or level < -2 or level > 10 then return nil, 'invalid geometry metadata' end
  local x0, y0, x1, y1 = tonumber(bounds[1]), tonumber(bounds[2]), tonumber(bounds[3]), tonumber(bounds[4])
  if not (finite(x0) and finite(y0) and finite(x1) and finite(y1)) or x1 <= x0 or y1 <= y0 then
    return nil, 'invalid tile bounds'
  end
  local sourceUV = opts.uvMode == 'palette' and tile.paletteUV or tile.planarUV
  if not tile.positions or not tile.normals or not sourceUV or not tile.indices then
    return nil, 'EGFT payload is missing geometry arrays'
  end
  local transform = opts.uvTransform
  if transform then
    if type(transform) ~= 'table' then return nil, 'invalid UV transform' end
    for _, key in ipairs({'u0', 'v0', 'ux', 'vx', 'uy', 'vy'}) do
      if not finite(tonumber(transform[key])) then return nil, 'UV transform contains a non-finite coefficient' end
    end
  end
  local positions = ffi.new('float[?]', vertices * 3)
  local normals = ffi.new('float[?]', vertices * 3)
  local uvs = ffi.new('float[?]', vertices * 2)
  local indices = ffi.new('uint32_t[?]', triangles * 3)
  for i = 0, vertices - 1 do
    local p, t = i * 3, i * 2
    local px, py, pz = tonumber(tile.positions[p]), tonumber(tile.positions[p + 1]), tonumber(tile.positions[p + 2])
    local nx, ny, nz = tonumber(tile.normals[p]), tonumber(tile.normals[p + 1]), tonumber(tile.normals[p + 2])
    local u, v = tonumber(sourceUV[t]), tonumber(sourceUV[t + 1])
    if not (finite(px) and finite(py) and finite(pz) and finite(nx) and finite(ny)
        and finite(nz) and finite(u) and finite(v)) then return nil, 'non-finite EGFT vertex' end
    if transform then
      local wx, wy = x0 + px, y0 + py
      u = transform.u0 + transform.ux * wx + transform.uy * wy
      v = transform.v0 + transform.vx * wx + transform.vy * wy
    end
    local preparedZ = zOrigin + pz - sink
    if not (finite(u) and finite(v) and finite(preparedZ)) then return nil, 'non-finite prepared vertex' end
    positions[p], positions[p + 1], positions[p + 2] = px, py, preparedZ
    normals[p], normals[p + 1], normals[p + 2] = nx, ny, nz
    uvs[t], uvs[t + 1] = u, v
    if opts.pause and i > 0 and i % 8192 == 0 then opts.pause() end
  end
  for i = 0, triangles * 3 - 1 do
    local index = tonumber(tile.indices[i])
    if not index or index < 0 or index >= vertices or index ~= math.floor(index) then
      return nil, 'invalid prepared triangle index'
    end
    indices[i] = index
    if opts.pause and i > 0 and i % 24576 == 0 then opts.pause() end
  end
  local header = 'EGM1' .. u16(1) .. u16(0) .. i32(level) .. i32(x) .. i32(y)
    .. u32(vertices) .. u32(triangles)
  -- Emit bounded pieces directly from the FFI arrays. Do not concatenate the
  -- complete mesh into a second multi-megabyte Lua string before staging it.
  local out, total = {header}, #header
  local function appendArray(array, count, bytesPer, partBytes)
    local per = math.max(1, math.floor(partBytes / bytesPer))
    for first = 0, count - 1, per do
      local n = math.min(per, count - first)
      local piece = ffi.string(array + first, n * bytesPer)
      out[#out + 1], total = piece, total + #piece
      if opts.pause and first > 0 then opts.pause() end
    end
  end
  appendArray(positions, vertices * 3, 4, 61440)
  appendArray(normals, vertices * 3, 4, 61440)
  appendArray(uvs, vertices * 2, 4, 61440)
  appendArray(indices, triangles * 3, 4, 61440)
  return out, total
end

local function parseHeader(data, expected)
  if type(data) ~= 'string' or #data ~= 28 or data:sub(1, 4) ~= 'EGM1' or not ffi then
    return nil, 'invalid EGM1 header or unavailable LuaJIT FFI'
  end
  local version, flags = get16(data, 5), get16(data, 7)
  local level, x, y = signed32(get32(data, 9) or 0), signed32(get32(data, 13) or 0), signed32(get32(data, 17) or 0)
  local vertices, triangles = get32(data, 21), get32(data, 25)
  if version ~= 1 or flags ~= 0 or not vertices or not triangles
      or vertices < 1 or vertices > 1000000 or triangles < 1 or triangles > 2000000 then
    return nil, 'unsupported EGM1 header or geometry counts'
  end
  if expected and ((expected.level ~= nil and expected.level ~= level)
      or (expected.x ~= nil and expected.x ~= x) or (expected.y ~= nil and expected.y ~= y)) then
    return nil, 'EGM1 tile identity mismatch'
  end
  return {version = version, level = level, x = x, y = y,
    vertexCount = vertices, triangleCount = triangles}
end

local function validateArrays(tile)
  local vertices, triangles = tile.vertexCount, tile.triangleCount
  for i = 0, vertices * 3 - 1 do
    if tile.positions[i] ~= tile.positions[i] or tile.normals[i] ~= tile.normals[i]
        or math.abs(tile.positions[i]) == math.huge or math.abs(tile.normals[i]) == math.huge then
      return nil, 'EGM1 contains non-finite vertex data'
    end
  end
  for i = 0, vertices * 2 - 1 do
    if tile.uvs[i] ~= tile.uvs[i] or math.abs(tile.uvs[i]) == math.huge then
      return nil, 'EGM1 contains non-finite UV data'
    end
  end
  for i = 0, triangles * 3 - 1 do
    if tile.indices[i] >= vertices then return nil, 'EGM1 index exceeds vertex count' end
  end
  tile.prepared = true
  return tile
end

function M.parse(data, expected)
  if type(data) ~= 'string' or #data < 28 or not ffi then
    return nil, 'prepared payload or LuaJIT FFI is unavailable'
  end
  local tile, err = parseHeader(data:sub(1, 28), expected)
  if not tile then return nil, err end
  local vertices, triangles = tile.vertexCount, tile.triangleCount
  local expectedBytes = 28 + vertices * 32 + triangles * 12
  if #data ~= expectedBytes then return nil, 'EGM1 payload size mismatch' end
  local at = 29
  local function array(ctype, count, bytes)
    local out = ffi.new(ctype .. '[?]', count)
    ffi.copy(out, data:sub(at, at + bytes - 1), bytes)
    at = at + bytes
    return out
  end
  tile.positions = array('float', vertices * 3, vertices * 12)
  tile.normals = array('float', vertices * 3, vertices * 12)
  tile.uvs = array('float', vertices * 2, vertices * 8)
  tile.indices = array('uint32_t', triangles * 3, triangles * 12)
  return validateArrays(tile)
end

-- Parse a staged file without ever materializing the whole EGM1 payload as a Lua
-- string. Each read is bounded and copied straight into its final FFI allocation.
function M.parseFile(file, expected, pause)
  if not file or type(file.read) ~= 'function' or not ffi then
    return nil, 'prepared file or LuaJIT FFI is unavailable'
  end
  local header = file:read(28)
  if type(header) ~= 'string' or #header ~= 28 then return nil, 'truncated EGM1 header' end
  local tile, err = parseHeader(header, expected)
  if not tile then return nil, err end
  local vertices, triangles = tile.vertexCount, tile.triangleCount
  local function readArray(ctype, count, bytes)
    local out = ffi.new(ctype .. '[?]', count)
    local byteOffset, chunkSize = 0, 61440
    while byteOffset < bytes do
      local amount = math.min(chunkSize, bytes - byteOffset)
      local chunk = file:read(amount)
      if type(chunk) ~= 'string' or #chunk ~= amount then
        return nil, 'truncated EGM1 array at byte ' .. tostring(byteOffset)
      end
      ffi.copy(out + (byteOffset / ffi.sizeof(ctype)), chunk, amount)
      byteOffset = byteOffset + amount
      if pause then pause() end
    end
    return out
  end
  tile.positions, err = readArray('float', vertices * 3, vertices * 12)
  if not tile.positions then return nil, err end
  tile.normals, err = readArray('float', vertices * 3, vertices * 12)
  if not tile.normals then return nil, err end
  tile.uvs, err = readArray('float', vertices * 2, vertices * 8)
  if not tile.uvs then return nil, err end
  tile.indices, err = readArray('uint32_t', triangles * 3, triangles * 12)
  if not tile.indices then return nil, err end
  local extra = file:read(1)
  if extra and #extra > 0 then return nil, 'EGM1 payload has trailing bytes' end
  return validateArrays(tile)
end

return M
