-- EarthNG Performance Monitor.
-- Samples the game-loop delta supplied by the GE onUpdate hook. This is not GPU frame time.
-- The extension is loaded with the EarthNG world; frame sampling runs only during an active recording.
local M = {}
local EVENT = 'EarthNGPerformanceMonitorUpdate'
local BUILD = '0.065'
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

local OUTPUT_DIR = 'settings/earthng/performance'

local function fileExists(path)
  local ok, exists = pcall(function() return FS:fileExists(path) end)
  return ok and exists == true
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
  if not session then return false, 'Нет активной записи для сохранения.' end

  local directory = OUTPUT_DIR
  local made = pcall(function() FS:directoryCreate(directory, true) end)
  local dirOk, dirExists = pcall(function() return FS:directoryExists(directory) end)
  if not made or not dirOk or dirExists ~= true then
    return false, 'BeamNG не смог подготовить каталог отчётов: ' .. directory
  end

  local path = uniqueFile(directory, session.fileStamp)
  local payload = {
    schema = 'earthng-performance-monitor/v1',
    product = 'EarthNG Performance Monitor',
    earthngBuild = BUILD,
    startedAt = session.startedAt,
    endedAt = os.date('%Y-%m-%dT%H:%M:%S%z'),
    durationSeconds = session.elapsed,
    metadata = session.metadata,
    output = {directory = directory, file = path},
    measurement = {
      source = 'BeamNG GE onUpdate dtReal',
      frameTimeMeaning = 'Game-loop update delta; not GPU frame time.',
      summary = stats(session.frameTimesMs),
      luaHeap = session.luaHeap
    },
    timeSeries = session.timeSeries,
    frameTimesMs = session.frameTimesMs
  }

  local called, saved = pcall(jsonWriteFile, path, payload, true, nil, true)
  if not called or saved == false then
    return false, 'Штатная запись BeamNG завершилась ошибкой: ' .. tostring(saved) .. ' (' .. path .. ')'
  end
  if not fileExists(path) then
    return false, 'BeamNG не подтвердил создание JSON-файла: ' .. path
  end
  local sizeOk, size = pcall(function() return FS:fileSize(path) end)
  if not sizeOk or type(size) ~= 'number' or size <= 0 then
    return false, 'JSON-файл создан, но его размер не подтверждён: ' .. path
  end

  lastFile = path
  return true, path
end

function M.setVisible(value)
  visible = value == true
  if visible then publish() end
end

function M.start(metadataJson)
  if recording then return false, 'Запись уже выполняется.' end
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
  if not recording and not session then return false, 'Запись не запущена.' end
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
  -- No frame sampling, statistics, sorting, or UI publishing while idle.
  if not recording or not session then return end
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
