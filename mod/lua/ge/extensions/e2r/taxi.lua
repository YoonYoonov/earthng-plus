-- EarthNG Taxi: dispatch, road navigation hand-off, ride scoring and persistent economy.
-- POIs are the actual OSM-backed records produced by generator.lua; no fabricated addresses.
local M = {}
local SAVE = 'settings/earthng_taxi_save.json'
local VERSION = 3
local SOUND = {
  new_order = 'event:UI_Checkpoint',
  passenger_boarded = 'event:UI_CountdownGo',
  paid = 'event:UI_Countdown1'
}
local state = {
  online = false, phase = 'offline', orders = {}, active = nil,
  balance = 0, totalEarned = 0, totalDistance = 0, trips = 0,
  ratingSum = 0, ratingCount = 0, bestFare = 0, lastAt = 0, nextId = 1,
  demand = 1, waitEnabled = false, reviews = {},
  finance = {savings = 0, loan = 0, loanRate = 0.10, taxMode = 'self', insurance = false,
    licenses = {}, commissionUntil = 0, plusOrders = 0, transactions = {}, products = {},
    lastGameHour = nil, interestRate = 0.004, gameHours = 0, insuranceUntilHour = 0, insuranceNotified = false}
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
local function careerQuote(metres)
  local tier = metres > 30000 and 'Межгород'
    or (metres > 18000 and 'Бизнес' or (metres > 9000 and 'Комфорт+' or (metres > 4500 and 'Комфорт' or 'Эконом')))
  local f = state.finance.licenses
  if tier == 'Межгород' and not f.vip then tier = f.business and 'Бизнес' or (f.comfortPlus and 'Комфорт+' or (f.comfort and 'Комфорт' or 'Эконом')) end
  if tier == 'Бизнес' and not f.business then tier = f.comfortPlus and 'Комфорт+' or (f.comfort and 'Комфорт' or 'Эконом') end
  if tier == 'Комфорт+' and not f.comfortPlus then tier = f.comfort and 'Комфорт' or 'Эконом' end
  if tier == 'Комфорт' and not f.comfort then tier = 'Эконом' end
  local rate = tier == 'Межгород' and 92 or (tier == 'Бизнес' and 76 or (tier == 'Комфорт+' and 65 or (tier == 'Комфорт' and 55 or 38)))
  return tier, math.max(180, round(metres * rate / 1000 + 90))
end
local function snapshot()
  return {
    version = VERSION, balance = state.balance, totalEarned = state.totalEarned,
    waitEnabled = state.waitEnabled, reviews = state.reviews,
    totalDistance = state.totalDistance, trips = state.trips, ratingSum = state.ratingSum,
    ratingCount = state.ratingCount, bestFare = state.bestFare, nextId = state.nextId,
    finance = state.finance
  }
end
local function save()
  if jsonWriteFile then pcall(jsonWriteFile, SAVE, snapshot(), true) end
end
local function load()
  if not jsonReadFile then return end
  local ok, data = pcall(jsonReadFile, SAVE)
  if not ok or type(data) ~= 'table' or (data.version ~= 1 and data.version ~= 2 and data.version ~= VERSION) then return end
  for _, k in ipairs({'balance','totalEarned','totalDistance','trips','ratingSum','ratingCount','bestFare','nextId'}) do
    if finite(data[k]) then state[k] = math.max(0, data[k]) end
  end
  state.waitEnabled = data.waitEnabled == true
  if type(data.reviews) == 'table' then
    state.reviews = data.reviews
    while #state.reviews > 20 do table.remove(state.reviews) end
  end
  if type(data.finance) == 'table' then
    local f = data.finance
    for _, k in ipairs({'savings','loan','interestRate','commissionUntil','plusOrders','lastGameHour','gameHours','insuranceUntilHour'}) do
      if finite(f[k]) then state.finance[k] = math.max(0, f[k]) end
    end
    if f.taxMode == 'self' or f.taxMode == 'company' then state.finance.taxMode = f.taxMode end
    state.finance.insurance = f.insurance == true
    state.finance.insuranceNotified = f.insuranceNotified == true
    if state.finance.insurance and state.finance.insuranceUntilHour <= 0 then state.finance.insuranceUntilHour = state.finance.gameHours + 168 end
    if type(f.licenses) == 'table' then state.finance.licenses = f.licenses end
    if type(f.products) == 'table' then state.finance.products = f.products end
    if type(f.transactions) == 'table' then state.finance.transactions = f.transactions end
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
    bestFare = state.bestFare, demand = state.demand, finance = state.finance,
    waitEnabled = state.waitEnabled, reviews = state.reviews, event = eventName
  }
  if extra then for k, v in pairs(extra) do payload[k] = v end end
  guihooks.trigger('EarthNGTaxi', payload)
end
local function usableLabel(value)
  if type(value) ~= 'string' or value == '' then return nil end
  value = value:gsub('^%s+', '')
  local last = #value
  while last > 0 and value:byte(last) <= 32 do last = last - 1 end
  value = value:sub(1, last)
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
  local base = usableLabel(point.label)
  if not (native and native.featuresAt) then return base or 'Адрес не указан' end
  local hits = safeCall(native.featuresAt, point.x, point.y, 60)
  local street, address
  -- featuresAt is nearest-first. Prefer the actual named business at this point,
  -- rather than the generic POI kind label such as 'Объект карты'.
  for _, hit in ipairs(hits or {}) do
    local feature = hit.feature
    local tags = feature and feature.tags
    if type(tags) == 'table' then
      if hit.kind == 'points' then
        local name = usableLabel(tags.name) or usableLabel(tags['name:uk'])
          or usableLabel(tags['name:en']) or usableLabel(tags.brand)
          or usableLabel(tags.operator)
        local isBusiness = tags.shop or tags.amenity or tags.tourism or tags.leisure
          or tags.office or tags.craft or tags.healthcare
        if name and isBusiness then return name end
      elseif hit.kind == 'buildings' then
        local road = usableLabel(tags['addr:street']) or usableLabel(tags['addr:place'])
        local number = usableLabel(tags['addr:housenumber'])
        local city = usableLabel(tags['addr:city']) or usableLabel(tags['addr:town'])
          or usableLabel(tags['addr:village']) or usableLabel(tags['addr:municipality'])
        local postcode = usableLabel(tags['addr:postcode'])
        if road and number then
          address = road .. ' ' .. number
          if city then address = address .. ', ' .. city end
          if postcode then address = address .. ', ' .. postcode end
          break
        elseif road and not street then
          street = road
          if city then street = street .. ', ' .. city end
        end
      elseif hit.kind == 'roads' and not street then
        street = usableLabel(tags.name) or usableLabel(tags['name:uk'])
          or usableLabel(tags['name:en']) or usableLabel(tags.ref)
      end
    end
  end
  if address then return address end
  if street then return street .. ' · без номера дома' end
  -- Keep a real POI label only as a last resort; never expose generic map labels.
  if base and base ~= 'Объект карты' and base ~= 'Точка на карте'
      and base ~= 'Общественное место' and base ~= 'Магазин' and base ~= 'АЗС'
      and base ~= 'Автосервис' then return base end
  local lat, lon = safeCall(native.toGeo, point.x, point.y)
  if finite(lat) and finite(lon) then
    return string.format('Локация %.5f, %.5f', lat, lon)
  end
  return 'Адрес не указан'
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
-- Taxi stops must be close to a genuinely drivable OSM road. POI centroids on
-- platforms, rail yards and pedestrian-only areas are not valid pickup/drop-off points.
local NON_DRIVING_HIGHWAYS = {
  footway = true, path = true, pedestrian = true, steps = true, cycleway = true,
  bridleway = true, corridor = true, platform = true, raceway = true,
  construction = true, proposed = true
}
local function roadAccessible(point, native)
  if not (native and native.featuresAt) then return false end
  local hits = safeCall(native.featuresAt, point.x, point.y, 18)
  for _, hit in ipairs(hits or {}) do
    if hit.kind == 'roads' and finite(hit.distance) and hit.distance <= 12 then
      local tags = hit.feature and hit.feature.tags
      local highway = tags and tags.highway
      if type(highway) == 'string' and not NON_DRIVING_HIGHWAYS[highway] then return true end
    end
  end
  return false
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
  local pickups, destinations, roadCache = {}, {}, {}
  for _, p in ipairs(points) do
    local d = distance(pos, p)
    if d >= 100 and d <= 5000 then pickups[#pickups + 1] = {point = p, gap = d} end
    if d >= 350 and d <= 120000 then destinations[#destinations + 1] = p end
  end
  table.sort(pickups, function(a, b) return a.gap < b.gap end)
  if #pickups == 0 or #destinations < 2 then state.orders = {}; return end
  local function hasRoad(p)
    local cached = roadCache[p.key]
    if cached == nil then cached = roadAccessible(p, native); roadCache[p.key] = cached end
    return cached
  end
  -- Keep only the nearest eight pickup candidates that have a nearby drivable road.
  -- This rejects station platforms, rail infrastructure and pedestrian-only plazas.
  local usablePickups = {}
  for _, candidate in ipairs(pickups) do
    if hasRoad(candidate.point) then
      usablePickups[#usablePickups + 1] = candidate
      if #usablePickups >= 8 then break end
    end
  end
  if #usablePickups == 0 then state.orders = {}; return end
  local orders, usedDest, factor = {}, {}, demandFactor(weather)
  -- Offer a spread of real route lengths: local, city, long city and intercity.
  -- Bounds account for the 1.22 road-detour estimate used in the displayed quote.
  local bands = {{1200, 3600}, {3600, 9800}, {9800, 24500}, {24500, 120000}, {1200, 120000}}
  local pickupLimit = #usablePickups
  for pi = 1, pickupLimit do
    local pickup = usablePickups[pi].point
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
    local function sortChoices(list)
      table.sort(list, function(a, b)
        if band[1] == 1200 and band[2] == 120000 then return a.metres < b.metres end
        local centre = (band[1] + band[2]) / 2
        return math.abs(a.metres - centre) < math.abs(b.metres - centre)
      end)
    end
    sortChoices(choices)
    sortChoices(fallback)
    -- Destination POIs can be far outside the currently loaded native feature window.
    -- featuresAt() only sees that local window, so using it to reject remote destinations
    -- silently removes every offer. Keep the road-access gate on pickups only; destinations
    -- are real OSM POIs and navigation remains guidance after boarding.
    local function firstDestination(list)
      return list[1]
    end
    local choice = firstDestination(choices) or firstDestination(fallback)
    if choice then
      local dest = choice.point
      usedDest[dest.key] = true
      local estimate = choice.metres * 1.22 -- display estimate; final fare is recalculated from road route
      local tier, base = careerQuote(estimate)
      orders[#orders + 1] = {
        id = state.nextId, label = mappedLabel(dest, native), pickupLabel = mappedLabel(pickup, native),
        x = pickup.x, y = pickup.y, lat = pickup.lat, lon = pickup.lon,
        destX = dest.x, destY = dest.y, destLat = dest.lat, destLon = dest.lon,
        distance = round(estimate), tier = tier, fare = round(base * factor),
        sourceId = pickup.key .. '>' .. dest.key, pickupGap = round(pickups[pi].gap), demand = factor,
        -- The pickup candidate reached this point only after roadAccessible() passed.
        pickupRoadValidated = true
      }
      state.nextId = state.nextId + 1
    end
    if #orders >= 5 then break end
  end
  state.orders, state.demand = orders, factor
end
function M.load() load(); emit() end
function M.setWaitEnabled(on)
  if state.online or state.active then return false end
  state.waitEnabled = on == true
  save()
  emit('settings')
  return true
end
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
    lastX = car.x, lastY = car.y, lastSpeed = 0, stopped = 0,
    boardingDuration = state.waitEnabled and math.random(3, 120) or 3,
    boardingElapsed = 0, boardingProgress = 0,
    pickupRoadValidated = order.pickupRoadValidated == true
  }
  state.phase, state.orders, state.ordersAt = 'pickup', {}, nil
  emit('accepted')
  return true
end
function M.cancel(navigator)
  if not state.active or state.active.phase == 'ride' then return false end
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
  if not car then return false end
  local x, y = safeCall(native.localPoint, a.order.destLat, a.order.destLon)
  -- The passenger is already aboard. A missing routing conversion must never
  -- turn boarding into a cancelled order; retain the destination's saved world point.
  if not (finite(x) and finite(y)) then x, y = a.order.destX, a.order.destY end
  if finite(x) and finite(y) and navigator.setDestination then
    pcall(navigator.setDestination, x, y, a.order.destLat, a.order.destLon, car, lang or 'uk')
  end
  a.waitingFee = state.waitEnabled and math.min(300, math.floor((a.boardingElapsed or 0) / 10) * 25) or 0
  a.boardingProgress = 1
  -- Boarding commits the order. Navigation is now guidance only, never a gate
  -- for starting, retaining, or paying for the ride.
  a.destinationRouting = nil
  a.pickupFallback, a.pickupRouteResolved, a.navigationUnavailable = nil, nil, nil
  a.phase, a.started, a.lastX, a.lastY = 'ride', os.clock(), car.x, car.y
  a.roadQuote = false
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

-- Passenger reviews: compact phrase banks form thousands of combinations without a huge
-- per-ride allocation. Each violation has its own concrete complaint pool.
local REVIEW = {
  goodOpen = {
    'Спасибо за поездку! ', 'Добрый вечер, водитель. ', 'Редко пишу отзывы, но тут надо. ',
    'Всё прошло отлично. ', 'Пять звёзд без вопросов. ', 'Ну что, ', 'Респект водителю. ',
    'Очень приятная поездка. ', 'Доехал спокойно и вовремя. ', 'За такую поездку не жалко чаевых. ',
    'Водитель, выручили! ', 'Нормально прокатились, '
  },
  goodCore = {
    'ехали плавно и без нервов.', 'дорога прошла комфортно, спасибо.',
    'аккуратное вождение, чистое впечатление.', 'даже пробки не испортили настроение.',
    'всё спокойно, музыка мысленно играла подходящая.', 'доехал и ничего не уронил, уже успех.',
    'водитель знает, что педаль газа не выключатель.', 'поездка лучше, чем мой сегодняшний день.',
    'вежливо, спокойно и по делу.', 'всё чётко, как будто так и задумано.',
    'спасибо, что не устроили ралли по городу.', 'приятный человек и уверенная езда.',
    'комфортно настолько, что я почти не смотрел на дорогу.', 'всё хорошо, даже придраться не к чему.',
    'водитель красавчик, но без лишнего пафоса.', 'доехали мягко, вещи и нервы целы.',
    'пять звёзд, и это не ошибка приложения.', 'очень достойный сервис.',
    'я обычно ворчу, но сегодня повода нет.', 'поездка огонь, в хорошем смысле.'
  },
  goodEnd = {
    ' Спасибо ещё раз!', ' Рекомендую.', ' Удачных смен!', ' Так держать.',
    ' Берегите себя.', ' Буду рад снова попасть к вам.', ''
  },
  badOpen = {
    'Хочу оставить отзыв. ', 'Вежливо замечу: ', 'Ну это было лишнее. ',
    'Пишу как есть. ', 'Без обид, но ', 'Я не эксперт, однако ', 'Пожалуйста, обратите внимание: ',
    'Слушайте, '
  },
  badEnd = {
    ' Больше так не надо.', ' Надеюсь, в следующий раз будет лучше.',
    ' Пассажиры вообще-то не груз в кузове.', ' Поездка запомнилась не с лучшей стороны.',
    ' Пожалуйста, аккуратнее.', ' Не рекомендую такой стиль езды.'
  },
  damage = {
    'произошло столкновение, и это было ощутимо.', 'машина получила удар во время поездки.',
    'вы задели препятствие, пассажиру было неприятно.', 'после удара стало тревожно.',
    'столкновение испортило всё впечатление.', 'было несколько неприятных ударов.',
    'вы не избежали аварийной ситуации.', 'машину тряхнуло от столкновения.',
    'хотелось бы доехать без контакта с окружающими объектами.', 'удар был совсем не к месту.',
    'поездка вышла с приключением, которого я не заказывал.', 'столкновение заставило меня напрячься.',
    'вы явно недооценили расстояние до препятствия.', 'после столкновения доверия стало меньше.',
    'было ощущение, что мы проверяем прочность кузова.', 'пожалуйста, следите за дорогой.',
    'удар получился довольно грубым.', 'мне не понравилось, как вы контролировали машину.',
    'не ожидал, что обычная поездка закончится таким контактом.', 'аккуратности в этот раз не хватило.'
  },
  speeding = {
    'вы заметно превышали скорость.', 'мы ехали быстрее разрешённого.',
    'скоростной режим вас, похоже, не интересовал.', 'на некоторых участках было слишком быстро.',
    'я не просил превращать поездку в гонку.', 'превышение скорости было постоянным.',
    'хотелось бы поменьше риска на дороге.', 'вы явно торопились сильнее пассажира.',
    'скорость была неуместной для городской улицы.', 'несколько раз было откровенно страшно.',
    'ограничения существуют не для украшения.', 'пожалуйста, смотрите на знаки скорости.',
    'мы ехали так, будто опаздываем на запуск ракеты.', 'скорость не добавила поездке комфорта.',
    'вы слишком часто выходили за лимит.', 'я предпочитаю доезжать, а не устанавливать рекорды.',
    'нарушение скоростного режима испортило впечатление.', 'не нужно так разгоняться с пассажиром.',
    'дорога не гоночный трек.', 'я бы предпочёл более спокойный темп.'
  },
  hardBrakes = {
    'вы очень резко тормозили.', 'торможения были слишком жёсткими.',
    'меня несколько раз бросило вперёд.', 'плавности при остановках совсем не хватило.',
    'каждый светофор ощущался как экстренная посадка самолёта.', 'вы тормозили в последний момент.',
    'резкие остановки были неприятны.', 'я едва удержал свои вещи из-за торможений.',
    'пожалуйста, начинайте тормозить заранее.', 'тормозная педаль у вас, кажется, без промежуточных режимов.',
    'несколько остановок вышли слишком грубыми.', 'поездка напоминала учебный полигон.',
    'комфорт пропадал при каждом резком торможении.', 'мне не понравились ваши манёвры перед остановками.',
    'вы слишком резко сбрасывали скорость.', 'сзади сидеть было совсем не комфортно.',
    'плавное торможение явно не ваш конёк сегодня.', 'я приехал, но чуть не приехал на переднее сиденье.',
    'нужно держать дистанцию и тормозить заранее.', 'резкие торможения испортили поездку.'
  }
}
local function choosePhrase(list)
  return list[math.random(#list)]
end
local function makeReview(violations)
  if #violations == 0 then
    return choosePhrase(REVIEW.goodOpen) .. choosePhrase(REVIEW.goodCore) .. choosePhrase(REVIEW.goodEnd)
  end
  local text = choosePhrase(REVIEW.badOpen)
  for i, violation in ipairs(violations) do
    if i > 1 then text = text .. ' Кроме того, ' end
    text = text .. choosePhrase(REVIEW[violation])
  end
  return text .. choosePhrase(REVIEW.badEnd)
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
  local waitingFee = state.waitEnabled and math.min(300, math.floor((a.boardingElapsed or 0) / 10) * 25) or 0
  local fare = o.fare + waitingFee + cleanBonus + tip
  local f = state.finance
  local taxRate = f.taxMode == 'company' and .06 or .04
  local tax = round(fare * taxRate)
  local commission = (os.time() < (f.commissionUntil or 0) or (f.plusOrders or 0) > 0) and 0 or round(fare * .15)
  if (f.plusOrders or 0) > 0 then f.plusOrders = f.plusOrders - 1 end
  local repayment = f.loan > 0 and math.min(f.loan, round(fare * f.loanRate)) or 0
  f.loan = math.max(0, f.loan - repayment)
  local net = math.max(0, fare - tax - commission - repayment)
  state.balance, state.totalEarned = state.balance + net, state.totalEarned + fare
  local function addTx(kind, label, amount)
    table.insert(f.transactions, 1, {kind=kind, label=label, amount=amount, balance=state.balance, at=os.time()})
    while #f.transactions > 80 do table.remove(f.transactions) end
  end
  addTx('income', 'Оплата заказа', fare)
  if tax > 0 then addTx('tax', 'Налог самозанятого', -tax) end
  if commission > 0 then addTx('fee', 'Комиссия агрегатора', -commission) end
  if repayment > 0 then addTx('loan', 'Погашение кредита', -repayment) end
  state.totalDistance, state.trips = state.totalDistance + a.distance, state.trips + 1
  state.ratingSum, state.ratingCount = state.ratingSum + rating, state.ratingCount + 1
  local violations = {}
  if a.damage > 0 then violations[#violations + 1] = 'damage' end
  if a.speeding > 0 then violations[#violations + 1] = 'speeding' end
  if a.hardBrakes > 0 then violations[#violations + 1] = 'hardBrakes' end
  local violationLabels = {damage = 'Столкновения', speeding = 'Превышение скорости', hardBrakes = 'Резкое торможение'}
  local violationText = {}
  for _, key in ipairs(violations) do violationText[#violationText + 1] = violationLabels[key] end
  local review = makeReview(violations)
  local reviewRecord = {pickup = o.pickupLabel, destination = o.label, rating = rating,
    violations = violationText, review = review, at = os.time(), waitingSeconds = math.floor(a.boardingElapsed or 0), waitingFee = waitingFee}
  table.insert(state.reviews, 1, reviewRecord)
  while #state.reviews > 20 do table.remove(state.reviews) end
  state.bestFare = math.max(state.bestFare, fare)
  state.active, state.phase = nil, state.online and 'dispatch' or 'offline'
  if navigator and navigator.clear then pcall(navigator.clear) end
  save()
  state.lastTrip = {fare = fare, grossFare = fare, netFare = net, tax = tax, commission = commission,
    repayment = repayment, baseFare = o.fare, rating = rating, tip = tip,
    cleanBonus = cleanBonus, waitingFee = waitingFee, waitingSeconds = math.floor(a.boardingElapsed or 0),
    violations = violationText, destination = o.label, pickup = o.pickupLabel, distance = a.distance,
    review = review}
  emit('paid', {lastTrip = state.lastTrip})
  return fare, rating
end
local financeTick
function M.step(pos, velocity, dt, now, pois, native, navigator, lang, weather)
  if not pos then return end
  local p = pos()
  if not p then return end
  financeTick()
  dt = finite(dt) and math.max(0, math.min(dt, .25)) or 0
  local a = state.active
  if a then
    if a.phase == 'pickup' then
      local navState, route
      if navigator and navigator.info then navState, route = navigator.info() end
      if a.destinationRouting then
        -- A destination is not accepted merely because a POI happens to sit near a mapped
        -- road. Require the installed routing graph to produce a real route and a nearby
        -- road-connected endpoint before the passenger is considered aboard.
        if navState == 'route' and route and type(route.points) == 'table' and #route.points >= 4 then
          local rx, ry = route.points[#route.points - 1], route.points[#route.points]
          local endpointGap = finite(route.destinationGap) and route.destinationGap
            or (finite(rx) and finite(ry) and distance({x = rx, y = ry}, {x = a.order.destX, y = a.order.destY}) or math.huge)
          -- The POI was already checked against a drivable road. The routing graph
          -- may snap to a junction node farther than 45 m along that same road.
          if finite(rx) and finite(ry) and endpointGap <= 2000 then
            a.order.destX, a.order.destY = rx, ry
            local lat, lon = safeCall(native.toGeo, rx, ry)
            if finite(lat) and finite(lon) then a.order.destLat, a.order.destLon = lat, lon end
            local roadDistance = route.cum and route.cum[#route.cum] or route.length
            if finite(roadDistance) and roadDistance > 0 then
              a.order.distance = round(roadDistance)
              a.order.tier, a.order.fare = careerQuote(roadDistance)
              a.order.fare = round(a.order.fare * (a.order.demand or 1))
              a.roadQuote = true
            end
            a.destinationRouting = nil
            a.phase, a.started, a.lastX, a.lastY = 'ride', os.clock(), p.x, p.y
            state.phase = 'ride'
            emit('passenger_boarded')
          else
            M.cancel(navigator)
            emit('route_failed')
            a = nil
          end
        elseif navState == 'nograph' or navState == 'noroad' or navState == 'noroute'
            or navState == 'far' or navState == 'error' then
          M.cancel(navigator)
          emit('route_failed')
          a = nil
        end
        if not a then return end
      else
        -- roadAccessible() has already confirmed a drivable road near this pickup.
        -- The routing graph can be absent, disconnected, or have sparse junction nodes;
        -- those are navigation failures, not reasons to delete an accepted order.
        local routeFailed = navState == 'nograph' or navState == 'noroad' or navState == 'noroute'
          or navState == 'far' or navState == 'error'
        if not a.pickupRouteResolved and (navState == 'searching' or navState == 'rerouting') then
          a.pickupSearchAt = a.pickupSearchAt or (now or 0)
          if (now or 0) - a.pickupSearchAt >= 30 then
            a.pickupFallback = true
            a.navigationUnavailable = 'search_timeout'
            a.pickupRouteResolved = true
          end
        end
        if not a.pickupRouteResolved then
          if (navState == 'route' or navState == 'arrived') and route and type(route.points) == 'table' and #route.points >= 4 then
            local rx, ry = route.points[#route.points - 1], route.points[#route.points]
            if finite(rx) and finite(ry) and distance({x = rx, y = ry}, a.order) <= 45 then
              a.order.x, a.order.y = rx, ry
              a.order.pickupRoadValidated = true
              a.pickupRoadValidated = true
              local lat, lon = safeCall(native.toGeo, rx, ry)
              if finite(lat) and finite(lon) then a.order.lat, a.order.lon = lat, lon end
            else
              -- Keep the road-validated POI as the pickup point. The radar will show a
              -- direct bearing when the graph's nearest junction is too far away.
              a.pickupFallback = true
              a.navigationUnavailable = 'pickup_snap_too_far'
            end
            a.pickupRouteResolved = true
          elseif routeFailed or navState == 'arrived' then
            a.pickupFallback = true
            a.navigationUnavailable = navState or 'arrived'
            a.pickupRouteResolved = true
          end
        end
        if routeFailed then
          a.pickupFallback = true
          a.navigationUnavailable = navState
        end

        if a.pickupFallback then
          -- Manual fallback: board only when the car is actually at the checked pickup
          -- location and stopped. A failed route can never trigger a phantom pickup.
          local speed = velocity and velocity:length() or 0
          local atPickup = distance(p, a.order) <= 35
          if state.waitEnabled then
            if atPickup and speed < 1.5 then
              if not a.boardingStartedAt then a.boardingStartedAt = os.time() end
              a.boardingElapsed = math.min(a.boardingDuration or 120,
                math.max(0, os.time() - a.boardingStartedAt))
              a.boardingProgress = (a.boardingDuration or 120) > 0
                and math.min(1, a.boardingElapsed / a.boardingDuration) or 1
              if a.boardingElapsed >= (a.boardingDuration or 120) then
                M.startRide(pos, navigator, native, lang)
              end
            else
              a.boardingStartedAt = nil
              a.boardingElapsed, a.boardingProgress, a.stopped = 0, 0, 0
            end
          else
            if atPickup and speed < 1.5 then
              a.stopped = a.stopped + dt
              if a.stopped >= 3 then M.startRide(pos, navigator, native, lang) end
            else
              a.stopped = 0
            end
          end
        else
          if navState == 'arrived' and not a.pickupRoadValidated then
            a.pickupFallback = true
            a.navigationUnavailable = 'arrived_without_pickup_validation'
          end
          if navState == 'arrived' and not a.pickupFallback and not state.waitEnabled then
            if not velocity or velocity:length() < 1.5 then
              a.stopped = a.stopped + dt
              if a.stopped >= 3 then M.startRide(pos, navigator, native, lang) end
            else
              a.stopped = 0
            end
          elseif navState ~= 'arrived' and not a.boardingStartedAt then
            a.stopped = 0
          end
          if state.waitEnabled then
            if navState == 'arrived' and not a.boardingStartedAt then
              a.boardingStartedAt = os.time()
            end
            if a.boardingStartedAt then
              a.boardingElapsed = math.min(a.boardingDuration or 120,
                math.max(0, os.time() - a.boardingStartedAt))
              a.boardingProgress = (a.boardingDuration or 120) > 0
                and math.min(1, a.boardingElapsed / a.boardingDuration) or 1
              if a.boardingElapsed >= (a.boardingDuration or 120)
                  and (not velocity or velocity:length() < 1.5) then
                M.startRide(pos, navigator, native, lang)
              end
            end
          end
        end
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
      -- Count only sustained emergency braking: over 8 m/s² (about 0.82 g),
      -- starting above 12 m/s (43 km/h), for at least 0.18 seconds.
      -- Hysteresis prevents small frame-to-frame speed fluctuations from
      -- repeatedly arming the same braking event.
      if deceleration > 8 and a.lastSpeed > 12 then
        a.hardBrakeCandidate = (a.hardBrakeCandidate or 0) + math.min(dt, 0.1)
        if a.hardBrakeCandidate >= 0.18 and not a.braking then
          a.hardBrakes = a.hardBrakes + 1
          a.braking = true
        end
      elseif deceleration < 3 then
        a.hardBrakeCandidate = 0
        a.braking = false
      else
        -- A sub-threshold frame breaks the sustained emergency-braking window.
        a.hardBrakeCandidate = 0
      end
      a.lastX, a.lastY, a.lastSpeed = p.x, p.y, speed
      if navigator and navigator.info then
        local navState, route = navigator.info()
        if route and route.cum and #route.cum > 0 and not a.roadQuote then
          local roadDistance = route.cum[#route.cum]
          a.order.distance = round(roadDistance)
          a.order.tier, a.order.fare = careerQuote(roadDistance)
          a.order.fare = round(a.order.fare * (a.order.demand or 1))
          a.roadQuote = true
          emit('route_ready')
        end
        -- The navigator snaps destinations to the road graph. Remember its actual arrival
        -- position instead of comparing against the POI/building centroid.
        if not a.routeCompleted
            and distance(p, {x = a.order.destX, y = a.order.destY}) <= 60 then
          -- Physical arrival is authoritative. Navigation may fail or be unavailable;
          -- once the passenger is aboard, reaching the saved destination completes the ride.
          a.routeCompleted, a.arrivalX, a.arrivalY = true, p.x, p.y
        end
        local atArrival = a.routeCompleted and distance(p, {x = a.arrivalX, y = a.arrivalY}) < 50
        if atArrival and speed < 1.5 then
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
local function gameHour()
  if core_environment and core_environment.getTimeOfDay then
    local ok, tod = pcall(core_environment.getTimeOfDay)
    if ok and type(tod) == 'table' and finite(tod.time) then return math.floor((tod.time * 24 + 12) % 24) end
  end
  return nil
end
financeTick = function()
  local h = gameHour()
  local f = state.finance
  if h == nil then return end
  if f.lastGameHour == nil then f.lastGameHour = h; return end
  if h ~= f.lastGameHour then
    local delta = (h - f.lastGameHour) % 24
    if delta > 0 then
      f.gameHours = (f.gameHours or 0) + delta
      if f.savings > 0 then
        local interest = round(f.savings * f.interestRate * delta)
        if interest > 0 then
          f.savings = f.savings + interest
          table.insert(f.transactions, 1, {kind='interest',label='Проценты по накопительному счёту',amount=interest,at=os.time()})
        end
      end
      if f.insurance and not f.insuranceNotified and f.insuranceUntilHour - f.gameHours <= 24 then
        f.insuranceNotified = true
        if guihooks and guihooks.trigger then guihooks.trigger('Message', {msg='ОСАГО скоро закончится. Продли полис в приложении Банка.', category='earthng_bank', icon='warning', ttl=8}) end
      end
      if f.insurance and f.gameHours >= f.insuranceUntilHour then
        f.insurance = false
        f.insuranceNotified = false
        if guihooks and guihooks.trigger then guihooks.trigger('Message', {msg='Срок действия ОСАГО истёк. Оформи новый полис в Банке.', category='earthng_bank', icon='warning', ttl=8}) end
      end
    end
    f.lastGameHour = h
    save()
    emit('finance')
  end
end
local function financeTx(kind, label, amount)
  local f = state.finance
  table.insert(f.transactions, 1, {kind=kind,label=label,amount=amount,balance=state.balance,at=os.time()})
  while #f.transactions > 80 do table.remove(f.transactions) end
end
function M.spend(amount, label)
  amount = math.floor(tonumber(amount) or 0)
  if amount <= 0 then return false, 'Некорректная сумма' end
  if state.balance < amount then return false, 'Недостаточно средств' end
  state.balance = state.balance - amount
  financeTx('purchase', label or 'Покупка', -amount)
  save(); emit('finance')
  return true
end
function M.refund(amount, label)
  amount = math.floor(tonumber(amount) or 0)
  if amount <= 0 then return false end
  state.balance = state.balance + amount
  financeTx('refund', label or 'Возврат средств', amount)
  save(); emit('finance')
  return true
end
function M.financeAction(action, value)
  local f = state.finance
  if type(value) == 'number' then value = math.floor(value) end
  if action == 'deposit' then
    local amount = math.floor(tonumber(value) or 0)
    if amount <= 0 or state.balance < amount then return false, 'Недостаточно средств' end
    state.balance, f.savings = state.balance - amount, f.savings + amount
    financeTx('transfer', 'Пополнение накопительного счёта', -amount); save()
  elseif action == 'withdraw' then
    local amount = math.floor(tonumber(value) or 0)
    if amount <= 0 or f.savings < amount then return false, 'Недостаточно средств на счёте' end
    f.savings, state.balance = f.savings - amount, state.balance + amount
    financeTx('transfer', 'Перевод с накопительного счёта', amount); save()
  elseif action == 'loan15' or action == 'loan50' then
    local amount = action == 'loan15' and 15000 or 50000
    if f.loan > 0 then return false, 'Сначала погаси текущий кредит' end
    f.loan, state.balance = amount, state.balance + amount
    financeTx('loan', 'Кредит наличными', amount); save()
  elseif action == 'taxSelf' or action == 'taxCompany' then
    f.taxMode = action == 'taxCompany' and 'company' or 'self'; save()
  elseif action == 'insurance' then
    if f.insurance then return false, 'ОСАГО уже оформлено' end
    if state.balance < 6000 then return false, 'Для ОСАГО нужно 6 000 ₽' end
    state.balance, f.insurance = state.balance - 6000, true
    f.insuranceUntilHour, f.insuranceNotified = (f.gameHours or 0) + 168, false
    financeTx('insurance', 'Полис ОСАГО · 7 игровых дней', -6000); save()
  elseif action == 'license' then
    local prices = {comfort=15000, comfortPlus=35000, business=80000, vip=120000}
    local key = tostring(value)
    local price = prices[key]
    if not price then return false, 'Неизвестная лицензия' end
    if f.licenses[key] then return false, 'Лицензия уже куплена' end
    local prerequisites = {comfortPlus='comfort', business='comfortPlus', vip='business'}
    local required = prerequisites[key]
    if required and not f.licenses[required] then return false, 'Сначала нужна лицензия: '..required end
    if state.balance < price then return false, 'Недостаточно средств' end
    state.balance, f.licenses[tostring(value)] = state.balance-price, true
    financeTx('license', 'Лицензия: '..tostring(value), -price); save()
  elseif action == 'commission1h' or action == 'commission3h' or action == 'commissionDay' then
    local price, seconds = action == 'commission1h' and 2500 or (action == 'commission3h' and 6000 or 15000),
      action == 'commission1h' and 3600 or (action == 'commission3h' and 10800 or 86400)
    if state.balance < price then return false, 'Недостаточно средств' end
    state.balance, f.commissionUntil = state.balance-price, math.max(os.time(), f.commissionUntil or 0)+seconds
    financeTx('subscription', 'Смена без комиссии', -price); save()
  elseif action == 'taxiPlus' then
    if state.balance < 5000 then return false, 'Недостаточно средств' end
    state.balance, f.plusOrders = state.balance-5000, 10
    financeTx('subscription', 'Такси Плюс · 10 заказов', -5000); save()
  else return false, 'Неизвестная операция' end
  emit('finance')
  return true
end
function M.hasActiveOrder() return state.active ~= nil end
function M.activeOrder() return state.active end

function M.status()
  financeTick()
  return {
    online = state.online, phase = state.phase, orders = state.orders, active = state.active,
    balance = state.balance, totalEarned = state.totalEarned, totalDistance = state.totalDistance,
    trips = state.trips, averageRating = state.ratingCount > 0 and state.ratingSum / state.ratingCount or 5,
    bestFare = state.bestFare, demand = state.demand, lastTrip = state.lastTrip, finance = state.finance,
    waitEnabled = state.waitEnabled, reviews = state.reviews
  }
end
return M
