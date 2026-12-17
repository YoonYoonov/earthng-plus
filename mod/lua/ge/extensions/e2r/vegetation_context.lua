-- Resolve explicit ecological context into a community profile.
-- This module is deliberately data-source agnostic. It does not infer a community from
-- longitude, Köppen climate, an ecoregion label or a city/reference point. A caller must
-- provide an explicit communityKey and habitatKey from an independently validated resolver.
-- Until then, the caller keeps the existing vegetation selector unchanged.
local M = {}

local function key(value)
  if type(value) ~= 'string' or value == '' or value:match('^%s*  if type(source) ~= 'table' then return source end
  seen = seen or {}
  if seen[source] then return seen[source] end
  local out = {}
  seen[source] = out
  for k, v in pairs(source) do
    out[copy(k, seen)] = copy(v, seen)
  end
  return out
end

local function first(primary, fallback)
  if primary ~= nil then return primary end
  return fallback
end

-- Normalize the stable context contract. Unknown values stay nil; no geographic or
-- climatic guess is made here. source is a placement origin, not a land-use class.
function M.normalize(input)
  if type(input) ~= 'table' then return nil, 'invalid_context' end
  local authored = type(input.authored) == 'table' and input.authored or nil
  local ecoregionId = input.ecoregionId
  if ecoregionId ~= nil then
    if type(ecoregionId) ~= 'number' or ecoregionId ~= ecoregionId
        or ecoregionId == math.huge or ecoregionId == -math.huge
        or ecoregionId % 1 ~= 0 or ecoregionId < 1 or ecoregionId > 65535 then
      return nil, 'invalid_ecoregion_id'
    end
  end
  local ecoregionFeatureIndex = input.ecoregionFeatureIndex
  if ecoregionFeatureIndex ~= nil then
    if type(ecoregionFeatureIndex) ~= 'number' or ecoregionFeatureIndex ~= ecoregionFeatureIndex
        or ecoregionFeatureIndex == math.huge or ecoregionFeatureIndex == -math.huge
        or ecoregionFeatureIndex % 1 ~= 0
        or ecoregionFeatureIndex < 0 or ecoregionFeatureIndex > 4294967295 then
      return nil, 'invalid_ecoregion_feature_index'
    end
  end
  local ecoregionSourceSha256 = input.ecoregionSourceSha256
  if ecoregionSourceSha256 ~= nil and not validSha256(ecoregionSourceSha256) then
    return nil, 'invalid_ecoregion_source_fingerprint'
  end
  if (ecoregionFeatureIndex ~= nil or ecoregionSourceSha256 ~= nil)
      and (ecoregionId == nil or ecoregionFeatureIndex == nil
        or ecoregionSourceSha256 == nil) then
    return nil, 'incomplete_ecoregion_source_identity'
  end
  local context = {
    realm = key(input.realm),
    ecoregionId = ecoregionId,
    ecoregionFeatureIndex = ecoregionFeatureIndex,
    ecoregionSourceSha256 = ecoregionSourceSha256,
    ecoregionKey = key(input.ecoregionKey),
    biomeKey = key(input.biomeKey),
    communityKey = key(first(authored and authored.communityKey, input.communityKey)),
    habitatKey = key(first(authored and authored.habitatKey, input.habitatKey)),
    landUseKey = key(first(authored and authored.landUseKey, input.landUseKey)),
    climateGroup = key(input.climateGroup),
    climateClass = key(input.climateClass),
    elevationBand = key(input.elevationBand),
    wetnessClass = key(input.wetnessClass),
    hydrologyKey = key(input.hydrologyKey),
    substrateKey = key(input.substrateKey),
    disturbanceKey = key(input.disturbanceKey),
    source = key(input.source),
    confidence = key(input.confidence),
    provenance = copy(input.provenance),
    authored = authored ~= nil,
  }
  if not context.landUseKey then
    local source = context.source
    if source == 'osm_point' or source == 'osm_row' then
      context.landUseKey = 'mapped'
    elseif source == 'town' or source == 'park' or source == 'garden'
        or source == 'orchard' or source == 'roadside' then
      context.landUseKey = 'managed'
    elseif source == 'wild_lattice' or source == 'wild_wetland' then
      context.landUseKey = 'wild'
    end
  end
  return context
end

-- Resolve only an exact community+habitat match. The registry is injected so this module
-- can be tested independently and does not own unreviewed ecological assignments.
function M.resolve(input, registry)
  local context, err = M.normalize(input)
  if not context then return {status = 'unresolved', reason = err} end
  if type(registry) ~= 'table' then
    return {status = 'unresolved', reason = 'missing_registry', context = context}
  end
  if not context.communityKey then
    return {status = 'unresolved', reason = 'missing_community', context = context}
  end
  if not context.habitatKey then
    return {status = 'unresolved', reason = 'missing_habitat', context = context}
  end
  local profile = registry[context.communityKey]
  if type(profile) ~= 'table' then
    return {status = 'unresolved', reason = 'unknown_community', context = context}
  end
  if type(profile.habitats) ~= 'table' or profile.habitats[context.habitatKey] ~= true then
    return {status = 'unresolved', reason = 'unsupported_habitat', context = context}
  end
  if profile.realm and context.realm and profile.realm ~= context.realm then
    return {status = 'unresolved', reason = 'realm_mismatch', context = context}
  end
  if profile.biomeKey and context.biomeKey and profile.biomeKey ~= context.biomeKey then
    return {status = 'unresolved', reason = 'biome_mismatch', context = context}
  end
  if type(profile.ecoregions) == 'table' and context.ecoregionId then
    if profile.ecoregions[context.ecoregionId] ~= true then
      return {status = 'unresolved', reason = 'ecoregion_mismatch', context = context}
    end
  end
  if type(profile.landUses) == 'table' then
    if not context.landUseKey then
      return {status = 'unresolved', reason = 'missing_land_use', context = context}
    end
    if profile.landUses[context.landUseKey] ~= true then
      return {status = 'unresolved', reason = 'land_use_mismatch', context = context}
    end
  end
  return {
    status = 'resolved',
    communityKey = context.communityKey,
    habitatKey = context.habitatKey,
    landUseKey = context.landUseKey,
    profile = copy(profile),
    context = context,
  }
end

-- Return an explicitly approved palette link for this exact habitat, if one exists.
-- A withheld palette and a partial palette outside its declared scope are both fail-closed.
-- This is metadata only: callers must still resolve the referenced source zone and model VFS.
function M.palette(resolution)
  if type(resolution) ~= 'table' or resolution.status ~= 'resolved' then return nil, 'unresolved_context' end
  local profile = resolution.profile
  if type(profile) ~= 'table' then return nil, 'invalid_context_profile' end
  local palette = profile.palette
  if type(palette) ~= 'table' then return nil, 'palette_unavailable' end
  if palette.status == 'withheld' then return nil, 'palette_withheld' end
  if palette.status == 'candidate_review_required' then return nil, 'palette_candidate_review_required' end
  if palette.status ~= 'partial_existing_flora_zone' then return nil, 'unsupported_palette_status' end
  if not key(palette.sourceModule) or not key(palette.sourceZone) then
    return nil, 'palette_source_missing'
  end
  if type(palette.scope) ~= 'table' then return nil, 'palette_scope_missing' end
  local inScope, scopeCount, maxScopeIndex, scopeSeen = false, 0, 0, {}
  for index, habitat in pairs(palette.scope) do
    if type(index) ~= 'number' or index < 1 or index % 1 ~= 0
        or not key(habitat) or scopeSeen[habitat] then
      return nil, 'invalid_palette_scope'
    end
    if type(profile.habitats) ~= 'table' or profile.habitats[habitat] ~= true then
      return nil, 'palette_scope_unknown_habitat'
    end
    scopeSeen[habitat] = true
    scopeCount = scopeCount + 1
    if index > maxScopeIndex then maxScopeIndex = index end
    if habitat == resolution.habitatKey then inScope = true end
  end
  if scopeCount == 0 then return nil, 'palette_scope_missing' end
  if scopeCount ~= maxScopeIndex then return nil, 'invalid_palette_scope' end
  if not inScope then return nil, 'habitat_outside_palette_scope' end
  return copy(palette)
end

-- Return a role policy only when the profile explicitly defines that role.
-- No cross-role fallback is allowed (tree -> shrub, palm -> generic canopy, etc.).
function M.layer(resolution, role)
  if type(resolution) ~= 'table' or resolution.status ~= 'resolved' then return nil end
  if type(role) ~= 'string' or role == '' then return nil end
  local profile = resolution.profile
  if type(profile) ~= 'table' then return nil end
  local layers = profile.layers
  if type(layers) ~= 'table' then return nil end
  local layer = layers[role]
  if type(layer) ~= 'table' then return nil end
  return copy(layer)
end

return M
) then return nil end
  return value
end

local function validSha256(value)
  return type(value) == 'string' and #value == 64
      and value:match('^[0-9a-f]+  if type(source) ~= 'table' then return source end
  seen = seen or {}
  if seen[source] then return seen[source] end
  local out = {}
  seen[source] = out
  for k, v in pairs(source) do
    out[copy(k, seen)] = copy(v, seen)
  end
  return out
end

local function first(primary, fallback)
  if primary ~= nil then return primary end
  return fallback
end

-- Normalize the stable context contract. Unknown values stay nil; no geographic or
-- climatic guess is made here. source is a placement origin, not a land-use class.
function M.normalize(input)
  if type(input) ~= 'table' then return nil, 'invalid_context' end
  local authored = type(input.authored) == 'table' and input.authored or nil
  local ecoregionId = input.ecoregionId
  if ecoregionId ~= nil then
    if type(ecoregionId) ~= 'number' or ecoregionId ~= ecoregionId
        or ecoregionId == math.huge or ecoregionId == -math.huge
        or ecoregionId % 1 ~= 0 or ecoregionId < 1 or ecoregionId > 65535 then
      return nil, 'invalid_ecoregion_id'
    end
  end
  local context = {
    realm = key(input.realm),
    ecoregionId = ecoregionId,
    ecoregionKey = key(input.ecoregionKey),
    biomeKey = key(input.biomeKey),
    communityKey = key(first(authored and authored.communityKey, input.communityKey)),
    habitatKey = key(first(authored and authored.habitatKey, input.habitatKey)),
    landUseKey = key(first(authored and authored.landUseKey, input.landUseKey)),
    climateGroup = key(input.climateGroup),
    climateClass = key(input.climateClass),
    elevationBand = key(input.elevationBand),
    wetnessClass = key(input.wetnessClass),
    hydrologyKey = key(input.hydrologyKey),
    substrateKey = key(input.substrateKey),
    disturbanceKey = key(input.disturbanceKey),
    source = key(input.source),
    confidence = key(input.confidence),
    provenance = copy(input.provenance),
    authored = authored ~= nil,
  }
  if not context.landUseKey then
    local source = context.source
    if source == 'osm_point' or source == 'osm_row' then
      context.landUseKey = 'mapped'
    elseif source == 'town' or source == 'park' or source == 'garden'
        or source == 'orchard' or source == 'roadside' then
      context.landUseKey = 'managed'
    elseif source == 'wild_lattice' or source == 'wild_wetland' then
      context.landUseKey = 'wild'
    end
  end
  return context
end

-- Resolve only an exact community+habitat match. The registry is injected so this module
-- can be tested independently and does not own unreviewed ecological assignments.
function M.resolve(input, registry)
  local context, err = M.normalize(input)
  if not context then return {status = 'unresolved', reason = err} end
  if type(registry) ~= 'table' then
    return {status = 'unresolved', reason = 'missing_registry', context = context}
  end
  if not context.communityKey then
    return {status = 'unresolved', reason = 'missing_community', context = context}
  end
  if not context.habitatKey then
    return {status = 'unresolved', reason = 'missing_habitat', context = context}
  end
  local profile = registry[context.communityKey]
  if type(profile) ~= 'table' then
    return {status = 'unresolved', reason = 'unknown_community', context = context}
  end
  if type(profile.habitats) ~= 'table' or profile.habitats[context.habitatKey] ~= true then
    return {status = 'unresolved', reason = 'unsupported_habitat', context = context}
  end
  if profile.realm and context.realm and profile.realm ~= context.realm then
    return {status = 'unresolved', reason = 'realm_mismatch', context = context}
  end
  if profile.biomeKey and context.biomeKey and profile.biomeKey ~= context.biomeKey then
    return {status = 'unresolved', reason = 'biome_mismatch', context = context}
  end
  if type(profile.ecoregions) == 'table' and context.ecoregionId then
    if profile.ecoregions[context.ecoregionId] ~= true then
      return {status = 'unresolved', reason = 'ecoregion_mismatch', context = context}
    end
  end
  if type(profile.landUses) == 'table' then
    if not context.landUseKey then
      return {status = 'unresolved', reason = 'missing_land_use', context = context}
    end
    if profile.landUses[context.landUseKey] ~= true then
      return {status = 'unresolved', reason = 'land_use_mismatch', context = context}
    end
  end
  return {
    status = 'resolved',
    communityKey = context.communityKey,
    habitatKey = context.habitatKey,
    landUseKey = context.landUseKey,
    profile = copy(profile),
    context = context,
  }
end

-- Return an explicitly approved palette link for this exact habitat, if one exists.
-- A withheld palette and a partial palette outside its declared scope are both fail-closed.
-- This is metadata only: callers must still resolve the referenced source zone and model VFS.
function M.palette(resolution)
  if type(resolution) ~= 'table' or resolution.status ~= 'resolved' then return nil, 'unresolved_context' end
  local profile = resolution.profile
  if type(profile) ~= 'table' then return nil, 'invalid_context_profile' end
  local palette = profile.palette
  if type(palette) ~= 'table' then return nil, 'palette_unavailable' end
  if palette.status == 'withheld' then return nil, 'palette_withheld' end
  if palette.status == 'candidate_review_required' then return nil, 'palette_candidate_review_required' end
  if palette.status ~= 'partial_existing_flora_zone' then return nil, 'unsupported_palette_status' end
  if not key(palette.sourceModule) or not key(palette.sourceZone) then
    return nil, 'palette_source_missing'
  end
  if type(palette.scope) ~= 'table' then return nil, 'palette_scope_missing' end
  local inScope, scopeCount, maxScopeIndex, scopeSeen = false, 0, 0, {}
  for index, habitat in pairs(palette.scope) do
    if type(index) ~= 'number' or index < 1 or index % 1 ~= 0
        or not key(habitat) or scopeSeen[habitat] then
      return nil, 'invalid_palette_scope'
    end
    if type(profile.habitats) ~= 'table' or profile.habitats[habitat] ~= true then
      return nil, 'palette_scope_unknown_habitat'
    end
    scopeSeen[habitat] = true
    scopeCount = scopeCount + 1
    if index > maxScopeIndex then maxScopeIndex = index end
    if habitat == resolution.habitatKey then inScope = true end
  end
  if scopeCount == 0 then return nil, 'palette_scope_missing' end
  if scopeCount ~= maxScopeIndex then return nil, 'invalid_palette_scope' end
  if not inScope then return nil, 'habitat_outside_palette_scope' end
  return copy(palette)
end

-- Return a role policy only when the profile explicitly defines that role.
-- No cross-role fallback is allowed (tree -> shrub, palm -> generic canopy, etc.).
function M.layer(resolution, role)
  if type(resolution) ~= 'table' or resolution.status ~= 'resolved' then return nil end
  if type(role) ~= 'string' or role == '' then return nil end
  local profile = resolution.profile
  if type(profile) ~= 'table' then return nil end
  local layers = profile.layers
  if type(layers) ~= 'table' then return nil end
  local layer = layers[role]
  if type(layer) ~= 'table' then return nil end
  return copy(layer)
end

return M
) ~= nil
end

local function copy(source, seen)
  if type(source) ~= 'table' then return source end
  seen = seen or {}
  if seen[source] then return seen[source] end
  local out = {}
  seen[source] = out
  for k, v in pairs(source) do
    out[copy(k, seen)] = copy(v, seen)
  end
  return out
end

local function first(primary, fallback)
  if primary ~= nil then return primary end
  return fallback
end

-- Normalize the stable context contract. Unknown values stay nil; no geographic or
-- climatic guess is made here. source is a placement origin, not a land-use class.
function M.normalize(input)
  if type(input) ~= 'table' then return nil, 'invalid_context' end
  local authored = type(input.authored) == 'table' and input.authored or nil
  local ecoregionId = input.ecoregionId
  if ecoregionId ~= nil then
    if type(ecoregionId) ~= 'number' or ecoregionId ~= ecoregionId
        or ecoregionId == math.huge or ecoregionId == -math.huge
        or ecoregionId % 1 ~= 0 or ecoregionId < 1 or ecoregionId > 65535 then
      return nil, 'invalid_ecoregion_id'
    end
  end
  local context = {
    realm = key(input.realm),
    ecoregionId = ecoregionId,
    ecoregionKey = key(input.ecoregionKey),
    biomeKey = key(input.biomeKey),
    communityKey = key(first(authored and authored.communityKey, input.communityKey)),
    habitatKey = key(first(authored and authored.habitatKey, input.habitatKey)),
    landUseKey = key(first(authored and authored.landUseKey, input.landUseKey)),
    climateGroup = key(input.climateGroup),
    climateClass = key(input.climateClass),
    elevationBand = key(input.elevationBand),
    wetnessClass = key(input.wetnessClass),
    hydrologyKey = key(input.hydrologyKey),
    substrateKey = key(input.substrateKey),
    disturbanceKey = key(input.disturbanceKey),
    source = key(input.source),
    confidence = key(input.confidence),
    provenance = copy(input.provenance),
    authored = authored ~= nil,
  }
  if not context.landUseKey then
    local source = context.source
    if source == 'osm_point' or source == 'osm_row' then
      context.landUseKey = 'mapped'
    elseif source == 'town' or source == 'park' or source == 'garden'
        or source == 'orchard' or source == 'roadside' then
      context.landUseKey = 'managed'
    elseif source == 'wild_lattice' or source == 'wild_wetland' then
      context.landUseKey = 'wild'
    end
  end
  return context
end

-- Resolve only an exact community+habitat match. The registry is injected so this module
-- can be tested independently and does not own unreviewed ecological assignments.
function M.resolve(input, registry)
  local context, err = M.normalize(input)
  if not context then return {status = 'unresolved', reason = err} end
  if type(registry) ~= 'table' then
    return {status = 'unresolved', reason = 'missing_registry', context = context}
  end
  if not context.communityKey then
    return {status = 'unresolved', reason = 'missing_community', context = context}
  end
  if not context.habitatKey then
    return {status = 'unresolved', reason = 'missing_habitat', context = context}
  end
  local profile = registry[context.communityKey]
  if type(profile) ~= 'table' then
    return {status = 'unresolved', reason = 'unknown_community', context = context}
  end
  if type(profile.habitats) ~= 'table' or profile.habitats[context.habitatKey] ~= true then
    return {status = 'unresolved', reason = 'unsupported_habitat', context = context}
  end
  if profile.realm and context.realm and profile.realm ~= context.realm then
    return {status = 'unresolved', reason = 'realm_mismatch', context = context}
  end
  if profile.biomeKey and context.biomeKey and profile.biomeKey ~= context.biomeKey then
    return {status = 'unresolved', reason = 'biome_mismatch', context = context}
  end
  if type(profile.ecoregions) == 'table' and context.ecoregionId then
    if profile.ecoregions[context.ecoregionId] ~= true then
      return {status = 'unresolved', reason = 'ecoregion_mismatch', context = context}
    end
  end
  if type(profile.landUses) == 'table' then
    if not context.landUseKey then
      return {status = 'unresolved', reason = 'missing_land_use', context = context}
    end
    if profile.landUses[context.landUseKey] ~= true then
      return {status = 'unresolved', reason = 'land_use_mismatch', context = context}
    end
  end
  return {
    status = 'resolved',
    communityKey = context.communityKey,
    habitatKey = context.habitatKey,
    landUseKey = context.landUseKey,
    profile = copy(profile),
    context = context,
  }
end

-- Return an explicitly approved palette link for this exact habitat, if one exists.
-- A withheld palette and a partial palette outside its declared scope are both fail-closed.
-- This is metadata only: callers must still resolve the referenced source zone and model VFS.
function M.palette(resolution)
  if type(resolution) ~= 'table' or resolution.status ~= 'resolved' then return nil, 'unresolved_context' end
  local profile = resolution.profile
  if type(profile) ~= 'table' then return nil, 'invalid_context_profile' end
  local palette = profile.palette
  if type(palette) ~= 'table' then return nil, 'palette_unavailable' end
  if palette.status == 'withheld' then return nil, 'palette_withheld' end
  if palette.status == 'candidate_review_required' then return nil, 'palette_candidate_review_required' end
  if palette.status ~= 'partial_existing_flora_zone' then return nil, 'unsupported_palette_status' end
  if not key(palette.sourceModule) or not key(palette.sourceZone) then
    return nil, 'palette_source_missing'
  end
  if type(palette.scope) ~= 'table' then return nil, 'palette_scope_missing' end
  local inScope, scopeCount, maxScopeIndex, scopeSeen = false, 0, 0, {}
  for index, habitat in pairs(palette.scope) do
    if type(index) ~= 'number' or index < 1 or index % 1 ~= 0
        or not key(habitat) or scopeSeen[habitat] then
      return nil, 'invalid_palette_scope'
    end
    if type(profile.habitats) ~= 'table' or profile.habitats[habitat] ~= true then
      return nil, 'palette_scope_unknown_habitat'
    end
    scopeSeen[habitat] = true
    scopeCount = scopeCount + 1
    if index > maxScopeIndex then maxScopeIndex = index end
    if habitat == resolution.habitatKey then inScope = true end
  end
  if scopeCount == 0 then return nil, 'palette_scope_missing' end
  if scopeCount ~= maxScopeIndex then return nil, 'invalid_palette_scope' end
  if not inScope then return nil, 'habitat_outside_palette_scope' end
  return copy(palette)
end

-- Return a role policy only when the profile explicitly defines that role.
-- No cross-role fallback is allowed (tree -> shrub, palm -> generic canopy, etc.).
function M.layer(resolution, role)
  if type(resolution) ~= 'table' or resolution.status ~= 'resolved' then return nil end
  if type(role) ~= 'string' or role == '' then return nil end
  local profile = resolution.profile
  if type(profile) ~= 'table' then return nil end
  local layers = profile.layers
  if type(layers) ~= 'table' then return nil end
  local layer = layers[role]
  if type(layer) ~= 'table' then return nil end
  return copy(layer)
end

return M
