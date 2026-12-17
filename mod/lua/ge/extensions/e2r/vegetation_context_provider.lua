-- Validate externally derived habitat context before it reaches vegetation_context.resolve().
-- This module is an adapter contract, not a geographic classifier: it performs no lookups,
-- coordinate inference, climate inference, network access or terrain sampling.
local M = {}

local MIN_CONFIDENCE = 0.80
local VALUE_FIELDS = {
  communityKey = true, habitatKey = true, landUseKey = true,
  hydrologyKey = true, substrateKey = true, elevationBand = true, wetnessClass = true,
}
local EVIDENCE_DIMENSIONS = {
  community = true, habitat = true, landUse = true,
  hydrology = true, substrate = true, elevation = true, wetness = true,
}
local EVIDENCE_FIELDS = {
  value = true, sourceId = true, dataset = true, version = true,
  featureId = true, confidence = true, resolutionM = true,
}

local function onlyAllowedKeys(value, allowed)
  if type(value) ~= 'table' then return false end
  for key in pairs(value) do
    if type(key) ~= 'string' or not allowed[key] then return false end
  end
  return true
end

local function nonEmpty(value)
  return type(value) == 'string' and value ~= '' and not value:match('^%s*$')
end

local function finitePositive(value)
  return type(value) == 'number' and value == value
      and value > 0 and value < math.huge
end

local function evidenceValid(item, expectedValue)
  if type(item) ~= 'table' then return false, 'missing_evidence' end
  if not onlyAllowedKeys(item, EVIDENCE_FIELDS) then return false, 'invalid_evidence_fields' end
  for field in pairs(EVIDENCE_FIELDS) do
    if item[field] == nil then return false, 'missing_evidence_field_' .. field end
  end
  if not nonEmpty(item.value) or item.value ~= expectedValue then return false, 'evidence_value_mismatch' end
  if not nonEmpty(item.sourceId) then return false, 'missing_source_id' end
  if not nonEmpty(item.dataset) then return false, 'missing_dataset' end
  if not nonEmpty(item.version) then return false, 'missing_dataset_version' end
  if not nonEmpty(item.featureId) then return false, 'missing_feature_id' end
  local confidence = item.confidence
  if type(confidence) ~= 'number' or confidence ~= confidence
      or confidence < MIN_CONFIDENCE or confidence > 1 then
    return false, 'insufficient_confidence'
  end
  if not finitePositive(item.resolutionM) then return false, 'missing_source_resolution' end
  return true
end

local function requiredDimensions(habitatKey)
  local required = {'community', 'habitat', 'landUse'}

  -- Floodplain, riparian and seasonally inundated communities require an
  -- independently classified water regime; biome labels are not a substitute.
  if habitatKey == 'white_water_varzea' or habitatKey == 'black_water_igapo'
      or habitatKey == 'wetland' or habitatKey == 'seasonal_wetland'
      or habitatKey == 'riparian' or habitatKey == 'riparian_woodland'
      or habitatKey == 'wadi_corridor' or habitatKey == 'vernal_pool' then
    required[#required + 1] = 'hydrology'
  end

  -- These communities are strongly constrained by soil, geology, salinity
  -- or dune/rock substrate and must not be assigned from vegetation appearance alone.
  if habitatKey == 'white_sand_campina' or habitatKey == 'limestone_forest'
      or habitatKey == 'salt_desert_shrub' or habitatKey == 'gravel_rock_desert'
      or habitatKey == 'sand_desert' or habitatKey == 'saline_basin'
      or habitatKey == 'fynbos_heath' or habitatKey == 'renosterveld'
      or habitatKey == 'strandveld' or habitatKey == 'succulent_karoo_transition'
      or habitatKey == 'kwongan_heath' or habitatKey == 'saline_woodland_transition'
      or habitatKey == 'sclerophyllous_woodland' or habitatKey == 'matorral_scrub' then
    required[#required + 1] = 'substrate'
  end

  -- Elevation is a required independent dimension for montane and subalpine transitions.
  if habitatKey == 'montane_transition' or habitatKey == 'southwest_montane_transition'
      or habitatKey == 'montane_volcanic_transition' or habitatKey == 'subalpine_conifer_forest'
      or habitatKey == 'montane_shrub_woodland' or habitatKey == 'coastal_mountain_transition'
      or habitatKey == 'andean_transition' then
    required[#required + 1] = 'elevation'
  end
  return required
end

-- Input contract:
-- {
--   provider = {id, version},
--   values = {communityKey, habitatKey, landUseKey, ...optional context fields...},
--   evidence = {community = {...}, habitat = {...}, landUse = {...},
--               hydrology = {...}, substrate = {...}, elevation = {...}, wetness = {...}}
-- }
-- Each evidence record identifies a source dataset feature, version, confidence and resolution.
-- The returned context can be passed directly to vegetation_context.resolve().
function M.resolve(input)
  if type(input) ~= 'table' then return {status = 'unresolved', reason = 'invalid_provider_input'} end
  local provider = input.provider
  local values = input.values
  local evidence = input.evidence
  if type(provider) ~= 'table' or not nonEmpty(provider.id) or not nonEmpty(provider.version) then
    return {status = 'unresolved', reason = 'invalid_provider_identity'}
  end
  if type(values) ~= 'table' or type(evidence) ~= 'table' then
    return {status = 'unresolved', reason = 'missing_values_or_evidence'}
  end
  if not onlyAllowedKeys(values, VALUE_FIELDS) then
    return {status = 'unresolved', reason = 'invalid_context_value_fields'}
  end
  if not onlyAllowedKeys(evidence, EVIDENCE_DIMENSIONS) then
    return {status = 'unresolved', reason = 'invalid_context_evidence_dimensions'}
  end
  if not nonEmpty(values.communityKey) then return {status = 'unresolved', reason = 'missing_community'} end
  if not nonEmpty(values.habitatKey) then return {status = 'unresolved', reason = 'missing_habitat'} end
  if not nonEmpty(values.landUseKey) then return {status = 'unresolved', reason = 'missing_land_use'} end

  local provenance = {
    provider = {id = provider.id, version = provider.version},
    evidence = {},
  }
  local expectedValues = {
    community = values.communityKey,
    habitat = values.habitatKey,
    landUse = values.landUseKey,
    hydrology = values.hydrologyKey,
    substrate = values.substrateKey,
    elevation = values.elevationBand,
    wetness = values.wetnessClass,
  }
  local required = {}
  for _, dimension in ipairs(requiredDimensions(values.habitatKey)) do
    required[dimension] = true
  end
  local dimensionOrder = {
    'community', 'habitat', 'landUse', 'hydrology',
    'substrate', 'elevation', 'wetness',
  }
  for dimension in pairs(evidence) do
    if expectedValues[dimension] == nil then
      return {status = 'unresolved', reason = 'unpaired_' .. dimension .. '_evidence', dimension = dimension}
    end
  end
  for _, dimension in ipairs(dimensionOrder) do
    local expectedValue = expectedValues[dimension]
    local record = evidence[dimension]
    if required[dimension] or expectedValue ~= nil or record ~= nil then
      if not nonEmpty(expectedValue) then
        return {status = 'unresolved', reason = 'missing_' .. dimension .. '_value', dimension = dimension}
      end
      local ok, reason = evidenceValid(record, expectedValue)
      if not ok then
        return {status = 'unresolved', reason = dimension .. '_' .. reason, dimension = dimension}
      end
      provenance.evidence[dimension] = {
        value = record.value,
        sourceId = record.sourceId,
        dataset = record.dataset,
        version = record.version,
        featureId = record.featureId,
        confidence = record.confidence,
        resolutionM = record.resolutionM,
      }
    end
  end

  local context = {
    communityKey = values.communityKey,
    habitatKey = values.habitatKey,
    landUseKey = values.landUseKey,
    elevationBand = values.elevationBand,
    wetnessClass = values.wetnessClass,
    hydrologyKey = values.hydrologyKey,
    substrateKey = values.substrateKey,
    source = 'habitat_context_provider',
    confidence = 'evidence_gated',
    provenance = provenance,
  }
  return {status = 'resolved', context = context, provenance = provenance}
end

M.MIN_CONFIDENCE = MIN_CONFIDENCE
return M
