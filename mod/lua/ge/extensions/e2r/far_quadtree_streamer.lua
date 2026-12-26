-- Experimental EGFT tile streamer. The active far.lua renderer is not replaced.
-- This owner performs synchronous bounded IO/object work; callers invoke update once per frame.
local M = {}

local function clockMs()
  return os.clock() * 1000
end

local function recordPhase(stats, name, elapsed)
  local totalKey, maxKey, callsKey = name .. 'TotalMs', name .. 'MaxMs', name .. 'Calls'
  stats[name .. 'Ms'] = elapsed
  stats[totalKey] = (stats[totalKey] or 0) + elapsed
  stats[maxKey] = math.max(stats[maxKey] or 0, elapsed)
  stats[callsKey] = (stats[callsKey] or 0) + 1
end
local stream = require('ge.extensions.e2r.far_quadtree_stream')
local pack = require('ge.extensions.e2r.far_tile_pack')
local meshAdapter = require('ge.extensions.e2r.far_quadtree_runtime')

local function beamNGEngine(groupName)
  groupName = groupName or 'E2R_far_nextgen'
  local function group()
    local g = scenetree.findObject(groupName)
    if g then return g end
    g = createObject('SimGroup')
    g:registerObject(groupName)
    return g
  end
  return {
    create = function(_, name, mesh, position)
      local obj = createObject('ProceduralMesh')
      if not obj then error('createObject returned no ProceduralMesh') end
      local ok, err = pcall(function()
        obj:registerObject(name)
        obj.canSave = false
        group():addObject(obj.obj)
        -- NextGen terrain is visual-only. BeamNG's reloadCollision gathers every
        -- visible ProceduralMesh in the scene unless collisionType is set to None
        -- before createMesh. Otherwise far-terrain triangles can enter the vehicle's
        -- static collision and cause invisible impacts or violent vehicle reactions.
        obj:setField('collisionType', 0, 'None')
        obj:setHidden(true)
        obj:createMesh({mesh})
        obj:setPosition(vec3(position[1], position[2], position[3]))
      end)
      if not ok then
        pcall(function() obj:delete() end)
        error(err)
      end
      return obj
    end,
    setVisible = function(_, obj, visible)
      obj:setHidden(not visible)
    end,
    destroy = function(_, obj)
      if obj then obj:delete() end
    end,
  }
end

function M.new(config)
  config = config or {}
  local descriptor = config.descriptor
  if type(descriptor) ~= 'table' then return nil, 'region descriptor is required' end
  if type(config.material) ~= 'string' or config.material == '' then
    return nil, 'an explicit far-terrain material is required'
  end
  local uvMode = config.uvMode or 'planar'
  if uvMode ~= 'planar' and uvMode ~= 'palette' then return nil, 'UV mode must be planar or palette' end

  local reader = config.reader or pack
  local manifest = config.manifest
  if not manifest then
    local err
    manifest, err = reader.readManifest(descriptor)
    if not manifest then return nil, err end
  end
  local index, indexError = stream.buildIndex(descriptor, manifest)
  if not index then return nil, indexError end

  local engine = config.engine or beamNGEngine(config.groupName)
  if type(engine.create) ~= 'function' or type(engine.setVisible) ~= 'function'
      or type(engine.destroy) ~= 'function' then
    return nil, 'engine adapter must implement create, setVisible and destroy'
  end
  local radius = tonumber(config.radius) or 80000
  local farDescriptor = descriptor.farQuadtree or {}
  -- Tile residency is not horizon coverage. A regional pack may intentionally
  -- contain only a few sparse tiles; it must not be allowed to replace the legacy
  -- renderer's full 80 km envelope unless the offline exporter explicitly proves
  -- that the declared footprint covers at least this runtime radius.
  local horizonRadius = tonumber(farDescriptor.horizonRadius) or 0
  local horizonReady = farDescriptor.horizonComplete == true
    and horizonRadius >= radius
  local self = {
    descriptor = descriptor, index = index, reader = reader, engine = engine,
    radius = radius, horizonRadius = horizonRadius, horizonReady = horizonReady,
    createBudget = math.max(0, math.floor(tonumber(config.createBudget) or 1)),
    removeBudget = math.max(0, math.floor(tonumber(config.removeBudget) or 2)),
    meshOptions = {uvMode = uvMode, material = config.material, sink = config.sink,
      point = config.point, corner = config.corner, uv = config.uv, uvAt = config.uvAt},
    cache = {}, pending = {}, stats = {created = 0, removed = 0, failed = 0, missing = 0},
    readTile = config.readTile,
    visible = config.visible ~= false,
  }
  return setmetatable(self, {__index = M})
end

function M:update(cameraX, cameraY)
  local updateStarted = clockMs()
  local selected, selectionStats = stream.selectAvailable(self.index, cameraX, cameraY,
    {radius = self.radius})
  if not selected then return nil, selectionStats end
  local cacheKeys = {}
  for key in pairs(self.cache) do cacheKeys[key] = true end
  local plan = stream.planQueue(selected, cacheKeys, self.pending,
    {create = self.createBudget, remove = self.removeBudget})

  for _, tile in ipairs(plan.create) do
    local key = tile.key
    self.pending[key] = true
    local read = self.readTile or function(descriptor, level, x, y)
      return self.reader.readTile(descriptor, level, x, y)
    end
    local readStarted = clockMs()
    local ok, decoded, readError = pcall(read, self.descriptor, tile.level, tile.i, tile.j)
    recordPhase(self.stats, 'read', clockMs() - readStarted)
    if not ok or not decoded then
      self.stats.failed = self.stats.failed + 1
      self.stats.lastError = tostring(ok and readError or decoded)
      self.pending[key] = nil
    else
      local record = tile.record
      local meshStarted = clockMs()
      local mesh, meshError = meshAdapter.toMesh(decoded, record, self.meshOptions)
      recordPhase(self.stats, 'mesh', clockMs() - meshStarted)
      if not mesh then
        self.stats.failed = self.stats.failed + 1
        self.stats.lastError = tostring(meshError)
        self.pending[key] = nil
      else
        local name = 'E2R_NG_' .. self.descriptor.id .. '_' .. key:gsub('[^%w_]', '_')
        local createStarted = clockMs()
        local made, handle = pcall(self.engine.create, self.engine, name, mesh.mesh, mesh.position)
        recordPhase(self.stats, 'create', clockMs() - createStarted)
        if not made or not handle then
          self.stats.failed = self.stats.failed + 1
          self.stats.lastError = tostring(made and 'engine adapter returned no object' or handle)
        else
          -- New meshes stay hidden until the complete replacement selection is
          -- resident. This gives camera movement a make-before-break transition.
          self.cache[key] = {handle = handle, name = name, record = record, visible = false}
          self.stats.created = self.stats.created + 1
        end
        self.pending[key] = nil
      end
    end
  end

  local selectedCachedBeforeSwap = 0
  for _, tile in ipairs(selected) do
    if self.cache[tile.key] then selectedCachedBeforeSwap = selectedCachedBeforeSwap + 1 end
  end
  local pendingBeforeSwap = 0
  for _ in pairs(self.pending) do pendingBeforeSwap = pendingBeforeSwap + 1 end
  local selectedComplete = #selected > 0
    and selectionStats.missing == 0
    and selectedCachedBeforeSwap == #selected
    and plan.queuedCreate == 0
    and pendingBeforeSwap == 0

  -- While the replacement selection is incomplete, keep the old visible set
  -- intact. Once every desired tile exists, reveal the new set and hide stale
  -- tiles as one visibility transaction, then retire stale objects.
  local visibilityOk = true
  local visibilityStarted = clockMs()
  if self.visible and selectedComplete then
    local changed = {}
    for key, entry in pairs(self.cache) do
      local shouldShow = plan.desired[key] == true
      if entry.visibilityError or entry.visible ~= shouldShow then
        local ok, err = pcall(self.engine.setVisible, self.engine, entry.handle, shouldShow)
        if ok then
          changed[#changed + 1] = {entry = entry, previous = entry.visible}
          entry.visible = shouldShow
          entry.visibilityError = nil
        else
          entry.visibilityError = true
          visibilityOk = false
          self.stats.lastError = tostring(err)
          break
        end
      end
    end
    if not visibilityOk then
      for i = #changed, 1, -1 do
        local change = changed[i]
        local restored = pcall(self.engine.setVisible, self.engine, change.entry.handle, change.previous)
        if restored then
          change.entry.visible = change.previous
          change.entry.visibilityError = nil
        else
          change.entry.visibilityError = true
        end
      end
    end
  end

  recordPhase(self.stats, 'visibility', clockMs() - visibilityStarted)
  local removeStarted = clockMs()
  local removedNow = 0
  if selectedComplete and visibilityOk then
    for _, key in ipairs(plan.remove) do
      local entry = self.cache[key]
      if entry then
        local deleted, deleteError = pcall(self.engine.destroy, self.engine, entry.handle)
        if deleted then
          self.cache[key] = nil
          self.stats.removed = self.stats.removed + 1
          removedNow = removedNow + 1
        else
          self.stats.lastError = tostring(deleteError)
        end
      end
    end
  end

  self.stats.missing = selectionStats.missing
  self.stats.selected = selectionStats.availableCount
  self.stats.queuedCreate = plan.queuedCreate
  self.stats.queuedRemove = plan.queuedRemove + math.max(0, #plan.remove - removedNow)
  self.stats.cached = 0
  for _ in pairs(self.cache) do self.stats.cached = self.stats.cached + 1 end

  -- A hand-off may only be considered when every tile selected for the current
  -- camera position has a successfully created mesh. The total cache count is
  -- not enough: it can include stale tiles from the previous camera position.
  local selectedCached = 0
  for _, tile in ipairs(selected) do
    if self.cache[tile.key] then selectedCached = selectedCached + 1 end
  end
  local pendingCount = 0
  for _ in pairs(self.pending) do pendingCount = pendingCount + 1 end
  local staleCached = 0
  for key in pairs(self.cache) do
    if not plan.desired[key] then staleCached = staleCached + 1 end
  end
  local visibilityConsistent = true
  for key, entry in pairs(self.cache) do
    local expectedVisible = self.visible and plan.desired[key] == true
    if entry.visibilityError or entry.visible ~= expectedVisible then
      visibilityConsistent = false
      break
    end
  end
  self.stats.selectedCached = selectedCached
  self.stats.pending = pendingCount
  self.stats.staleCached = staleCached
  self.stats.visibilityConsistent = visibilityConsistent
  -- Keep regional asset readiness separate from full far-field coverage. The
  -- latter is an explicit offline-build guarantee, never inferred from sparse
  -- manifest records or a non-empty selection.
  self.stats.assetsReady = #selected > 0
    and selectionStats.missing == 0
    and selectedCached == #selected
    and plan.queuedCreate == 0
    and pendingCount == 0
    and visibilityOk
    and visibilityConsistent
  self.stats.horizonRadius = self.horizonRadius
  self.stats.horizonReady = self.horizonReady
  -- An empty selection is not a valid hand-off: it can mean the camera is
  -- outside the exported region, not that an empty world is fully loaded.
  -- Visibility consistency matters too: a failed reveal/hide must never allow
  -- the world extension to report a successful renderer hand-off.
  self.stats.ready = #selected > 0
    and selectionStats.missing == 0
    and selectedCached == #selected
    and plan.queuedCreate == 0
    and plan.queuedRemove == 0
    and pendingCount == 0
    and staleCached == 0
    and visibilityOk
    and visibilityConsistent
  recordPhase(self.stats, 'remove', clockMs() - removeStarted)
  recordPhase(self.stats, 'update', clockMs() - updateStarted)
  self.stats.createBudget = self.createBudget
  self.stats.removeBudget = self.removeBudget
  return self.stats
end

-- Change visibility without rebuilding cached tile meshes. The world integration
-- currently uses visible=false for a hidden prewarm pass; showing tiles is explicit.
function M:setVisible(visible)
  visible = visible == true
  local changed, errors = {}, 0
  for _, entry in pairs(self.cache) do
    if entry.visibilityError or entry.visible ~= visible then
      local ok, err = pcall(self.engine.setVisible, self.engine, entry.handle, visible)
      if ok then
        changed[#changed + 1] = {entry = entry, previous = entry.visible}
        entry.visible = visible
        entry.visibilityError = nil
      else
        entry.visibilityError = true
        errors = errors + 1
        self.stats.lastError = tostring(err)
        break
      end
    end
  end
  if errors > 0 then
    for i = #changed, 1, -1 do
      local change = changed[i]
      local restored = pcall(self.engine.setVisible, self.engine, change.entry.handle, change.previous)
      if restored then
        change.entry.visible = change.previous
        change.entry.visibilityError = nil
      else
        change.entry.visibilityError = true
      end
    end
    return false, errors
  end
  self.visible = visible
  return true, 0
end

function M:shutdown()
  local keys = {}
  for key in pairs(self.cache) do keys[#keys + 1] = key end
  table.sort(keys)
  local errors = 0
  for _, key in ipairs(keys) do
    local entry = self.cache[key]
    local ok = pcall(self.engine.destroy, self.engine, entry.handle)
    if ok then self.cache[key] = nil else errors = errors + 1 end
  end
  self.pending = {}
  return errors == 0, errors
end

-- Convenience constructor for a future explicit opt-in integration from far.lua.
-- It reuses the active far renderer's FFI value types but does not register update hooks.
function M.newBeamNG(config)
  config = config or {}
  local ok, far = pcall(require, 'ge/extensions/e2r/far')
  if not ok or type(far) ~= 'table' or type(far.meshConstructors) ~= 'function' then
    return nil, 'active far mesh constructors are unavailable'
  end
  local point, corner, uv = far.meshConstructors()
  local copy = {}
  for key, value in pairs(config) do copy[key] = value end
  -- native.farSource().region is the validated runtime region object. The pack
  -- reader needs a compact descriptor, while the colour binding needs the full
  -- region object owned by far.lua.
  if copy.region and not copy.descriptor then
    local runtimeRegion = copy.region
    local sourceDescriptor = runtimeRegion.descriptor
    local regionData = runtimeRegion.data
    if type(sourceDescriptor) == 'table' and type(regionData) == 'table' then
      copy.descriptor = {
        id = sourceDescriptor.id,
        manifest = sourceDescriptor.manifest,
        farQuadtree = regionData.farQuadtree or sourceDescriptor.farQuadtree,
      }
    end
  end
  copy.point = copy.point or point
  copy.corner = copy.corner or corner
  copy.uv = copy.uv or uv
  if copy.region and (not copy.material or not copy.uvAt) then
    if type(far.textureBinding) ~= 'function' then
      return nil, 'active far colour texture binding is unavailable'
    end
    local binding, bindingError = far.textureBinding(copy.region)
    if not binding then return nil, bindingError end
    copy.material = copy.material or binding.material
    copy.uvAt = copy.uvAt or binding.uvAt
  end
  copy.engine = copy.engine or beamNGEngine(copy.groupName)
  return M.new(copy)
end

M.beamNGEngine = beamNGEngine
return M
