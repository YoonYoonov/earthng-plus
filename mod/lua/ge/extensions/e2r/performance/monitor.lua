-- EarthNG Performance Monitor.
-- Samples the game-loop delta supplied by the GE onUpdate hook. This is not GPU frame time.
-- The extension is loaded only with the EarthNG world; sampling is idle unless the HUD is open
-- or a recording is running.
local M = {}
local EVENT = 'EarthNGPerformanceMonitorUpdate'
local BUILD = '0.004'
local LIVE_LIMIT = 600
local SERIES_PERIOD = 0.25
local liveFrames = {}
local liveAt = 1
local liveCount = 0
local visible = false
local recording = false
local session = nil
local publishTimer = 0
local seriesTimer = 0
local seriesSum = 0
local seriesCount = 0
local seriesMax = 0
local heapTimer = 0
local lastStatus = 'ready'
local lastFile = nil
local lastError = nil

local function copyArray(source)
  local out = {}
  for i, value in ipairs(source or {}) do out[i] = value end
  return out
end

local function percentile(sorted, fraction)
  if #sorted == 0 then return nil end
  local index = math.max(1, math.min(#sorted, math.ceil(#sorted * fraction)))
  return sorted[index]
end

local function stats(values)
  if #values == 0 then return {frames = 0} end
  local sorted, sum, maxFrame = copyArray(values), 0, 0
  for _, value in ipairs(values) do
    sum = sum + value
    if value > maxFrame then maxFrame = value end
  end
  table.sort(sorted)
  local worstCount = math.max(1, math.ceil(#sorted * 0.01))
  local worstSum = 0
  for i = #sorted - worstCount + 1, #sorted do worstSum = worstSum + sorted[i] end
  local average = sum / #values
  local p99 = percentile(sorted, 0.99)
  local over33, over50, over100 = 0, 0, 0
  for _, value in ipairs(values) do
    if value > 33.3 then over33 = over33 + 1 end
    if value > 50 then over50 = over50 + 1 end
    if value > 100 then over100 = over100 + 1 end
  end
  return {
    frames = #values,
    averageFps = average > 0 and 1000 / average or 0,
    onePercentLow = worstSum > 0 and 1000 / (worstSum / worstCount) or 0,
    averageFrameMs = average,
    p50FrameMs = percentile(sorted, 0.50),
    p95FrameMs = percentile(sorted, 0.95),
    p99FrameMs = p99,
    maxFrameMs = maxFrame,
    stuttersOver33ms = over33,
    stuttersOver50ms = over50,
    stuttersOver100ms = over100
  }
end

local function publish()
  if not guihooks or type(guihooks.trigger) ~= 'function' then return end
  local values = {}
  for i = 1, liveCount do
    local index = ((liveAt - liveCount + i - 2) % LIVE_LIMIT) + 1
    values[i] = liveFrames[index]
  end
  local payload = {
    status = lastError and lastStatus or (recording and 'recording' or lastStatus),
    recording = recording,
    file = lastFile,
    live = stats(values),
    elapsed = session and session.elapsed or 0,
    frameCount = session and #session.frameTimesMs or 0,
    error = lastError
  }
  pcall(guihooks.trigger, EVENT, payload)
end

local function outputDirectories(custom)
  local paths, seen = {}, {}
  local function add(path)
    if type(path) == 'string' and path ~= '' and not seen[path] then
      seen[path] = true
      paths[#paths + 1] = path
    end
  end

  -- Prefer a simple user-writable Desktop folder. Documents may be redirected
  -- to OneDrive or protected by Windows folder access controls.
  if type(custom) == 'string' and custom ~= '' then add(custom) end
  local profile = os.getenv('USERPROFILE')
  local oneDrive = os.getenv('OneDriveCommercial') or os.getenv('OneDrive')
  if profile and profile ~= '' then
    add(profile .. '/Desktop/EarthNG_Performance_Logs')
  end
  if oneDrive and oneDrive ~= '' then
    add(oneDrive .. '/Desktop/EarthNG_Performance_Logs')
    add(oneDrive .. '/Documents/Performance Logs')
  end
  if profile and profile ~= '' then
    add(profile .. '/Documents/Performance Logs')
  end
  return paths
end

local function makeDirectory(path)
  if not path then return false end
  pcall(function()
    if FS and FS.directoryCreate then FS:directoryCreate(path) end
  end)
  if FS and FS.directoryExists then
    local exists, answer = pcall(function() return FS:directoryExists(path) end)
    return exists and answer == true
  end
  return false
end

local function fileExists(path)
  local file = io.open(path, 'rb')
  if not file then return false end
  file:close()
  return true
end

local function uniqueFile(directory, stamp)
  local base = directory .. '/EarthNG_' .. stamp
  local path, suffix = base .. '.json', 1
  while fileExists(path) do
    path = base .. '-' .. suffix .. '.json'
    suffix = suffix + 1
  end
  return path
end

local function saveSession()
  if not session then return false, 'No recording exists.' end
  local endedAt = os.date('%Y-%m-%dT%H:%M:%S%z')
  local summary = stats(session.frameTimesMs)
  local directories = outputDirectories(session.metadata.outputDirectory)
  local lastFailure = 'No writable output directory was available.'

  for _, directory in ipairs(directories) do
    if makeDirectory(directory) then
      local path = uniqueFile(directory, session.fileStamp)
      local payload = {
        schema = 'earthng-performance-monitor/v1',
        product = 'EarthNG Performance Monitor',
        earthngBuild = BUILD,
        startedAt = session.startedAt,
        endedAt = endedAt,
        durationSeconds = session.elapsed,
        metadata = session.metadata,
        output = {directory = directory, file = path},
        measurement = {
          source = 'BeamNG GE onUpdate dtReal',
          frameTimeMeaning = 'Game-loop update delta; not GPU frame time.',
          summary = summary,
          luaHeap = session.luaHeap
        },
        timeSeries = session.timeSeries,
        frameTimesMs = session.frameTimesMs
      }
      local okEncode, encoded = pcall(jsonEncode, payload)
      if not okEncode or type(encoded) ~= 'string' then
        return false, 'Could not encode the performance report as JSON.'
      end
      local file, err = io.open(path, 'wb')
      if file then
        local okWrite, writeErr = file:write(encoded)
        file:close()
        if okWrite then
          lastFile = path
          return true, path
        end
        lastFailure = 'Could not write to ' .. directory .. ': ' .. tostring(writeErr)
      else
        lastFailure = 'Could not open a file in ' .. directory .. ': ' .. tostring(err)
      end
    else
      lastFailure = 'Could not create output folder: ' .. directory
    end
  end

  return false, lastFailure .. ' Tried the custom folder, Desktop/EarthNG_Performance_Logs and Documents/Performance Logs. You can enter another writable folder in Output directory and retry.'
end

function M.setVisible(value)
  visible = value == true
  if visible then publish() end
end

function M.start(metadataJson)
  if recording then return false, 'A recording is already running.' end
  local metadata = {}
  if type(metadataJson) == 'string' and metadataJson ~= '' then
    local ok, decoded = pcall(jsonDecode, metadataJson)
    if ok and type(decoded) == 'table' then metadata = decoded end
  elseif type(metadataJson) == 'table' then
    metadata = metadataJson
  end
  local now = os.date('%Y-%m-%dT%H:%M:%S%z')
  session = {
    startedAt = now,
    fileStamp = os.date('%Y-%m-%d_%H-%M-%S'),
    metadata = metadata,
    elapsed = 0,
    frameTimesMs = {},
    timeSeries = {},
    luaHeap = {}
  }
  recording = true
  lastStatus = 'recording'
  lastFile = nil
  lastError = nil
  seriesTimer, seriesSum, seriesCount, seriesMax, heapTimer = 0, 0, 0, 0, 0
  publish()
  return true
end

function M.stop(metadataJson)
  if not recording and not session then return false, 'No recording is running.' end
  if type(metadataJson) == 'string' and metadataJson ~= '' and session then
    local ok, decoded = pcall(jsonDecode, metadataJson)
    if ok and type(decoded) == 'table' then
      session.metadata.outputDirectory = decoded.outputDirectory
    end
  end
  recording = false
  lastStatus = 'saving'
  local ok, result = saveSession()
  if ok then
    lastStatus = 'saved'
    lastError = nil
    session = nil
    publish()
    return true, result
  end
  lastStatus = 'save failed'
  lastError = tostring(result)
  recording = true -- keep the report available; the user can correct the output folder and retry
  publish()
  return false, result
end

function M.onUpdate(dtReal)
  if not (visible or recording) then return end
  local dt = tonumber(dtReal)
  if not dt or dt <= 0 or dt > 10 then return end
  local frameMs = dt * 1000
  liveFrames[liveAt] = frameMs
  liveAt = liveAt % LIVE_LIMIT + 1
  liveCount = math.min(LIVE_LIMIT, liveCount + 1)

  if recording and session then
    session.elapsed = session.elapsed + dt
    session.frameTimesMs[#session.frameTimesMs + 1] = frameMs
    seriesTimer = seriesTimer + dt
    seriesSum = seriesSum + frameMs
    seriesCount = seriesCount + 1
    seriesMax = math.max(seriesMax, frameMs)
    heapTimer = heapTimer + dt
    if seriesTimer >= SERIES_PERIOD then
      session.timeSeries[#session.timeSeries + 1] = {
        elapsedSeconds = session.elapsed,
        averageFrameMs = seriesCount > 0 and seriesSum / seriesCount or frameMs,
        maxFrameMs = seriesMax
      }
      seriesTimer, seriesSum, seriesCount, seriesMax = 0, 0, 0, 0
    end
    if heapTimer >= 1 then
      session.luaHeap[#session.luaHeap + 1] = {
        elapsedSeconds = session.elapsed,
        heapKb = collectgarbage('count')
      }
      heapTimer = 0
    end
  end

  publishTimer = publishTimer + dt
  if publishTimer >= 0.5 then
    publishTimer = 0
    publish()
  end
end

return M
