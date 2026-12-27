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
  local createBudgetMax = config.createBudget ~= nil
    and math.max(0, math.floor(tonumber(config.createBudget) or 0)) or 4
  local self = {
    descriptor = descriptor, index = index, reader = reader, engine = engine,
    radius = radius, horizonRadius = horizonRadius, horizonReady = horizonReady,
    createBudgetMax = createBudgetMax,
    createBudgetMs = math.max(0.5, tonumber(config.createBudgetMs) or 4),
    createBudget = math.min(1, createBudgetMax), createEmaMs = nil,
    removeBudget = math.max(0, math.floor(tonumber(config.removeBudget) or 2)),
    meshOptions = {uvMode = uvMode, material = config.material, sink = config.sink,
      point = config.point, corner = config.corner, uv = config.uv, uvAt = config.uvAt},
    cache = {}, pending = {}, stats = {created = 0, removed = 0, failed = 0, missing = 0},
    -- Keep decoded FFI tile arrays after a mesh leaves the scene. A bounded LRU
    -- avoids repeated ZIP reads/parsing when the camera turns back without allowing
    -- a long drive to retain every terrain tile ever visited.
    dataCache = {}, dataCacheBytes = 0, dataCacheClock = 0,
    dataCacheLimit = math.max(0, math.floor(tonumber(config.dataCacheBytes) or 134217728)),
    readTile = config.readTile,
    workerPool = config.workerPool,
    workerReadBudget = math.max(0, math.floor(tonumber(config.workerReadBudget) or 4)),
    -- Speculative reads are a small, lower-priority tail behind selected visible tiles.
    prefetchRadius = math.max(0, tonumber(config.prefetchRadius) or 12000),
    prefetchBudget = math.max(0, math.floor(tonumber(config.prefetchBudget) or 1)),
    prefetchMaxSpeed = math.max(0, tonumber(config.prefetchMaxSpeed) or 250),
    workerJobs = {}, workerFiles = {}, readyFiles = {},
    visible = config.visible ~= false,
    -- Safe preview mode decodes and retains prepared tile data but never creates
    -- scene objects. ProceduralMesh creation is a blocking GE-thread operation.
    prepareOnly = config.prepareOnly == true,
  }
  return setmetatable(self, {__index = M})
end

local function decodedTileBytes(tile)
  if type(tile) ~= 'table' then return 0 end
  local vertices, triangles = tonumber(tile.vertexCount) or 0, tonumber(tile.triangleCount) or 0
  if vertices < 1 or triangles < 1 then return 0 end
  -- Prepared EGM1 stores positions, normals and one UV set (32 bytes/vertex);
  -- raw EGFT stores both UV sets (40 bytes/vertex). Both retain uint32 indices.
  return math.floor(vertices * (tile.prepared and 32 or 40) + triangles * 12)
end

local function takeDecoded(self, key)
  local entry = self.dataCache[key]
  if not entry then return nil end
  self.dataCache[key] = nil
  self.dataCacheBytes = math.max(0, self.dataCacheBytes - entry.bytes)
  self.stats.dataCacheHits = (self.stats.dataCacheHits or 0) + 1
  return entry.tile
end

local function cacheDecoded(self, key, tile)
  local bytes = decodedTileBytes(tile)
  local limit = self.dataCacheLimit or 0
  if bytes <= 0 or bytes > limit then return false end
  local previous = self.dataCache[key]
  if previous then
    self.dataCacheBytes = math.max(0, self.dataCacheBytes - previous.bytes)
  end
  self.dataCacheClock = self.dataCacheClock + 1
  self.dataCache[key] = {tile = tile, bytes = bytes, used = self.dataCacheClock}
  self.dataCacheBytes = self.dataCacheBytes + bytes
  while self.dataCacheBytes > limit do
    local oldestKey, oldest
    for candidate, entry in pairs(self.dataCache) do
      if not oldest or entry.used < oldest then oldestKey, oldest = candidate, entry.used end
    end
    if not oldestKey then break end
    local removed = self.dataCache[oldestKey]
    self.dataCache[oldestKey] = nil
    self.dataCacheBytes = math.max(0, self.dataCacheBytes - removed.bytes)
    self.stats.dataCacheEvictions = (self.stats.dataCacheEvictions or 0) + 1
  end
  return self.dataCache[key] ~= nil
end

local function collectWorkerReads(self)
  local pool = self.workerPool
  if not pool or type(pool.parts) ~= 'function' then return end
  for key, id in pairs(self.workerJobs) do
    local ok, parts = pcall(pool.parts, id)
    if not ok or parts == nil then
      self.pending[key], self.workerJobs[key] = nil, nil
      self.workerFiles[key] = nil
      self.stats.failed = self.stats.failed + 1
      self.stats.lastError = tostring(parts or 'far worker job disappeared')
    else
      local finished, failed = false, false
      for _, part in ipairs(parts) do
        if part.kind == 'farPrepared' and type(part.a) == 'string' then
          self.workerFiles[key] = part.a
          self.stats.workerBytes = (self.stats.workerBytes or 0) + (tonumber(part.bytes) or 0)
        elseif part.kind == 'error' then
          failed, self.stats.lastError = true, tostring(part.a)
        elseif part.kind == 'done' then
          finished = true
        end
      end
      if failed or finished then
        if not failed and self.workerFiles[key] then
          self.readyFiles[key] = self.workerFiles[key]
          self.stats.workerCompleted = (self.stats.workerCompleted or 0) + 1
        else
          self.stats.failed = self.stats.failed + 1
          if not failed then self.stats.lastError = 'far worker completed without a staged payload' end
          if self.workerFiles[key] and type(pool.forget) == 'function' then
            pcall(pool.forget, self.workerFiles[key])
          end
        end
        self.pending[key], self.workerJobs[key], self.workerFiles[key] = nil, nil, nil
      end
    end
  end
end

local function discardUnselectedWorkerReads(self, selected, prefetched)
  local wanted = {}
  for _, tile in ipairs(selected) do wanted[tile.key] = true end
  for _, tile in ipairs(prefetched or {}) do wanted[tile.key] = true end
  local pool = self.workerPool
  for key, id in pairs(self.workerJobs) do
    if not wanted[key] then
      if pool and type(pool.cancel) == 'function' then pcall(pool.cancel, id) end
      if self.workerFiles[key] and pool and type(pool.forget) == 'function' then
        pcall(pool.forget, self.workerFiles[key])
      end
      self.pending[key], self.workerJobs[key], self.workerFiles[key] = nil, nil, nil
      self.stats.workerCancelled = (self.stats.workerCancelled or 0) + 1
    end
  end
  for key, path in pairs(self.readyFiles) do
    if not wanted[key] then
      if pool and type(pool.forget) == 'function' then pcall(pool.forget, path) end
      self.readyFiles[key] = nil
    end
  end
end

local function workerUVTransform(self)
  local uvAt = self.meshOptions and self.meshOptions.uvAt
  if type(uvAt) ~= 'function' then return nil end
  local ok, u0, v0 = pcall(uvAt, 0, 0)
  if not ok or type(u0) ~= 'number' or type(v0) ~= 'number' then
    return nil, 'region colour UV transform could not be sampled'
  end
  local okX, ux, vx = pcall(uvAt, 1, 0)
  local okY, uy, vy = pcall(uvAt, 0, 1)
  if not okX or not okY or type(ux) ~= 'number' or type(vx) ~= 'number'
      or type(uy) ~= 'number' or type(vy) ~= 'number' then
    return nil, 'region colour UV transform is not affine-readable'
  end
  return {u0 = u0, v0 = v0, ux = ux - u0, vx = vx - v0, uy = uy - u0, vy = vy - v0}
end

local function submitWorkerReads(self, selected, prefetched)
  local pool = self.workerPool
  if not pool or type(pool.submit) ~= 'function' or self.workerReadBudget <= 0 then return end
  local candidates = {}
  for _, tile in ipairs(selected) do
    local key = tile.key
    if not self.cache[key] and not self.pending[key] and not self.readyFiles[key] and not self.dataCache[key] then
      candidates[#candidates + 1] = tile
    end
  end
  local uvTransform, uvError = workerUVTransform(self)
  if self.meshOptions and self.meshOptions.uvAt and not uvTransform then
    self.stats.lastError = tostring(uvError or 'region colour UV transform is unavailable')
    return
  end
  -- Predict a short distance along the camera's recent ground-plane motion.
  -- This only changes preparation priority inside the selected coverage; it never
  -- expands readiness or makes an unselected tile eligible for visibility.
  local prediction = self.cameraPrediction
  table.sort(candidates, function(a, b)
    local da, db = a.distance or math.huge, b.distance or math.huge
    if prediction then
      local function predictedDistance(tile)
        local bounds = tile.record and tile.record.bounds
        if type(bounds) ~= 'table' then return tile.distance or math.huge end
        local cx, cy = (bounds[1] + bounds[3]) * 0.5, (bounds[2] + bounds[4]) * 0.5
        return (cx - prediction.x) ^ 2 + (cy - prediction.y) ^ 2
      end
      da, db = predictedDistance(a), predictedDistance(b)
    end
    if da ~= db then return da < db end
    return a.key < b.key
  end)
  local submitted = 0
  local function submit(tile, speculative)
    local key = tile.key
    if self.cache[key] or self.pending[key] or self.readyFiles[key] or self.dataCache[key] then
      return true
    end
    local path, pathError = self.reader.tilePath(self.descriptor, tile.level, tile.i, tile.j)
    if not path then
      if not speculative then
        self.stats.failed = self.stats.failed + 1
        self.stats.lastError = tostring(pathError)
      end
      return true
    end
    local record = tile.record
    local ok, id = pcall(pool.submit, {
      kind = 'farPrepare', source = path,
      i = tile.level, j = tile.i, k = tile.j,
      record = {bounds = record.bounds, zOrigin = record.zOrigin},
      sink = self.meshOptions and self.meshOptions.sink,
      uvMode = self.meshOptions and self.meshOptions.uvMode,
      uvTransform = uvTransform,
    })
    if ok and id then
      self.pending[key], self.workerJobs[key] = true, id
      submitted = submitted + 1
      self.stats.workerSubmitted = (self.stats.workerSubmitted or 0) + 1
      if speculative then
        self.stats.prefetchSubmitted = (self.stats.prefetchSubmitted or 0) + 1
      end
      return true
    elseif not ok then
      self.stats.lastError = tostring(id)
      return true
    end
    -- No idle worker. Keep the remaining candidates queued for a later frame.
    return false
  end
  for _, tile in ipairs(candidates) do
    if submitted >= self.workerReadBudget then break end
    if not submit(tile, false) then return end
  end
  -- Prefetch is strictly lower priority and gets its own tiny cap. Its payloads
  -- are staged only; the GE thread creates meshes only after the tile enters the
  -- current selector result. A speculative read can never make the region ready.
  local speculativeSubmitted = 0
  for _, tile in ipairs(prefetched or {}) do
    if submitted >= self.workerReadBudget
        or speculativeSubmitted >= self.prefetchBudget then break end
    local before = submitted
    if not submit(tile, true) then break end
    if submitted > before then speculativeSubmitted = speculativeSubmitted + 1 end
  end
end

local function readStagedTile(self, key, tile)
  local path = self.readyFiles[key]
  if not path then return nil, 'staged EGFT payload is not ready' end
  local file, openError = io.open(path, 'rb')
  if not file then return nil, tostring(openError) end
  local prepare = require('ge.extensions.e2r.far_quadtree_prepare')
  local ok, decoded, parseError = pcall(prepare.parseFile, file,
    {level = tile.level, x = tile.i, y = tile.j})
  local closeOk, closeError = pcall(file.close, file)
  if type(self.workerPool) == 'table' and type(self.workerPool.forget) == 'function' then
    pcall(self.workerPool.forget, path)
  end
  self.readyFiles[key] = nil
  if not ok then return nil, tostring(decoded) end
  if not closeOk then return nil, tostring(closeError) end
  return decoded, parseError
end

function M:update(cameraX, cameraY)
  local updateStarted = clockMs()
  self.stats.dataCacheHitsLastUpdate = 0
  cameraX, cameraY = tonumber(cameraX), tonumber(cameraY)
  if cameraX and cameraY then
    local previous = self.lastCamera
    if previous then
      local dt = math.max(0.001, math.min(0.25, (updateStarted - previous.time) / 1000))
      local vx, vy = (cameraX - previous.x) / dt, (cameraY - previous.y) / dt
      local speed = math.sqrt(vx * vx + vy * vy)
      -- Ignore teleport-sized jumps and clamp prediction to a conservative 2 s.
      if speed <= 250 then
        local horizon = math.min(2.0, math.max(0.35, self.prefetchSeconds or 1.25))
        self.cameraPrediction = {x = cameraX + vx * horizon, y = cameraY + vy * horizon,
          speed = speed, horizon = horizon}
      else
        self.cameraPrediction = nil
      end
    end
    self.lastCamera = {x = cameraX, y = cameraY, time = updateStarted}
  end
  local selected, selectionStats = stream.selectAvailable(self.index, cameraX, cameraY,
    {radius = self.radius})
  if not selected then return nil, selectionStats end
  collectWorkerReads(self)
  local prefetched = {}
  local prediction = self.cameraPrediction
  if prediction and prediction.speed >= 2 and self.prefetchRadius > 0
      and prediction.speed <= self.prefetchMaxSpeed then
    local ahead, aheadStats = stream.selectAvailable(self.index, prediction.x, prediction.y,
      {radius = self.prefetchRadius})
    if ahead then
      local selectedKeys = {}
      for _, tile in ipairs(selected) do selectedKeys[tile.key] = true end
      table.sort(ahead, function(a, b)
        if a.distance ~= b.distance then return a.distance < b.distance end
        return a.key < b.key
      end)
      for _, tile in ipairs(ahead) do
        if not selectedKeys[tile.key] then
          prefetched[#prefetched + 1] = tile
        end
      end
    end
  end
  -- Do not cancel useful tile work when the camera turns away. Jobs finish
  -- into staged payloads and remain reusable until consumed or shutdown.
  submitWorkerReads(self, selected, prefetched)
  self.stats.prefetchCandidates = #prefetched

  local cacheKeys = {}
  for key in pairs(self.cache) do cacheKeys[key] = true end
  if self.prepareOnly then
    for key in pairs(self.dataCache) do cacheKeys[key] = true end
  end
  -- Scene object creation must stay on the GE thread, but cheap tiles should not
  -- be artificially limited to one per frame. Estimate the next frame's count
  -- from measured createMesh cost, with a strict millisecond target and cap.
  if self.createBudgetMax <= 0 then
    self.createBudget = 0
  elseif self.createEmaMs and self.createEmaMs > 0 then
    self.createBudget = math.max(1, math.min(self.createBudgetMax,
      math.floor(self.createBudgetMs / math.max(0.25, self.createEmaMs))))
  else
    self.createBudget = 1
  end
  local plan = stream.planQueue(selected, cacheKeys, self.pending,
    {create = self.createBudget, remove = self.removeBudget})

  for _, tile in ipairs(plan.create) do
    local key = tile.key
    local readStarted = clockMs()
    local decoded, readError = takeDecoded(self, key)
    local fromDataCache = decoded ~= nil
    local hadStagedPayload = self.readyFiles[key] ~= nil
    if not decoded and self.workerPool then
      if self.readyFiles[key] then
        local ok
        ok, decoded, readError = pcall(readStagedTile, self, key, tile)
        if not ok then readError, decoded = decoded, nil end
      else
        -- Worker pool is busy or this tile was just queued. Keep it pending for
        -- the next frame instead of doing ZIP decompression on the render thread.
        decoded, readError = nil, 'waiting for background EGFT read'
      end
    elseif not decoded then
      local read = self.readTile or function(descriptor, level, x, y)
        return self.reader.readTile(descriptor, level, x, y)
      end
      local ok
      ok, decoded, readError = pcall(read, self.descriptor, tile.level, tile.i, tile.j)
      if not ok then readError, decoded = decoded, nil end
    end
    recordPhase(self.stats, 'read', clockMs() - readStarted)
    if fromDataCache then self.stats.dataCacheHitsLastUpdate = (self.stats.dataCacheHitsLastUpdate or 0) + 1 end
    if decoded and self.prepareOnly then
      if cacheDecoded(self, key, decoded) then
        self.stats.prepared = (self.stats.prepared or 0) + 1
      else
        self.stats.failed = self.stats.failed + 1
        self.stats.lastError = 'prepared tile exceeds the decoded-data cache limit'
      end
    elseif decoded then
      local record = tile.record
      local meshStarted = clockMs()
      local mesh, meshError = meshAdapter.toMesh(decoded, record, self.meshOptions)
      recordPhase(self.stats, 'mesh', clockMs() - meshStarted)
      if not mesh then
        self.stats.failed = self.stats.failed + 1
        self.stats.lastError = tostring(meshError)
      else
        local name = 'E2R_NG_' .. self.descriptor.id .. '_' .. key:gsub('[^%w_]', '_')
        local createStarted = clockMs()
        local made, handle = pcall(self.engine.create, self.engine, name, mesh.mesh, mesh.position)
        local createElapsed = clockMs() - createStarted
        recordPhase(self.stats, 'create', createElapsed)
        self.createEmaMs = self.createEmaMs
          and (self.createEmaMs * 0.75 + createElapsed * 0.25) or createElapsed
        if not made or not handle then
          -- Keep a valid decoded tile for a later retry; the failure was in
          -- engine object creation, not in the archive payload.
          cacheDecoded(self, key, decoded)
          self.stats.failed = self.stats.failed + 1
          self.stats.lastError = tostring(made and 'engine adapter returned no object' or handle)
        else
          self.cache[key] = {handle = handle, name = name, record = record, decoded = decoded, visible = false}
          self.stats.created = self.stats.created + 1
        end
      end
    elseif not self.workerPool or hadStagedPayload then
      self.stats.failed = self.stats.failed + 1
      self.stats.lastError = tostring(readError)
    end
  end

  local selectedCachedBeforeSwap = 0
  for _, tile in ipairs(selected) do
    if self.cache[tile.key] then selectedCachedBeforeSwap = selectedCachedBeforeSwap + 1 end
  end
  -- Only jobs needed by the current visible selection gate readiness.
  -- Speculative prefetch is intentionally allowed to continue in the background.
  local pendingBeforeSwap = 0
  for _, tile in ipairs(selected) do
    if self.pending[tile.key] then pendingBeforeSwap = pendingBeforeSwap + 1 end
  end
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
          if entry.decoded then cacheDecoded(self, key, entry.decoded) end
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
  local selectedPendingCount = 0
  for _, tile in ipairs(selected) do
    if self.pending[tile.key] then selectedPendingCount = selectedPendingCount + 1 end
  end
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
  local selectedPrepared = 0
  for _, tile in ipairs(selected) do
    if self.dataCache[tile.key] then selectedPrepared = selectedPrepared + 1 end
  end
  self.stats.selectedPrepared = selectedPrepared
  self.stats.preparedReady = self.prepareOnly and #selected > 0 and selectedPrepared == #selected
  self.stats.prepareOnly = self.prepareOnly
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
    and selectedPendingCount == 0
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
    and selectedPendingCount == 0
    and staleCached == 0
    and visibilityOk
    and visibilityConsistent
  recordPhase(self.stats, 'remove', clockMs() - removeStarted)
  recordPhase(self.stats, 'update', clockMs() - updateStarted)
  self.stats.dataCacheBytes = self.dataCacheBytes
  self.stats.dataCacheTiles = 0
  for _ in pairs(self.dataCache) do self.stats.dataCacheTiles = self.stats.dataCacheTiles + 1 end
  self.stats.dataCacheLimit = self.dataCacheLimit
  self.stats.createBudget = self.createBudget
  self.stats.createBudgetMax = self.createBudgetMax
  self.stats.createBudgetMs = self.createBudgetMs
  self.stats.createEmaMs = self.createEmaMs or 0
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
  if self.workerPool then
    for key, id in pairs(self.workerJobs) do
      if type(self.workerPool.cancel) == 'function' then pcall(self.workerPool.cancel, id) end
      local path = self.workerFiles[key]
      if path and type(self.workerPool.forget) == 'function' then pcall(self.workerPool.forget, path) end
    end
    for _, path in pairs(self.readyFiles) do
      if type(self.workerPool.forget) == 'function' then pcall(self.workerPool.forget, path) end
    end
  end
  self.pending, self.workerJobs, self.workerFiles, self.readyFiles = {}, {}, {}, {}
  self.dataCache, self.dataCacheBytes = {}, 0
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

-- Exposed for deterministic LRU tests; runtime callers use the stream lifecycle.
M.cacheDecoded = cacheDecoded
M.takeDecoded = takeDecoded
M.beamNGEngine = beamNGEngine
return M
