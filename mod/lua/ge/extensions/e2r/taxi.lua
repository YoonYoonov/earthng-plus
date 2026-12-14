-- EarthNG Taxi: persistent dispatch/economy state. World integration is deliberately injected
-- by world.lua; this module never owns or changes the planet's streaming/nav systems.
local M = {}
local SAVE = 'settings/earthng_taxi_save.json'
local VERSION = 1
local state = {
  online = false, phase = 'offline', orders = {}, active = nil,
  balance = 0, totalEarned = 0, totalDistance = 0, trips = 0,
  ratingSum = 0, ratingCount = 0, bestFare = 0, lastAt = 0,
  nextId = 1
}
local function finite(n) return type(n) == 'number' and n == n and n > -math.huge and n < math.huge end
local function round(n) return math.floor(n + .5) end
local function distance(a, b)
  local dx, dy = a.x - b.x, a.y - b.y
  return math.sqrt(dx * dx + dy * dy)
end
local function cleanNumber(v, fallback)
  return finite(v) and v or fallback
end
local function quote(metres)
  local tier = metres > 30000 and 'Межгород' or (metres > 12000 and 'Бизнес' or (metres > 4500 and 'Комфорт' or 'Эконом'))
  local rate = tier == 'Межгород' and 92 or (tier == 'Бизнес' and 76 or (tier == 'Комфорт' and 55 or 38))
  return tier, math.max(180, round(metres * rate / 1000 + 90))
end
local function snapshot()
  local s = {}
  for k, v in pairs(state) do
    if k ~= 'orders' and k ~= 'active' then s[k] = v end
  end
  s.version = VERSION
  return s
end
local function save()
  if jsonWriteFile then pcall(jsonWriteFile, SAVE, snapshot(), true) end
end
local function load()
  if not jsonReadFile then return end
  local ok, data = pcall(jsonReadFile, SAVE)
  if not ok or type(data) ~= 'table' or data.version ~= VERSION then return end
  for _, k in ipairs({'balance','totalEarned','totalDistance','trips','ratingSum','ratingCount','bestFare','nextId'}) do
    if finite(data[k]) then state[k] = data[k] end
  end
end
local function emit()
  if guihooks and guihooks.trigger then
    guihooks.trigger('EarthNGTaxi', {
      online = state.online, phase = state.phase, orders = state.orders, active = state.active,
      balance = state.balance, totalEarned = state.totalEarned, totalDistance = state.totalDistance,
      trips = state.trips, averageRating = state.ratingCount > 0 and state.ratingSum / state.ratingCount or 5,
      bestFare = state.bestFare
    })
  end
end
local function poiLabel(p)
  return p.label or p.name or p.brand or (p.cat and tostring(p.cat)) or 'Точка на карте'
end
local function eligible(p)
  return type(p) == 'table' and finite(p.x) and finite(p.y)
    and (p.label or p.name or p.brand or p.kind == 'pin' or p.kind == 'fuel' or p.kind == 'venue')
end
local function buildOrders(pos, pois, native)
  if not state.online or state.active or type(pois) ~= 'table' or not native then return end
  local candidates = {}
  for _, p in ipairs(pois) do
    if eligible(p) then
      local d = distance(pos, p)
      if d > 80 and d < 18000 then
        local lat, lon = native.toGeo(p.x, p.y)
        if lat and lon then candidates[#candidates + 1] = {p = p, d = d, lat = lat, lon = lon} end
      end
    end
  end
  table.sort(candidates, function(a,b) return a.d < b.d end)
  local pickup = candidates[1]
  if not pickup then state.orders = {}; return end
  local orders, used = {}, {}
  for i = 2, #candidates do
    local c = candidates[i]
    local tripDistance = distance(pickup.p, c.p)
    local key = tostring(c.p.id or (math.floor(c.p.x) .. ':' .. math.floor(c.p.y)))
    if not used[key] and tripDistance >= 1400 and tripDistance < 120000 then
      used[key] = true
      local tier, fare = quote(tripDistance)
      orders[#orders + 1] = {
        id = state.nextId, label = poiLabel(c.p), pickupLabel = poiLabel(pickup.p),
        x = pickup.p.x, y = pickup.p.y, lat = pickup.lat, lon = pickup.lon,
        destX = c.p.x, destY = c.p.y, destLat = c.lat, destLon = c.lon,
        distance = round(tripDistance), tier = tier, fare = fare, sourceId = key
      }
      state.nextId = state.nextId + 1
      if #orders >= 5 then break end
    end
  end
  state.orders = orders
end
function M.load() load() end
function M.setOnline(on)
  state.online = on == true
  if state.online then state.phase = state.active and state.phase or 'dispatch'
  else if not state.active then state.phase = 'offline' end end
  emit()
  return state.online
end
function M.accept(id, pos, navigator, native, lang)
  if not state.online or state.active then return false end
  local order
  for _, o in ipairs(state.orders) do if o.id == tonumber(id) then order = o break end end
  if not order or not (navigator and native and native.localPoint) then return false end
  local x, y = native.localPoint(order.lat, order.lon)
  if not x then return false end
  local car = pos()
  if not car then return false end
  navigator.setDestination(x, y, order.lat, order.lon, car, lang or 'uk')
  state.active = {order = order, phase = 'pickup', started = nil, startX = car.x, startY = car.y,
    distance = 0, damage = 0, speeding = 0, lastX = car.x, lastY = car.y, lastSpeed = 0}
  state.phase = 'pickup'
  state.orders = {}
  emit()
  return true
end
function M.cancel(navigator)
  if not state.active then return false end
  state.active = nil
  state.phase = state.online and 'dispatch' or 'offline'
  if navigator and navigator.clear then navigator.clear() end
  emit()
  return true
end
function M.startRide(pos, navigator, native, lang)
  local a = state.active
  if not a or a.phase ~= 'pickup' or not (pos and navigator and native) then return false end
  local car = pos()
  local x, y = native.localPoint(a.order.destLat, a.order.destLon)
  if not (car and x) then return false end
  navigator.setDestination(x, y, a.order.destLat, a.order.destLon, car, lang or 'uk')
  a.phase, a.started = 'ride', os.clock()
  a.lastX, a.lastY = car.x, car.y
  state.phase = 'ride'
  emit()
  return true
end
function M.finishRide()
  local a = state.active
  if not a or a.phase ~= 'ride' then return false end
  local o = a.order
  local rating = math.max(1, math.min(5, 5 - math.min(3, a.damage * .12) - math.min(1.5, a.speeding * .025)))
  local cleanBonus = rating >= 4.7 and round(o.fare * .15) or 0
  local fare = o.fare + cleanBonus
  state.balance, state.totalEarned = state.balance + fare, state.totalEarned + fare
  state.totalDistance, state.trips = state.totalDistance + a.distance, state.trips + 1
  state.ratingSum, state.ratingCount = state.ratingSum + rating, state.ratingCount + 1
  state.bestFare = math.max(state.bestFare, fare)
  state.active, state.phase = nil, state.online and 'dispatch' or 'offline'
  save()
  emit()
  return fare, rating
end
function M.step(pos, velocity, dt, now, pois, native, navigator, lang)
  if not pos then return end
  local p = pos()
  if not p then return end
  local a = state.active
  if a then
    if a.phase == 'pickup' then
      local navState = navigator and navigator.info and navigator.info() or nil
      if navState == 'arrived' and (not velocity or velocity:length() < 1.5) then
        a.stopped = (a.stopped or 0) + (dt or 0)
        if a.stopped >= 3 then M.startRide(pos, navigator, native, lang) end
      else a.stopped = 0 end
    elseif a.phase == 'ride' then
      local dx, dy = p.x - a.lastX, p.y - a.lastY
      local moved = math.sqrt(dx * dx + dy * dy)
      if moved < 80 then a.distance = a.distance + moved end
      local speed = velocity and velocity:length() or 0
      if speed > 16.67 then a.speeding = a.speeding + (dt or 0) end
      a.lastX, a.lastY, a.lastSpeed = p.x, p.y, speed
      if navigator and navigator.info then
        local navState, route = navigator.info()
        if route and route.cum and #route.cum > 0 and not a.roadQuote then
          a.order.distance = route.cum[#route.cum]
          a.order.tier, a.order.fare = quote(a.order.distance)
          a.roadQuote = true
          emit()
        end
        if navState == 'arrived' then M.finishRide() end
      end
    end
  elseif state.online and (now or 0) - state.lastAt > 18 then
    state.lastAt = now or 0
    local list = type(pois) == 'function' and pois() or pois\n    buildOrders(p, list, native)
    emit()
  end
end
function M.status()
  return {online = state.online, phase = state.phase, orders = state.orders, active = state.active,
    balance = state.balance, totalEarned = state.totalEarned, totalDistance = state.totalDistance,
    trips = state.trips, averageRating = state.ratingCount > 0 and state.ratingSum / state.ratingCount or 5,
    bestFare = state.bestFare}
end
return M
