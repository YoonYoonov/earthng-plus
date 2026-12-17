-- Streaming SHA-256 for LuaJIT/BeamNG.
-- Uses LuaJIT's 32-bit bit module; no native crypto or whole-file buffering required.
local M = {}

local ok, bit = pcall(require, 'bit')
if not ok or type(bit) ~= 'table' then
  local bit32ok, bit32lib = pcall(require, 'bit32')
  if bit32ok and type(bit32lib) == 'table' then bit = bit32lib end
end
if type(bit) ~= 'table' then
  function M.new()
    return nil, 'sha256_bit_library_unavailable'
  end
  return M
end

local band, bxor, bnot = bit.band, bit.bxor, bit.bnot
local rshift, ror = bit.rshift, bit.ror
if type(ror) ~= 'function' and type(bit.rrotate) == 'function' then ror = bit.rrotate end
if type(band) ~= 'function' or type(bxor) ~= 'function'
    or type(bnot) ~= 'function' or type(rshift) ~= 'function'
    or type(ror) ~= 'function' then
  function M.new()
    return nil, 'sha256_bit_operations_unavailable'
  end
  return M
end

local MOD = 4294967296
local HEX = '0123456789abcdef'
local K = {
  0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
  0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
  0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
  0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
  0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
  0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
  0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
  0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2,
}
local INITIAL = {
  0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,
  0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19,
}

local function u32(value)
  return value % MOD
end

local function pack32(value)
  value = u32(value)
  local a = math.floor(value / 16777216)
  local b = math.floor(value / 65536) % 256
  local c = math.floor(value / 256) % 256
  local d = value % 256
  return string.char(a, b, c, d)
end

local function unpack32(data, offset)
  local a, b, c, d = data:byte(offset, offset + 3)
  return ((a * 256 + b) * 256 + c) * 256 + d
end

local function processBlock(state, block)
  local w = {}
  for i = 1, 16 do w[i] = unpack32(block, (i - 1) * 4 + 1) end
  for i = 17, 64 do
    local x, y = w[i - 15], w[i - 2]
    local s0 = bxor(ror(x, 7), ror(x, 18), rshift(x, 3))
    local s1 = bxor(ror(y, 17), ror(y, 19), rshift(y, 10))
    w[i] = u32(w[i - 16] + s0 + w[i - 7] + s1)
  end

  local a,b,c,d,e,f,g,h =
    state[1],state[2],state[3],state[4],state[5],state[6],state[7],state[8]
  for i = 1, 64 do
    local sum1 = bxor(ror(e, 6), ror(e, 11), ror(e, 25))
    local choose = bxor(band(e, f), band(bnot(e), g))
    local t1 = u32(h + sum1 + choose + K[i] + w[i])
    local sum0 = bxor(ror(a, 2), ror(a, 13), ror(a, 22))
    local majority = bxor(band(a, b), band(a, c), band(b, c))
    local t2 = u32(sum0 + majority)
    h,g,f,e,d,c,b,a = g,f,e,u32(d + t1),c,b,a,u32(t1 + t2)
  end
  state[1] = u32(state[1] + a)
  state[2] = u32(state[2] + b)
  state[3] = u32(state[3] + c)
  state[4] = u32(state[4] + d)
  state[5] = u32(state[5] + e)
  state[6] = u32(state[6] + f)
  state[7] = u32(state[7] + g)
  state[8] = u32(state[8] + h)
end

function M.new()
  local state = {}
  for i = 1, 8 do state[i] = INITIAL[i] end
  local buffer, totalBytes, finalized = '', 0, false
  local context = {}

  function context:update(data)
    if finalized then return nil, 'sha256_already_finalized' end
    if type(data) ~= 'string' then return nil, 'sha256_input_must_be_string' end
    totalBytes = totalBytes + #data
    local input = buffer .. data
    local fullLength = #input - (#input % 64)
    for offset = 1, fullLength, 64 do
      processBlock(state, input:sub(offset, offset + 63))
    end
    buffer = input:sub(fullLength + 1)
    return true
  end

  function context:final()
    if finalized then return nil, 'sha256_already_finalized' end
    finalized = true
    local bitLength = totalBytes * 8
    local high = math.floor(bitLength / MOD)
    local low = bitLength % MOD
    local padLength = (56 - ((totalBytes + 1) % 64)) % 64
    local tail = buffer .. string.char(128) .. string.rep(string.char(0), padLength)
      .. pack32(high) .. pack32(low)
    for offset = 1, #tail, 64 do
      processBlock(state, tail:sub(offset, offset + 63))
    end
    local out = {}
    for i = 1, 8 do
      local value, digits = state[i], {}
      for digit = 8, 1, -1 do
        local nibble = value % 16
        digits[digit] = HEX:sub(nibble + 1, nibble + 1)
        value = math.floor(value / 16)
      end
      out[i] = table.concat(digits)
    end
    return table.concat(out)
  end

  return context
end

function M.digest(data)
  local context, err = M.new()
  if not context then return nil, err end
  local okUpdate, updateError = context:update(data)
  if not okUpdate then return nil, updateError end
  return context:final()
end

return M
