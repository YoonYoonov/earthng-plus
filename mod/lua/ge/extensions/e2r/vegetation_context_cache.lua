-- Per-tile cache for evidence-gated vegetation context resolution.
-- This module owns no geographic lookup and has no dependency on generator.lua. A caller
-- supplies a stable tile key and a resolver that returns the provider's result.
local M = {}
local DEFAULT_LIMIT = 256
local MAX_LIMIT = 4096

local function clone(value, seen)
  if type(value) ~= 'table' then return value end
  seen = seen or {}
  if seen[value] then return seen[value] end
  local out = {}
  seen[value] = out
  for k, v in pairs(value) do
    out[clone(k, seen)] = clone(v, seen)
  end
  return out
end

local function validKey(value)
  return type(value) == 'string' and value ~= '' and not value:match('^%s*$')
end

local function limitOf(value)
  value = tonumber(value)
  if not value or value ~= value then return DEFAULT_LIMIT end
  value = math.floor(value)
  if value < 1 then return 1 end
  if value > MAX_LIMIT then return MAX_LIMIT end
  return value
end

function M.new(maxEntries)
  local limit = limitOf(maxEntries)
  local entries, count, clock = {}, 0, 0
  local hits, misses, failures = 0, 0, 0
  local self = {}

  local function touch(entry)
    clock = clock + 1
    entry.used = clock
  end

  local function evict()
    if count < limit then return end
    local oldestKey, oldestUse
    for key, entry in pairs(entries) do
      if entry.state == 'ready' and (not oldestUse or entry.used < oldestUse) then
        oldestKey, oldestUse = key, entry.used
      end
    end
    if oldestKey then
      entries[oldestKey] = nil
      count = count - 1
    end
  end

  function self:resolve(tileKey, resolver)
    if not validKey(tileKey) then
      return {status = 'unresolved', reason = 'invalid_tile_cache_key'}
    end
    if type(resolver) ~= 'function' then
      return {status = 'unresolved', reason = 'invalid_context_resolver'}
    end

    local cached = entries[tileKey]
    if cached then
      if cached.state == 'loading' then
        return {status = 'unresolved', reason = 'context_cache_reentrant_load'}
      end
      hits = hits + 1
      touch(cached)
      return clone(cached.value)
    end

    misses = misses + 1
    entries[tileKey] = {state = 'loading'}
    local ok, result = pcall(resolver)
    local validResult = ok and type(result) == 'table'
        and (result.status == 'resolved' or result.status == 'unresolved')
    if validResult and result.status == 'resolved' then
      validResult = type(result.context) == 'table'
    elseif validResult and result.status == 'unresolved' then
      validResult = validKey(result.reason)
    end
    if not validResult then
      entries[tileKey] = nil
      failures = failures + 1
      return {status = 'unresolved', reason = ok and 'invalid_context_resolver_result' or 'context_resolver_error'}
    end

    evict()
    local entry = {state = 'ready', value = clone(result)}
    touch(entry)
    entries[tileKey] = entry
    count = count + 1
    return clone(entry.value)
  end

  function self:invalidate(tileKey)
    if not validKey(tileKey) then return false end
    local entry = entries[tileKey]
    if not entry or entry.state ~= 'ready' then return false end
    entries[tileKey] = nil
    count = math.max(0, count - 1)
    return true
  end

  function self:clear()
    entries = {}
    count = 0
    clock = 0
  end

  function self:stats()
    return {
      entries = count,
      limit = limit,
      hits = hits,
      misses = misses,
      failures = failures,
    }
  end

  return self
end

M.DEFAULT_LIMIT = DEFAULT_LIMIT
M.MAX_LIMIT = MAX_LIMIT
return M
