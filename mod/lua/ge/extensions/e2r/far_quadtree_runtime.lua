-- Convert a decoded EGFT tile into the mesh record consumed by far.lua:createMesh.
-- Object placement and scheduling remain the caller's responsibility.
local M = {}

local function finite(v)
  return type(v) == 'number' and v == v and v ~= math.huge and v ~= -math.huge
end

local function point(x, y, z) return {x = x, y = y, z = z} end
local function corner(v, n, u) return {v = v, n = n, u = u} end
local function uv(u, v) return {u = u, v = v} end

function M.toMesh(tile, record, opts)
  opts = opts or {}
  if type(tile) ~= 'table' or type(record) ~= 'table' then
    return nil, 'decoded tile and manifest record are required'
  end
  local bounds = record.bounds
  if type(bounds) ~= 'table' or #bounds ~= 4 then
    return nil, 'manifest tile bounds are missing'
  end
  local x0, y0 = tonumber(bounds[1]), tonumber(bounds[2])
  local x1, y1 = tonumber(bounds[3]), tonumber(bounds[4])
  local zOrigin = tonumber(record.zOrigin)
  local sink = tonumber(opts.sink) or 0
  local anchorX = tonumber(opts.anchorX) or 0
  local anchorY = tonumber(opts.anchorY) or 0
  if not (finite(x0) and finite(y0) and finite(x1) and finite(y1)
      and x1 > x0 and y1 > y0 and finite(zOrigin) and finite(sink)
      and finite(anchorX) and finite(anchorY)) then
    return nil, 'manifest bounds, zOrigin, sink or projected grid anchor are invalid'
  end
  -- EGFT bounds live on the shared projected-world lattice. BeamNG meshes and
  -- the active far colour map use landing-region-local coordinates instead.
  local localOriginX, localOriginY = x0 - anchorX, y0 - anchorY
  local count, triangles = tonumber(tile.vertexCount), tonumber(tile.triangleCount)
  if not (count and triangles and count >= 1 and triangles >= 1
      and count == math.floor(count) and triangles == math.floor(triangles)) then
    return nil, 'decoded tile geometry counts are invalid'
  end
  local Point = opts.point or point
  local Corner = opts.corner or corner
  local UV = opts.uv or uv
  local uvMode = opts.uvMode or 'planar'
  if uvMode ~= 'planar' and uvMode ~= 'palette' then
    return nil, 'UV mode must be planar or palette'
  end
  local uvSource = uvMode == 'palette' and tile.paletteUV or tile.planarUV
  if not tile.positions or not tile.normals or not uvSource or not tile.indices then
    return nil, 'decoded tile is missing a geometry array'
  end

  local mesh = {verts = {}, normals = {}, uvs = {}, faces = {}, material = opts.material}
  for i = 0, count - 1 do
    local p, n, t = i * 3, i * 3, i * 2
    local x, y, z = tonumber(tile.positions[p]), tonumber(tile.positions[p + 1]), tonumber(tile.positions[p + 2])
    local nx, ny, nz = tonumber(tile.normals[n]), tonumber(tile.normals[n + 1]), tonumber(tile.normals[n + 2])
    local u, v = tonumber(uvSource[t]), tonumber(uvSource[t + 1])
    local regionX, regionY = localOriginX + x, localOriginY + y
    if type(opts.uvAt) == 'function' then
      local ok, mappedU, mappedV = pcall(opts.uvAt, regionX, regionY)
      if not ok then return nil, 'region colour UV transform failed: ' .. tostring(mappedU) end
      u, v = tonumber(mappedU), tonumber(mappedV)
    end
    if not (finite(x) and finite(y) and finite(z) and finite(nx) and finite(ny)
        and finite(nz) and finite(u) and finite(v)) then
      return nil, 'decoded tile contains non-finite vertex attributes'
    end
    -- Keep vertex XY tile-local to preserve float precision at large projected offsets.
    mesh.verts[i + 1] = Point(x, y, zOrigin + z - sink)
    mesh.normals[i + 1] = Point(nx, ny, nz)
    mesh.uvs[i + 1] = UV(u, v)
  end

  for i = 0, triangles - 1 do
    local k = i * 3
    local a, b, c = tonumber(tile.indices[k]), tonumber(tile.indices[k + 1]), tonumber(tile.indices[k + 2])
    if not (a and b and c and a >= 0 and b >= 0 and c >= 0
        and a < count and b < count and c < count) then
      return nil, 'decoded tile contains an out-of-range triangle index'
    end
    mesh.faces[k + 1] = Corner(a, a, a)
    mesh.faces[k + 2] = Corner(b, b, b)
    mesh.faces[k + 3] = Corner(c, c, c)
  end
  return {
    mesh = mesh,
    position = {localOriginX, localOriginY, 0},
    vertexCount = count,
    triangleCount = triangles,
    bounds = {x0, y0, x1, y1},
    zOrigin = zOrigin,
    sink = sink,
    uvMode = uvMode,
  }
end

return M
