-- EarthNG Taxi: dispatch, road navigation hand-off, ride scoring and persistent economy.
-- POIs are the actual OSM-backed records produced by generator.lua; no fabricated addresses.
local M = {}
local SAVE = 'settings/earthng_taxi_save.json'
local VERSION = 2
local SOUND = {
  new_order = 'event:UI_Checkpoint',
  passenger_boarded = 'event:UI_CountdownGo',
  paid = 'event:UI_Countdown1'
}
local state = {
  online = false, phase = 'offline', orders = {}, active = nil,
  balance = 0, totalEarned = 0, totalDistance = 0, trips = 0,
  ratingSum = 0, ratingCount = 0, bestFare = 0, lastAt = 0, nextId = 1,
  demand = 1
}
local function finite(n)
  return type(n) == 'number' and n == n and n > -math.huge and n < math.huge
end
local function round(n) return math.floor(n + .5) end
local function distance(a, b)
  local dx, dy = a.x - b.x, a.y - b.y
  return math.sqrt(dx * dx + dy * dy)
end
local function safeCall(fn, ...)
  if type(fn) ~= 'function' then return nil end
  local ok, a, b = pcall(fn, ...)
  if ok then return a, b end
end
local function demandFactor(weatherSource)
  local hour
  -- BeamNG TimeOfDay is normalized with noon at 0 and midnight at .5.
  if core_environment and core_environment.getTimeOfDay then
    local ok, tod = pcall(core_environment.getTimeOfDay)
    if ok and type(tod) == 'table' and finite(tod.time) then
      hour = (tod.time * 24 + 12) % 24
    end
  end
  if not hour then
    local t = os.date('*t')
    hour = t and t.hour or 12
  end
  local factor = (hour >= 7 and hour <= 9 or hour >= 16 and hour <= 19) and 1.28
    or ((hour >= 22 or hour < 6) and 1.18 or 1)
  local weather = type(weatherSource) == 'function' and safeCall(weatherSource) or nil
  if type(weather) == 'table' then
    local rain = weather.rain or weather.snow or (tonumber(weather.numOfDrops) or 0) > 0
    local fog = (tonumber(weather.fogDensity) or 0) > .0003
    if rain then factor = factor * 1.15 end
    if fog then factor = factor * 1.10 end
  elseif core_environment and core_environment.getState then
    local ok, env = pcall(core_environment.getState)
    if ok and type(env) == 'table' then
      if (tonumber(env.numOfDrops) or 0) > 0 then factor = factor * 1.15 end
      if (tonumber(env.fogDensity) or 0) > .0003 then factor = factor * 1.10 end
    end
  end
  return factor
end
local function quote(metres)
  local tier = metres > 30000 and 'Межгород'
    or (metres > 12000 and 'Бизнес' or (metres > 4500 and 'Комфорт' or 'Эконом'))
  local rate = tier == 'Межгород' and 92 or (tier == 'Бизнес' and 76 or (tier == 'Комфорт' and 55 or 38))
  local fare = math.max(180, round(metres * rate / 1000 + 90))
  return tier, fare
end
local function snapshot()
  return {
    version = VERSION, balance = state.balance, totalEarned = state.totalEarned,
    totalDistance = state.totalDistance, trips = state.trips, ratingSum = state.ratingSum,
    ratingCount = state.ratingCount, bestFare = state.bestFare, nextId = state.nextId
  }
end
local function save()
  if jsonWriteFile then pcall(jsonWriteFile, SAVE, snapshot(), true) end
end
local function load()
  if not jsonReadFile then return end
  local ok, data = pcall(jsonReadFile, SAVE)
  if not ok or type(data) ~= 'table' or (data.version ~= 1 and data.version ~= VERSION) then return end
  for _, k in ipairs({'balance','totalEarned','totalDistance','trips','ratingSum','ratingCount','bestFare','nextId'}) do
    if finite(data[k]) then state[k] = math.max(0, data[k]) end
  end
end
local function emit(eventName, extra)
  local sound = SOUND[eventName]
  if sound and Engine and Engine.Audio and Engine.Audio.playOnce then
    pcall(Engine.Audio.playOnce, 'AudioGui', sound)
  end
  if not (guihooks and guihooks.trigger) then return end
  local payload = {
    online = state.online, phase = state.phase, orders = state.orders, active = state.active,
    balance = state.balance, totalEarned = state.totalEarned, totalDistance = state.totalDistance,
    trips = state.trips, averageRating = state.ratingCount > 0 and state.ratingSum / state.ratingCount or 5,
    bestFare = state.bestFare, demand = state.demand, event = eventName
  }
  if extra then for k, v in pairs(extra) do payload[k] = v end end
  guihooks.trigger('EarthNGTaxi', payload)
end
local function usableLabel(value)
  if type(value) ~= 'string' or value == '' then return nil end
  value = value:gsub('^%s+', '')
  if value == '' then return nil end
  -- Count UTF-8 leading bytes so a single non-ASCII character is rejected too.
  local chars = 0
  for i = 1, #value do
    local b = value:byte(i)
    if b < 128 or b >= 192 then chars = chars + 1 end
  end
  if chars < 2 then return nil end
  return value
end
local function eligible(p)
  return type(p) == 'table' and finite(p.x) and finite(p.y)
    and (p.kind == 'pin' or p.kind == 'fuel' or p.kind == 'venue'
      or p.kind == 'shop' or p.kind == 'service')
end
local function mappedLabel(point, native)
  local base = usableLabel(point.label) or 'Точка на карте'
  if not (native and native.featuresAt) then return base end
  local hits = safeCall(native.featuresAt, point.x, point.y, 60)
  local street
  for _, hit in ipairs(hits or {}) do
    local feature = hit.feature
    local tags = feature and feature.tags
    if type(tags) == 'table' then
      if hit.kind == 'buildings' then
        local road = tags['addr:street'] or tags['addr:place']
        local number = tags['addr:housenumber']
        local city = tags['addr:city'] or tags['addr:town'] or tags['addr:village']
          or tags['addr:municipality']
        local postcode = tags['addr:postcode']
        if road and number then
          local address = tostring(road) .. ' ' .. tostring(number)
          if city then address = address .. ', ' .. tostring(city) end
          if postcode then address = address .. ', ' .. tostring(postcode) end
          return address
        elseif road and not street then
          street = tostring(road)
          if city then street = street .. ', ' .. tostring(city) end
        end
      elseif hit.kind == 'roads' and not street then
        street = tags.name or tags['name:uk'] or tags['name:en'] or tags.ref
      end
    end
  end
  if street then
    if base == 'Точка на карте' or base == 'АЗС' or base == 'Общественное место'
        or base == 'Магазин' or base == 'Автосервис' then
      return base .. ' · ' .. tostring(street)
    end
    return base .. ' · ' .. tostring(street)
  end
  return base
end

local function uniquePoints(pois, native)
  local out, seen = {}, {}
  for _, p in ipairs(pois or {}) do
    if eligible(p) then
      local key = tostring(p.id or (math.floor(p.x) .. ':' .. math.floor(p.y)))
      if not seen[key] then
        local lat, lon
        if finite(p.lat) and finite(p.lon) then lat, lon = p.lat, p.lon
        else lat, lon = safeCall(native.toGeo, p.x, p.y) end
        if finite(lat) and finite(lon) then
          seen[key] = true
          out[#out + 1] = {raw = p, x = p.x, y = p.y, lat = lat, lon = lon, label = poiLabel(p), key = key}
        end
      end
    end
  end
  return out
end
local function mappedSpeedLimit(native, p)
  if not (native and native.featuresAt) then return nil end
  local hits = safeCall(native.featuresAt, p.x, p.y, 35)
  for _, hit in ipairs(hits or {}) do
    if hit.kind == 'roads' then
      local tags = hit.feature and hit.feature.tags
      local raw = tags and (tags.maxspeed or tags['maxspeed:forward'])
      if raw then
        local value = tostring(raw)
        local kmh = tonumber(value:match('[%d%.]+'))
        if kmh and kmh > 0 then
          if value:find('mph', 1, true) then kmh = kmh * 1.609344 end
          return kmh / 3.6
        end
      end
    end
  end
  return nil
end

local function buildOrders(pos, pois, native, weather)
  if not state.online or state.active or type(pois) ~= 'table' or not native or not native.toGeo then return end
  local points = uniquePoints(pois, native)
  local pickups, destinations = {}, {}
  for _, p in ipairs(points) do
    local d = distance(pos, p)
    if d >= 100 and d <= 5000 then pickups[#pickups + 1] = {point = p, gap = d} end
    if d >= 350 and d <= 120000 then destinations[#destinations + 1] = p end
  end
  table.sort(pickups, function(a, b) return a.gap < b.gap end)
  if #pickups == 0 or #destinations < 2 then state.orders = {}; return end
  local orders, usedDest, factor = {}, {}, demandFactor(weather)
  -- Offer a spread of real route lengths: local, city, long city and intercity.
  -- Bounds account for the 1.22 road-detour estimate used in the displayed quote.
  local bands = {{1200, 3600}, {3600, 9800}, {9800, 24500}, {24500, 120000}, {1200, 120000}}
  local pickupLimit = math.min(#pickups, 8)
  for pi = 1, pickupLimit do
    local pickup = pickups[pi].point
    local band = bands[math.min(pi, #bands)]
    local choices, fallback = {}, {}
    for _, dest in ipairs(destinations) do
      if dest.key ~= pickup.key and not usedDest[dest.key] then
        local metres = distance(pickup, dest)
        if metres >= 1200 and metres <= 120000 then
          local choice = {point = dest, metres = metres}
          fallback[#fallback + 1] = choice
          if metres >= band[1] and metres <= band[2] then choices[#choices + 1] = choice end
        end
      end
    end
    if #choices == 0 then choices = fallback end
    table.sort(choices, function(a, b)
      if band[1] == 1200 and band[2] == 120000 then return a.metres < b.metres end
      local centre = (band[1] + band[2]) / 2
      return math.abs(a.metres - centre) < math.abs(b.metres - centre)
    end)
    local choice = choices[1]
    if choice then
      local dest = choice.point
      usedDest[dest.key] = true
      local estimate = choice.metres * 1.22 -- display estimate; final fare is recalculated from road route
      local tier, base = quote(estimate)
      orders[#orders + 1] = {
        id = state.nextId, label = mappedLabel(dest, native), pickupLabel = mappedLabel(pickup, native),
        x = pickup.x, y = pickup.y, lat = pickup.lat, lon = pickup.lon,
        destX = dest.x, destY = dest.y, destLat = dest.lat, destLon = dest.lon,
        distance = round(estimate), tier = tier, fare = round(base * factor),
        sourceId = pickup.key .. '>' .. dest.key, pickupGap = round(pickups[pi].gap), demand = factor
      }
      state.nextId = state.nextId + 1
    end
    if #orders >= 5 then break end
  end
  state.orders, state.demand = orders, factor
end
function M.load() load(); emit() end
function M.setOnline(on)
  state.online = on == true
  if state.online then
    state.phase = state.active and state.phase or 'dispatch'
    state.lastAt = 0
  elseif not state.active then
    state.phase, state.orders, state.ordersAt = 'offline', {}, nil
  end
  emit(state.online and 'online' or 'offline')
  return state.online
end
function M.accept(id, pos, navigator, native, lang)
  if not state.online or state.active then return false end
  local order
  for _, o in ipairs(state.orders) do if o.id == tonumber(id) then order = o; break end end
  if not order or not (navigator and navigator.setDestination and native and native.localPoint) then return false end
  local x, y = safeCall(native.localPoint, order.lat, order.lon)
  local car = pos and pos()
  if not (finite(x) and finite(y) and car) then return false end
  navigator.setDestination(x, y, order.lat, order.lon, car, lang or 'uk')
  state.active = {
    order = order, phase = 'pickup', started = nil, startX = car.x, startY = car.y,
    distance = 0, damage = 0, speeding = 0, hardBrakes = 0,
    lastX = car.x, lastY = car.y, lastSpeed = 0, stopped = 0
  }
  state.phase, state.orders, state.ordersAt = 'pickup', {}, nil
  emit('accepted')
  return true
end
function M.cancel(navigator)
  if not state.active then return false end
  state.active = nil
  state.phase = state.online and 'dispatch' or 'offline'
  if navigator and navigator.clear then navigator.clear() end
  emit('cancelled')
  return true
end
function M.startRide(pos, navigator, native, lang)
  local a = state.active
  if not a or a.phase ~= 'pickup' or not (pos and navigator and native) then return false end
  local car = pos()
  local x, y = safeCall(native.localPoint, a.order.destLat, a.order.destLon)
  if not (car and finite(x) and finite(y)) then return false end
  navigator.setDestination(x, y, a.order.destLat, a.order.destLon, car, lang or 'uk')
  a.phase, a.started, a.lastX, a.lastY = 'ride', os.clock(), car.x, car.y
  state.phase = 'ride'
  emit('passenger_boarded')
  return true
end
function M.recordDamage(amount)
  local a = state.active
  if not a or a.phase ~= 'ride' then return false end
  amount = finite(amount) and math.max(0, amount) or 1
  a.damage = a.damage + amount
  emit('collision')
  return true
end
function M.finishRide(navigator)
  local a = state.active
  if not a or a.phase ~= 'ride' then return false end
  local o = a.order
  local penalty = math.min(3, a.damage * .12) + math.min(1.5, a.speeding * .025)
    + math.min(.8, a.hardBrakes * .08)
  local rating = math.max(1, math.min(5, 5 - penalty))
  local cleanBonus = rating >= 4.7 and round(o.fare * .15) or 0
  local tip = rating >= 4.5 and round(o.fare * (.05 + math.random() * .15)) or 0
  local fare = o.fare + cleanBonus + tip
  state.balance, state.totalEarned = state.balance + fare, state.totalEarned + fare
  state.totalDistance, state.trips = state.totalDistance + a.distance, state.trips + 1
  state.ratingSum, state.ratingCount = state.ratingSum + rating, state.ratingCount + 1
  state.bestFare = math.max(state.bestFare, fare)
  state.active, state.phase = nil, state.online and 'dispatch' or 'offline'
  if navigator and navigator.clear then pcall(navigator.clear) end
  save()
  local review = rating >= 4.8 and 'Отличная поездка, спасибо за аккуратное вождение!'
    or (rating >= 4.2 and 'Хорошая поездка. Клиент доволен.'
    or (rating >= 3.2 and 'Неплохо, но поездка могла быть комфортнее.'
    or 'Клиент недоволен поездкой.'))
  state.lastTrip = {fare = fare, baseFare = o.fare, rating = rating, tip = tip,
    cleanBonus = cleanBonus, destination = o.label, pickup = o.pickupLabel, distance = a.distance,
    review = review}
  emit('paid', {lastTrip = state.lastTrip})
  return fare, rating
end
function M.step(pos, velocity, dt, now, pois, native, navigator, lang, weather)
  if not pos then return end
  local p = pos()
  if not p then return end
  dt = finite(dt) and math.max(0, math.min(dt, .25)) or 0
  local a = state.active
  if a then
    if a.phase == 'pickup' then
      local navState = navigator and navigator.info and navigator.info() or nil
      if navState == 'nograph' or navState == 'noroad' or navState == 'noroute' or navState == 'far' or navState == 'error' then
        M.cancel(navigator)
        emit('route_failed')
      elseif navState == 'arrived' and (not velocity or velocity:length() < 1.5) then
        a.stopped = a.stopped + dt
        if a.stopped >= 3 then M.startRide(pos, navigator, native, lang) end
      else
        a.stopped = 0
      end
    elseif a.phase == 'ride' then
      local dx, dy = p.x - a.lastX, p.y - a.lastY
      local moved = math.sqrt(dx * dx + dy * dy)
      if moved < 80 then a.distance = a.distance + moved end
      local speed = velocity and velocity:length() or 0
      if not a.limitAt or (now or 0) >= a.limitAt then
        a.speedLimit = mappedSpeedLimit(native, p)
        a.limitAt = (now or 0) + 1
      end
      if a.speedLimit and speed > a.speedLimit + 1.4 then a.speeding = a.speeding + dt end
      local deceleration = dt > 0 and (a.lastSpeed - speed) / dt or 0
      local hardBraking = deceleration > 4.5 and a.lastSpeed > 5
      if hardBraking and not a.braking then a.hardBrakes = a.hardBrakes + 1 end
      a.braking = hardBraking
      a.lastX, a.lastY, a.lastSpeed = p.x, p.y, speed
      if navigator and navigator.info then
        local navState, route = navigator.info()
        if route and route.cum and #route.cum > 0 and not a.roadQuote then
          local roadDistance = route.cum[#route.cum]
          a.order.distance = round(roadDistance)
          a.order.tier, a.order.fare = quote(roadDistance)
          a.order.fare = round(a.order.fare * (a.order.demand or 1))
          a.roadQuote = true
          emit('route_ready')
        end
        -- The navigator snaps destinations to the road graph, so its arrival point can
        -- legitimately be more than 45 m from the original POI/building centroid.
        -- Latch arrival before the navigator expires its short-lived 'arrived' state.
        if navState == 'arrived' then a.routeCompleted = true end
        if a.routeCompleted and speed < 1.5 then
          a.finishStopped = (a.finishStopped or 0) + dt
        else
          a.finishStopped = 0
        end
        if a.finishStopped >= 2 then M.finishRide(navigator) end
      end
    end
    if state.active == a and (not a.uiAt or (now or 0) >= a.uiAt) then
      a.uiAt = (now or 0) + 1
      emit('progress')
    end
  elseif state.online and (#state.orders == 0 or (now or 0) - (state.ordersAt or 0) > 90)
      and (now or 0) - state.lastAt > 18 then
    state.lastAt = now or 0
    local list = type(pois) == 'function' and safeCall(pois) or pois
    buildOrders(p, list, native, weather)
    state.ordersAt = now or 0
    emit(#state.orders > 0 and 'new_order' or 'dispatch')
  end
end
function M.status()
  return {
    online = state.online, phase = state.phase, orders = state.orders, active = state.active,
    balance = state.balance, totalEarned = state.totalEarned, totalDistance = state.totalDistance,
    trips = state.trips, averageRating = state.ratingCount > 0 and state.ratingSum / state.ratingCount or 5,
    bestFare = state.bestFare, demand = state.demand, lastTrip = state.lastTrip
  }
end
return M
, '')
  -- Ignore one-character OSM names (often refs or malformed labels), not real place names.
  local chars = value:gsub('[%z\1-\127]', ''):gsub('[\128-\191]', '')
  local count = #value - #value:gsub('[\128-\191]', '')
  if #value < 3 or (count == 0 and #value == 1) then return nil end
  return value
end
local function poiLabel(p)
  local label = usableLabel(p.label) or usableLabel(p.name) or usableLabel(p.brand)
  if label then return label end
  local names = {
    fuel = 'АЗС', venue = 'Общественное место', pin = 'Объект карты',
    shop = 'Магазин', service = 'Автосервис'
  }
  return names[p.kind] or 'Точка на карте'
end
local function eligible(p)
  return type(p) == 'table' and finite(p.x) and finite(p.y)
    and (p.kind == 'pin' or p.kind == 'fuel' or p.kind == 'venue'
      or p.kind == 'shop' or p.kind == 'service')
end
local function mappedLabel(point, native)
  local base = point.label or 'Точка на карте'
  if not (native and native.featuresAt) then return base end
  local hits = safeCall(native.featuresAt, point.x, point.y, 45)
  local street
  for _, hit in ipairs(hits or {}) do
    local feature = hit.feature
    local tags = feature and feature.tags
    if type(tags) == 'table' then
      if hit.kind == 'buildings' and tags['addr:housenumber'] then
        local road = tags['addr:street'] or tags['addr:place']
        if road then return tostring(road) .. ' ' .. tostring(tags['addr:housenumber']) end
        return tostring(tags['addr:housenumber']) .. ', ' .. base
      elseif hit.kind == 'roads' and not street then
        street = tags.name or tags['name:uk'] or tags['name:en'] or tags.ref
      end
    end
  end
  return street and (base .. ' · ' .. tostring(street)) or base
end

local function uniquePoints(pois, native)
  local out, seen = {}, {}
  for _, p in ipairs(pois or {}) do
    if eligible(p) then
      local key = tostring(p.id or (math.floor(p.x) .. ':' .. math.floor(p.y)))
      if not seen[key] then
        local lat, lon
        if finite(p.lat) and finite(p.lon) then lat, lon = p.lat, p.lon
        else lat, lon = safeCall(native.toGeo, p.x, p.y) end
        if finite(lat) and finite(lon) then
          seen[key] = true
          out[#out + 1] = {raw = p, x = p.x, y = p.y, lat = lat, lon = lon, label = poiLabel(p), key = key}
        end
      end
    end
  end
  return out
end
local function mappedSpeedLimit(native, p)
  if not (native and native.featuresAt) then return nil end
  local hits = safeCall(native.featuresAt, p.x, p.y, 35)
  for _, hit in ipairs(hits or {}) do
    if hit.kind == 'roads' then
      local tags = hit.feature and hit.feature.tags
      local raw = tags and (tags.maxspeed or tags['maxspeed:forward'])
      if raw then
        local value = tostring(raw)
        local kmh = tonumber(value:match('[%d%.]+'))
        if kmh and kmh > 0 then
          if value:find('mph', 1, true) then kmh = kmh * 1.609344 end
          return kmh / 3.6
        end
      end
    end
  end
  return nil
end

local function buildOrders(pos, pois, native, weather)
  if not state.online or state.active or type(pois) ~= 'table' or not native or not native.toGeo then return end
  local points = uniquePoints(pois, native)
  local pickups, destinations = {}, {}
  for _, p in ipairs(points) do
    local d = distance(pos, p)
    if d >= 100 and d <= 5000 then pickups[#pickups + 1] = {point = p, gap = d} end
    if d >= 350 and d <= 120000 then destinations[#destinations + 1] = p end
  end
  table.sort(pickups, function(a, b) return a.gap < b.gap end)
  if #pickups == 0 or #destinations < 2 then state.orders = {}; return end
  local orders, usedDest, factor = {}, {}, demandFactor(weather)
  -- Offer a spread of real route lengths: local, city, long city and intercity.
  -- Bounds account for the 1.22 road-detour estimate used in the displayed quote.
  local bands = {{1200, 3600}, {3600, 9800}, {9800, 24500}, {24500, 120000}, {1200, 120000}}
  local pickupLimit = math.min(#pickups, 8)
  for pi = 1, pickupLimit do
    local pickup = pickups[pi].point
    local band = bands[math.min(pi, #bands)]
    local choices, fallback = {}, {}
    for _, dest in ipairs(destinations) do
      if dest.key ~= pickup.key and not usedDest[dest.key] then
        local metres = distance(pickup, dest)
        if metres >= 1200 and metres <= 120000 then
          local choice = {point = dest, metres = metres}
          fallback[#fallback + 1] = choice
          if metres >= band[1] and metres <= band[2] then choices[#choices + 1] = choice end
        end
      end
    end
    if #choices == 0 then choices = fallback end
    table.sort(choices, function(a, b)
      if band[1] == 1200 and band[2] == 120000 then return a.metres < b.metres end
      local centre = (band[1] + band[2]) / 2
      return math.abs(a.metres - centre) < math.abs(b.metres - centre)
    end)
    local choice = choices[1]
    if choice then
      local dest = choice.point
      usedDest[dest.key] = true
      local estimate = choice.metres * 1.22 -- display estimate; final fare is recalculated from road route
      local tier, base = quote(estimate)
      orders[#orders + 1] = {
        id = state.nextId, label = mappedLabel(dest, native), pickupLabel = mappedLabel(pickup, native),
        x = pickup.x, y = pickup.y, lat = pickup.lat, lon = pickup.lon,
        destX = dest.x, destY = dest.y, destLat = dest.lat, destLon = dest.lon,
        distance = round(estimate), tier = tier, fare = round(base * factor),
        sourceId = pickup.key .. '>' .. dest.key, pickupGap = round(pickups[pi].gap), demand = factor
      }
      state.nextId = state.nextId + 1
    end
    if #orders >= 5 then break end
  end
  state.orders, state.demand = orders, factor
end
function M.load() load(); emit() end
function M.setOnline(on)
  state.online = on == true
  if state.online then
    state.phase = state.active and state.phase or 'dispatch'
    state.lastAt = 0
  elseif not state.active then
    state.phase, state.orders, state.ordersAt = 'offline', {}, nil
  end
  emit(state.online and 'online' or 'offline')
  return state.online
end
function M.accept(id, pos, navigator, native, lang)
  if not state.online or state.active then return false end
  local order
  for _, o in ipairs(state.orders) do if o.id == tonumber(id) then order = o; break end end
  if not order or not (navigator and navigator.setDestination and native and native.localPoint) then return false end
  local x, y = safeCall(native.localPoint, order.lat, order.lon)
  local car = pos and pos()
  if not (finite(x) and finite(y) and car) then return false end
  navigator.setDestination(x, y, order.lat, order.lon, car, lang or 'uk')
  state.active = {
    order = order, phase = 'pickup', started = nil, startX = car.x, startY = car.y,
    distance = 0, damage = 0, speeding = 0, hardBrakes = 0,
    lastX = car.x, lastY = car.y, lastSpeed = 0, stopped = 0
  }
  state.phase, state.orders, state.ordersAt = 'pickup', {}, nil
  emit('accepted')
  return true
end
function M.cancel(navigator)
  if not state.active then return false end
  state.active = nil
  state.phase = state.online and 'dispatch' or 'offline'
  if navigator and navigator.clear then navigator.clear() end
  emit('cancelled')
  return true
end
function M.startRide(pos, navigator, native, lang)
  local a = state.active
  if not a or a.phase ~= 'pickup' or not (pos and navigator and native) then return false end
  local car = pos()
  local x, y = safeCall(native.localPoint, a.order.destLat, a.order.destLon)
  if not (car and finite(x) and finite(y)) then return false end
  navigator.setDestination(x, y, a.order.destLat, a.order.destLon, car, lang or 'uk')
  a.phase, a.started, a.lastX, a.lastY = 'ride', os.clock(), car.x, car.y
  state.phase = 'ride'
  emit('passenger_boarded')
  return true
end
function M.recordDamage(amount)
  local a = state.active
  if not a or a.phase ~= 'ride' then return false end
  amount = finite(amount) and math.max(0, amount) or 1
  a.damage = a.damage + amount
  emit('collision')
  return true
end
function M.finishRide()
  local a = state.active
  if not a or a.phase ~= 'ride' then return false end
  local o = a.order
  local penalty = math.min(3, a.damage * .12) + math.min(1.5, a.speeding * .025)
    + math.min(.8, a.hardBrakes * .08)
  local rating = math.max(1, math.min(5, 5 - penalty))
  local cleanBonus = rating >= 4.7 and round(o.fare * .15) or 0
  local tip = rating >= 4.5 and round(o.fare * (.05 + math.random() * .15)) or 0
  local fare = o.fare + cleanBonus + tip
  state.balance, state.totalEarned = state.balance + fare, state.totalEarned + fare
  state.totalDistance, state.trips = state.totalDistance + a.distance, state.trips + 1
  state.ratingSum, state.ratingCount = state.ratingSum + rating, state.ratingCount + 1
  state.bestFare = math.max(state.bestFare, fare)
  state.active, state.phase = nil, state.online and 'dispatch' or 'offline'
  save()
  local review = rating >= 4.8 and 'Отличная поездка, спасибо за аккуратное вождение!'
    or (rating >= 4.2 and 'Хорошая поездка. Клиент доволен.'
    or (rating >= 3.2 and 'Неплохо, но поездка могла быть комфортнее.'
    or 'Клиент недоволен поездкой.'))
  state.lastTrip = {fare = fare, baseFare = o.fare, rating = rating, tip = tip,
    cleanBonus = cleanBonus, destination = o.label, pickup = o.pickupLabel, distance = a.distance,
    review = review}
  emit('paid', {lastTrip = state.lastTrip})
  return fare, rating
end
function M.step(pos, velocity, dt, now, pois, native, navigator, lang, weather)
  if not pos then return end
  local p = pos()
  if not p then return end
  dt = finite(dt) and math.max(0, math.min(dt, .25)) or 0
  local a = state.active
  if a then
    if a.phase == 'pickup' then
      local navState = navigator and navigator.info and navigator.info() or nil
      if navState == 'nograph' or navState == 'noroad' or navState == 'noroute' or navState == 'far' or navState == 'error' then
        M.cancel(navigator)
        emit('route_failed')
      elseif navState == 'arrived' and (not velocity or velocity:length() < 1.5) then
        a.stopped = a.stopped + dt
        if a.stopped >= 3 then M.startRide(pos, navigator, native, lang) end
      else
        a.stopped = 0
      end
    elseif a.phase == 'ride' then
      local dx, dy = p.x - a.lastX, p.y - a.lastY
      local moved = math.sqrt(dx * dx + dy * dy)
      if moved < 80 then a.distance = a.distance + moved end
      local speed = velocity and velocity:length() or 0
      if not a.limitAt or (now or 0) >= a.limitAt then
        a.speedLimit = mappedSpeedLimit(native, p)
        a.limitAt = (now or 0) + 1
      end
      if a.speedLimit and speed > a.speedLimit + 1.4 then a.speeding = a.speeding + dt end
      local deceleration = dt > 0 and (a.lastSpeed - speed) / dt or 0
      local hardBraking = deceleration > 4.5 and a.lastSpeed > 5
      if hardBraking and not a.braking then a.hardBrakes = a.hardBrakes + 1 end
      a.braking = hardBraking
      a.lastX, a.lastY, a.lastSpeed = p.x, p.y, speed
      if navigator and navigator.info then
        local navState, route = navigator.info()
        if route and route.cum and #route.cum > 0 and not a.roadQuote then
          local roadDistance = route.cum[#route.cum]
          a.order.distance = round(roadDistance)
          a.order.tier, a.order.fare = quote(roadDistance)
          a.order.fare = round(a.order.fare * (a.order.demand or 1))
          a.roadQuote = true
          emit('route_ready')
        end
        if navState == 'arrived' then a.routeCompleted = true end
        local nearDestination = distance(p, {x = a.order.destX, y = a.order.destY}) < 45
        if a.routeCompleted and nearDestination and speed < 1.5 then
          a.finishStopped = (a.finishStopped or 0) + dt
        else
          a.finishStopped = 0
        end
        if a.finishStopped >= 2 then M.finishRide() end
      end
    end
    if state.active == a and (not a.uiAt or (now or 0) >= a.uiAt) then
      a.uiAt = (now or 0) + 1
      emit('progress')
    end
  elseif state.online and (#state.orders == 0 or (now or 0) - (state.ordersAt or 0) > 90)
      and (now or 0) - state.lastAt > 18 then
    state.lastAt = now or 0
    local list = type(pois) == 'function' and safeCall(pois) or pois
    buildOrders(p, list, native, weather)
    state.ordersAt = now or 0
    emit(#state.orders > 0 and 'new_order' or 'dispatch')
  end
end
function M.status()
  return {
    online = state.online, phase = state.phase, orders = state.orders, active = state.active,
    balance = state.balance, totalEarned = state.totalEarned, totalDistance = state.totalDistance,
    trips = state.trips, averageRating = state.ratingCount > 0 and state.ratingSum / state.ratingCount or 5,
    bestFare = state.bestFare, demand = state.demand, lastTrip = state.lastTrip
  }
end
return M
