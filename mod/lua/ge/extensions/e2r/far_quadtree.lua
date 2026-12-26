-- EarthNG Plus dynamic far-terrain quadtree selector.
--
-- Algorithm adapted from TecnaGamer/BeamNG.Earth, server/farfield.py
-- at 8c09ea1d64a49fd1f9ee9e0eda95ba7edce76d9b.
-- Copyright (c) 2026 TecnaGamer. MIT License; see
-- third_party/beamng-earth/LICENSE.
--
-- This selector provides deterministic tile selection, distance LOD, hysteresis and optional
-- line-of-sight horizon culling. It is connected to the offline EGFT reader and the hidden
-- ProceduralMesh prewarm owner; e2r/far.lua remains the visible production renderer until
-- multi-level coverage, seams and the visible hand-off are validated.

local M = {}

local floor, sqrt, max, min, abs = math.floor, math.sqrt, math.max, math.min, math.abs
local huge = math.huge

M.BASE = 256
M.MAX_LEVEL = 9
M.RADIUS = 80000
M.HYSTERESIS = 0.25
M.R_EARTH = 6371000
M.REFRACTION_K = 0.13
M.R_REFRACTED = M.R_EARTH / (1 - M.REFRACTION_K)
M.HORIZON_MIN = 80000
M.HORIZON_MAX = 2600000
M.HORIZON_MAX_LEVEL = 10

local K = { [1] = 3.0, [2] = 3.0, [3] = 2.5 }
local NEAR_RADII = { [-2] = 150.0, [-1] = 400.0 }

function M.tileSize(level)
  return M.BASE * 2 ^ level
end

function M.horizonDistance(height, radius)
  height = tonumber(height) or 0
  if height ~= height or height == huge then return huge end
  return sqrt(2 * (tonumber(radius) or M.R_REFRACTED) * max(0, height))
end

function M.horizonRadius(eyeHeight, highestTerrain, minimum, maximum)
  local r = M.horizonDistance(eyeHeight) + M.horizonDistance(highestTerrain)
  return min(tonumber(maximum) or M.HORIZON_MAX,
    max(tonumber(minimum) or M.HORIZON_MIN, r))
end

function M.switchDistance(level, minLevel, radii)
  minLevel = minLevel == nil and -2 or minLevel
  if level <= minLevel then return 0 end
  local distance = 0
  if level >= 1 then distance = (K[min(level, 3)] or 2.5) * M.tileSize(level) end
  radii = radii or NEAR_RADII
  for fineLevel, radius in pairs(radii) do
    if fineLevel >= minLevel and fineLevel < level then
      distance = max(distance, radius)
    end
  end
  return distance
end

local function intersectsSquare(x0, y0, x1, y1, cx, cy, radius)
  return x1 >= cx - radius and x0 <= cx + radius
     and y1 >= cy - radius and y0 <= cy + radius
end

local function tileDistance(x0, y0, x1, y1, cx, cy)
  return sqrt(max(x0 - cx, 0, cx - x1)^2 + max(y0 - cy, 0, cy - y1)^2)
end

local function nodeKey(level, i, j)
  return tostring(level) .. "_" .. tostring(i) .. "_" .. tostring(j)
end

-- opts:
--   radius, max_level, min_level, hysteresis
--   previous_refined: { ["L_i_j"] = true } from the previous selection
--   near_radii: optional level -> distance table
--   horizon: { eye_height, zmax(level, i, j), minimum, maximum }
--
-- Returns selected tiles and the refined-node set. Tile keys and ordering are deterministic.
function M.select(cx, cy, opts)
  opts = opts or {}
  cx, cy = tonumber(cx), tonumber(cy)
  assert(cx and cy and cx == cx and cy == cy, "finite camera XY required")
  local horizon = opts.horizon
  local radius = tonumber(opts.radius) or (type(horizon) == "table" and tonumber(horizon.radius)) or M.RADIUS
  local maxLevel = tonumber(opts.max_level) or (type(horizon) == "table" and M.HORIZON_MAX_LEVEL) or M.MAX_LEVEL
  local minLevel = tonumber(opts.min_level)
  if minLevel == nil then minLevel = -2 end
  local hysteresis = tonumber(opts.hysteresis)
  if hysteresis == nil then hysteresis = M.HYSTERESIS end
  assert(radius > 0 and radius < huge, "radius must be positive and finite")
  assert(maxLevel >= minLevel and maxLevel <= 30, "invalid LOD levels")
  assert(hysteresis >= 0 and hysteresis < 10, "invalid hysteresis")

  local previous = opts.previous_refined or {}
  local radii = opts.near_radii or NEAR_RADII
  local selected, refined = {}, {}

  local function horizonCulls(level, i, j, distance)
    if type(horizon) ~= "table" or distance <= (tonumber(horizon.minimum) or M.HORIZON_MIN) then
      return false
    end
    if type(horizon.zmax) ~= "function" then return false end
    local ok, top = pcall(horizon.zmax, level, i, j)
    top = ok and tonumber(top) or nil
    if not top or top ~= top or top == huge then return false end
    local eye = tonumber(horizon.eye_height) or 0
    local reach = M.horizonDistance(eye) + M.horizonDistance(top)
    local cap = tonumber(horizon.maximum) or M.HORIZON_MAX
    return distance > min(cap, reach)
  end

  local function visit(level, i, j)
    local size = M.tileSize(level)
    local x0, y0 = i * size, j * size
    local x1, y1 = x0 + size, y0 + size
    if not intersectsSquare(x0, y0, x1, y1, cx, cy, radius) then return end

    local distance = tileDistance(x0, y0, x1, y1, cx, cy)
    -- Horizon mode selects a disc; ordinary mode keeps the reference's square radius.
    if type(horizon) == "table" and distance > radius then return end
    if horizonCulls(level, i, j, distance) then return end

    local key = nodeKey(level, i, j)
    local threshold = M.switchDistance(level, minLevel, radii)
    if previous[key] then threshold = threshold * (1 + hysteresis) end

    local hasTile = type(opts.has_tile) ~= "function"
      or opts.has_tile(level, i, j) == true
    local hasDescendants = false
    if not hasTile and type(opts.has_coverage) == "function" then
      local ok, covered = pcall(opts.has_coverage, level, i, j)
      hasDescendants = ok and covered == true
      -- A missing node with no indexed descendants lies outside this regional pack.
      if not hasDescendants then return end
    end

    local canRefine = level > minLevel and distance < threshold
    -- If the parent is absent but indexed descendants exist, descend through sparse
    -- regional coverage. Missing quadrants are omitted because they are outside the pack.
    if not hasTile and hasDescendants then canRefine = level > minLevel end
    -- When a parent exists, only replace it with a complete four-child set.
    if canRefine and hasTile and type(opts.has_tile) == "function" then
      local child, ci, cj = level - 1, i * 2, j * 2
      local ok = true
      for dy = 0, 1 do
        for dx = 0, 1 do
          local present, available = pcall(opts.has_tile, child, ci + dx, cj + dy)
          if not present or not available then ok = false end
        end
      end
      canRefine = ok
    end

    if canRefine then
      refined[key] = true
      local child = level - 1
      local ci, cj = i * 2, j * 2
      visit(child, ci, cj)
      visit(child, ci + 1, cj)
      visit(child, ci, cj + 1)
      visit(child, ci + 1, cj + 1)
    elseif hasTile then
      selected[#selected + 1] = {
        level = level, i = i, j = j, key = key,
        x0 = x0, y0 = y0, x1 = x1, y1 = y1,
        distance = distance, size = size
      }
    end
  end

  local rootSize = M.tileSize(maxLevel)
  local i0, i1 = floor((cx - radius) / rootSize), floor((cx + radius) / rootSize)
  local j0, j1 = floor((cy - radius) / rootSize), floor((cy + radius) / rootSize)
  for j = j0, j1 do
    for i = i0, i1 do visit(maxLevel, i, j) end
  end

  table.sort(selected, function(a, b)
    if a.level ~= b.level then return a.level < b.level end
    if a.j ~= b.j then return a.j < b.j end
    return a.i < b.i
  end)
  return selected, refined
end

function M.validateCoverage(tiles, cx, cy, radius, samples)
  -- Diagnostic helper used by tests and the development console, not called every frame.
  samples = samples or 9
  for y = 0, samples - 1 do
    for x = 0, samples - 1 do
      local px = cx - radius + (2 * radius) * (x + 0.5) / samples
      local py = cy - radius + (2 * radius) * (y + 0.5) / samples
      local count = 0
      for _, tile in ipairs(tiles) do
        if px >= tile.x0 and px < tile.x1 and py >= tile.y0 and py < tile.y1 then
          count = count + 1
        end
      end
      if count ~= 1 then return false, px, py, count end
    end
  end
  return true
end

return M
