-- Standalone local far-tile mesh builder.
-- Geometry follows BeamNG.Earth farfield.py's fixed-grid surface contract:
-- alternating TerrainBlock split45 diagonals, measured half-step error and edge skirts.
-- The output intentionally matches e2r/far.lua's createMesh record layout.
local M = {}

local floor, sqrt, max, abs = math.floor, math.sqrt, math.max, math.abs
local function point(x, y, z) return {x = x, y = y, z = z} end
local function corner(v, n, u) return {v = v, n = n, u = u} end
local function uv(u, v) return {u = u, v = v} end

local function finite(v)
  return type(v) == 'number' and v == v and v > -1e30 and v < 1e30
end

local function sample(fn, x, y, fallback)
  local z = fn(x, y)
  if not finite(z) then return fallback end
  return z
end

local function surfaceAt(grid, cells, gx, gy)
  local i, j = math.min(floor(gx), cells - 1), math.min(floor(gy), cells - 1)
  local fx, fy = gx - i, gy - j
  local function h(x, y) return grid[y * (cells + 1) + x + 1] end
  local sw, se = h(i, j), h(i + 1, j)
  local nw, ne = h(i, j + 1), h(i + 1, j + 1)
  if (i + j) % 2 == 0 then
    if fy <= fx then return sw * (1 - fx) + se * (fx - fy) + ne * fy end
    return sw * (1 - fy) + ne * fx + nw * (fy - fx)
  end
  if fx + fy >= 1 then return sw * (1 - fx) + se * (fx + fy - 1) + nw * (1 - fy) end
  return se * fx + ne * fy + nw * (1 - fx - fy)
end

local function emitTriangle(faces, a, b, c)
  local n = #faces
  faces[n + 1], faces[n + 2], faces[n + 3] = a, b, c
end

local function normalAt(height, x, y, step)
  local l = sample(height, x - step, y)
  local r = sample(height, x + step, y)
  local d = sample(height, x, y - step)
  local u = sample(height, x, y + step)
  if not (l and r and d and u) then return 0, 0, 1 end
  local dx, dy = (r - l) / (2 * step), (u - d) / (2 * step)
  local nx, ny, nz = -dx, -dy, 1
  local inv = 1 / sqrt(nx * nx + ny * ny + nz * nz)
  return nx * inv, ny * inv, nz * inv
end

-- opts: x0/y0/size/cells, sampleHeight(x,y), optional sampleReference(x,y),
-- optional sampleUV(x,y,z,nx,ny,nz), material, skirtDepth, constructors.
function M.build(opts)
  assert(type(opts) == 'table', 'options required')
  local x0, y0, size = opts.x0, opts.y0, opts.size
  local cells = opts.cells or 32
  assert(finite(x0) and finite(y0) and finite(size) and size > 0, 'invalid tile bounds')
  assert(cells >= 2 and cells == floor(cells) and cells <= 256, 'cells must be an integer in [2,256]')
  assert(type(opts.sampleHeight) == 'function', 'sampleHeight callback required')

  local height, reference = opts.sampleHeight, opts.sampleReference
  local spacing = size / cells
  local Point, Corner, UV = opts.point or point, opts.corner or corner, opts.uv or uv
  local mesh = {verts = {}, normals = {}, uvs = {}, faces = {}, material = opts.material}
  local grid, refs = {}, {}
  local minZ, maxZ, errorMax = math.huge, -math.huge, 0
  local function at(i, j) return j * (cells + 1) + i + 1 end

  -- Surface vertices and a 2x finer reference grid give a real vertical LOD error.
  for j = 0, cells do
    local y = y0 + j * spacing
    for i = 0, cells do
      local x = x0 + i * spacing
      local z = sample(height, x, y)
      assert(z ~= nil, 'height sampler returned a missing/non-finite tile vertex')
      grid[at(i, j)] = z
      minZ, maxZ = math.min(minZ, z), math.max(maxZ, z)
      local nx, ny, nz = normalAt(height, x, y, spacing * .5)
      local u, v = 0, 0
      if opts.sampleUV then u, v = opts.sampleUV(x, y, z, nx, ny, nz) end
      local k = #mesh.verts
      mesh.verts[k + 1] = Point(x, y, z)
      mesh.normals[k + 1] = Point(nx, ny, nz)
      mesh.uvs[k + 1] = UV(u or 0, v or 0)
      refs[at(i, j)] = Corner(k, k, k)
    end
  end

  if reference then
    -- Compare the actual triangulated tile against a 2x finer reference lattice,
    -- not against the nearest vertex. This is the vertical geometric LOD error.
    for j = 0, 2 * cells do
      for i = 0, 2 * cells do
        local x, y = x0 + i * spacing * .5, y0 + j * spacing * .5
        local rz = sample(reference, x, y)
        if rz ~= nil then
          local represented = surfaceAt(grid, cells, i * .5, j * .5)
          errorMax = max(errorMax, abs(rz - represented))
        end
      end
    end
  end

  -- Match the upstream TerrainBlock split45 pattern: SW-NE on even cells,
  -- SE-NW on odd cells. All faces are counter-clockwise from +Z.
  for j = 0, cells - 1 do
    for i = 0, cells - 1 do
      local sw, se = refs[at(i, j)], refs[at(i + 1, j)]
      local nw, ne = refs[at(i, j + 1)], refs[at(i + 1, j + 1)]
      if (i + j) % 2 == 0 then
        emitTriangle(mesh.faces, sw, se, ne)
        emitTriangle(mesh.faces, sw, ne, nw)
      else
        emitTriangle(mesh.faces, sw, se, nw)
        emitTriangle(mesh.faces, se, ne, nw)
      end
    end
  end

  -- Skirts are explicit side walls. Their depth is at least the source error,
  -- preventing cracks where a coarse tile borders a finer neighbour.
  local skirt = max(opts.skirtDepth or 0, errorMax, opts.minimumSkirt or 8)
  local function addSkirt(i0, j0, i1, j1, nx, ny)
    local a, b = at(i0, j0), at(i1, j1)
    local pa, pb = mesh.verts[a], mesh.verts[b]
    local base = #mesh.verts
    mesh.verts[base + 1] = Point(pa.x, pa.y, pa.z - skirt)
    mesh.verts[base + 2] = Point(pb.x, pb.y, pb.z - skirt)
    mesh.normals[base + 1], mesh.normals[base + 2] = Point(nx, ny, 0), Point(nx, ny, 0)
    mesh.uvs[base + 1], mesh.uvs[base + 2] = UV(0, 0), UV(0, 0)
    local ca, cb = Corner(a - 1, a - 1, a - 1), Corner(b - 1, b - 1, b - 1)
    local cc, cd = Corner(base, base, base), Corner(base + 1, base + 1, base + 1)
    emitTriangle(mesh.faces, ca, cc, cb)
    emitTriangle(mesh.faces, cb, cc, cd)
  end
  for i = 0, cells - 1 do
    addSkirt(i, 0, i + 1, 0, 0, -1)
    addSkirt(i + 1, cells, i, cells, 0, 1)
  end
  for j = 0, cells - 1 do
    addSkirt(cells, j, cells, j + 1, 1, 0)
    addSkirt(0, j + 1, 0, j, -1, 0)
  end

  return {
    mesh = mesh, grid = grid, cells = cells, size = size, spacing = spacing,
    error = errorMax, skirt = skirt, minHeight = minZ, maxHeight = maxZ,
    vertexCount = #mesh.verts, triangleCount = #mesh.faces / 3,
  }
end

return M
