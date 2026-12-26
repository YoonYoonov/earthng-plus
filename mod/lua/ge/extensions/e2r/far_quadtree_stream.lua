-- Manifest index and bounded streaming plan for the offline EGFT far tiles.
-- The exporter writes the requested finest LOD and available coarser parents through L9.
local M = {}
local selector = require('ge.extensions.e2r.far_quadtree')
local reader = require('ge.extensions.e2r.far_tile_pack')

local function finite(v)
  return type(v) == 'number' and v == v and v ~= math.huge and v ~= -math.huge
end

local function key(level, x, y)
  return tostring(level) .. '_' .. tostring(x) .. '_' .. tostring(y)
end

function M.buildIndex(descriptor, manifest)
  if type(descriptor) ~= 'table' or type(descriptor.id) ~= 'string'
      or type(descriptor.manifest) ~= 'string' then
    return nil, 'region descriptor is incomplete'
  end
  local far = descriptor.farQuadtree
  if type(far) ~= 'table' or far.schema ~= 'earthng-far-quadtree-v1' then
    return nil, 'region has no supported NextGen far descriptor'
  end
  local levels, levelSet = {}, {}
  if type(far.levels) == 'table' then
    for _, raw in ipairs(far.levels) do
      local level = tonumber(raw)
      if not (level and level == math.floor(level) and level >= 0 and level <= 9)
          or levelSet[level] then
        return nil, 'NextGen far LOD level list is invalid'
      end
      levels[#levels + 1], levelSet[level] = level, true
    end
    table.sort(levels)
  else
    local level = tonumber(far.level)
    if level and level == math.floor(level) and level >= 0 and level <= 9 then
      levels[1], levelSet[level] = level, true
    end
  end
  local anchor = far.gridAnchor
  if #levels < 1 or type(anchor) ~= 'table'
      or not (finite(tonumber(anchor[1])) and finite(tonumber(anchor[2]))) then
    return nil, 'NextGen far levels or projected grid anchor are invalid'
  end
  local minLevel, maxLevel = levels[1], levels[#levels]
  if far.level ~= nil and tonumber(far.level) ~= minLevel then
    return nil, 'NextGen far compatibility level does not match its finest level'
  end
  if far.minLevel ~= nil and tonumber(far.minLevel) ~= minLevel
      or far.maxLevel ~= nil and tonumber(far.maxLevel) ~= maxLevel then
    return nil, 'NextGen far level range does not match its level list'
  end
  if type(manifest) ~= 'table' or manifest.schema ~= far.schema
      or manifest.formatVersion ~= 1 or type(manifest.tiles) ~= 'table'
      or manifest.tileCount ~= #manifest.tiles or #manifest.tiles < 1 then
    return nil, 'NextGen far tile manifest is invalid'
  end
  if type(manifest.levels) == 'table' then
    if #manifest.levels ~= #levels then return nil, 'EGFT manifest LOD levels do not match region descriptor' end
    for i, level in ipairs(levels) do
      if tonumber(manifest.levels[i]) ~= level then
        return nil, 'EGFT manifest LOD levels do not match region descriptor'
      end
    end
    if manifest.minLevel ~= nil and tonumber(manifest.minLevel) ~= minLevel
        or manifest.maxLevel ~= nil and tonumber(manifest.maxLevel) ~= maxLevel then
      return nil, 'EGFT manifest LOD range does not match region descriptor'
    end
  end

  local index = {level = minLevel, minLevel = minLevel, maxLevel = maxLevel, levels = levels,
    levelSet = levelSet, anchor = {tonumber(anchor[1]), tonumber(anchor[2])},
    tiles = {}, coverage = {}, count = #manifest.tiles, descriptor = descriptor}
  for _, record in ipairs(manifest.tiles) do
    if type(record) ~= 'table' or not levelSet[record.level]
        or type(record.x) ~= 'number' or record.x ~= math.floor(record.x)
        or type(record.y) ~= 'number' or record.y ~= math.floor(record.y) then
      return nil, 'far manifest contains a tile with an unexpected key or LOD'
    end
    local tileKey = key(record.level, record.x, record.y)
    if index.tiles[tileKey] then return nil, 'far manifest contains duplicate tile keys' end
    local bounds = record.bounds
    if type(bounds) ~= 'table' or #bounds ~= 4
        or not (finite(tonumber(bounds[1])) and finite(tonumber(bounds[2]))
          and finite(tonumber(bounds[3])) and finite(tonumber(bounds[4]))
          and bounds[3] > bounds[1] and bounds[4] > bounds[2])
        or not finite(tonumber(record.zOrigin)) then
      return nil, 'far manifest contains invalid tile bounds or vertical origin'
    end
    local expectedPath, pathError = reader.tilePath(descriptor, record.level, record.x, record.y)
    if not expectedPath then return nil, pathError end
    if record.path ~= expectedPath:gsub('^/', '') then return nil, 'far tile path does not match its region namespace' end
    index.tiles[tileKey] = record
    -- Mark every ancestor containing this record. This lets the selector descend
    -- through sparse region-edge coverage when a coarse parent tile was not exported.
    for parentLevel = record.level + 1, maxLevel do
      local divisor = 2 ^ (parentLevel - record.level)
      index.coverage[key(parentLevel, math.floor(record.x / divisor),
        math.floor(record.y / divisor))] = true
    end
  end
  return index
end

-- cameraX/Y are region-local projected metres. gridAnchor maps them to the shared
-- projected-world tile lattice used by the offline exporter.
function M.selectAvailable(index, cameraX, cameraY, opts)
  opts = opts or {}
  if type(index) ~= 'table' or type(index.tiles) ~= 'table' then
    return nil, 'a validated far tile index is required'
  end
  cameraX, cameraY = tonumber(cameraX), tonumber(cameraY)
  if not (finite(cameraX) and finite(cameraY)) then return nil, 'finite camera XY is required' end
  local radius = tonumber(opts.radius) or 80000
  if not finite(radius) or radius <= 0 then return nil, 'selection radius must be positive and finite' end
  local worldX, worldY = cameraX + index.anchor[1], cameraY + index.anchor[2]
  local candidates = selector.select(worldX, worldY, {
    radius = radius, min_level = index.minLevel, max_level = index.maxLevel,
    hysteresis = 0,
    has_tile = function(level, x, y)
      return index.tiles[key(level, x, y)] ~= nil
    end,
    has_coverage = function(level, x, y)
      return index.coverage[key(level, x, y)] == true
    end,
  })
  local available = {}
  for _, tile in ipairs(candidates) do
    local record = index.tiles[tile.key]
    if record then
      tile.record = record
      available[#available + 1] = tile
    end
  end
  -- Branches with no indexed tile or descendant are outside this regional pack,
  -- not failed runtime asset requests.
  return available, {missing = 0, candidateCount = #candidates,
    availableCount = #available, worldX = worldX, worldY = worldY}
end

-- cache and pending are key->true maps. The returned arrays are proposals only;
-- the caller commits cache mutations after the engine confirms object creation/removal.
function M.planQueue(selected, cache, pending, budgets)
  cache, pending, budgets = cache or {}, pending or {}, budgets or {}
  local createBudget = math.max(0, math.floor(tonumber(budgets.create) or 2))
  local removeBudget = math.max(0, math.floor(tonumber(budgets.remove) or 2))
  local desired, create, remove = {}, {}, {}
  for _, tile in ipairs(selected or {}) do
    desired[tile.key] = true
    if not cache[tile.key] and not pending[tile.key] then
      create[#create + 1] = tile
    end
  end
  table.sort(create, function(a, b)
    if a.distance ~= b.distance then return a.distance < b.distance end
    return a.key < b.key
  end)
  for tileKey in pairs(cache) do
    if not desired[tileKey] then remove[#remove + 1] = tileKey end
  end
  table.sort(remove)
  local createNow, removeNow = {}, {}
  for i = 1, math.min(createBudget, #create) do createNow[i] = create[i] end
  for i = 1, math.min(removeBudget, #remove) do removeNow[i] = remove[i] end
  return {desired = desired, create = createNow, remove = removeNow,
    queuedCreate = math.max(0, #create - #createNow),
    queuedRemove = math.max(0, #remove - #removeNow)}
end

M.key = key
return M
