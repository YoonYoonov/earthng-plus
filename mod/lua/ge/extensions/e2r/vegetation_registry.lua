-- Conservative ecological community registry for the Phase 7 resolver.
-- Context and layer-policy data only: no species, meshes, weights or asset assignments.
-- Ecoregion IDs are reference constraints, never local habitat classifiers.
local function set(values)
  local out = {}
  for _, value in ipairs(values) do out[value] = true end
  return out
end

local function layers(roles)
  local out = {}
  for _, role in ipairs(roles) do
    out[role] = {role = role, policyOnly = true, evidence = 'structural_policy_only'}
  end
  return out
end

local function profile(name, realm, biome, ecoregions, habitats, roles, note, palette)
  return {
    name = name, realm = realm, biomeKey = biome,
    ecoregions = set(ecoregions), habitats = set(habitats),
    landUses = {wild = true}, layers = layers(roles),
    evidence = 'phase5_research_profile', note = note,
    palette = palette or {status = 'withheld', reason = 'no_region_specific_species_and_asset_evidence'},
  }
end

return {
  schemaVersion = 2,

  -- Seattle and Vancouver share ECO_ID 364; climate does not select habitat.
  puget_maritime_forest = profile(
    'Puget maritime lowland forest', 'Nearctic', 'temperate_conifer_forest',
    {364}, {'closed_forest', 'open_woodland', 'riparian', 'wetland'},
    {'canopy', 'subcanopy', 'shrub', 'herb', 'grass', 'reed', 'deadwood'},
    'Coastal/wet lowland structure. Interior conifer and managed planting are separate.',
    {
      status = 'partial_existing_flora_zone', sourceModule = 'flora', sourceZone = 'pacific_northwest',
      scope = {'closed_forest', 'open_woodland', 'riparian'},
      excludes = {'wetland_habitat_classification', 'coastal_hemlock_cedar_fir_completeness'},
      note = 'References the existing Flora selector; it is not a new registry-driven palette. Stock Douglas-fir, western aspen and black cottonwood models are explicit visual candidates, not a complete coastal native species pool.',
    }
  ),

  northern_rockies_interior = profile(
    'Northern Rockies interior conifer communities', 'Nearctic', 'temperate_conifer_forest',
    {361}, {'ponderosa_open_woodland', 'mixed_conifer_forest', 'subalpine_conifer_forest', 'riparian'},
    {'canopy', 'subcanopy', 'shrub', 'herb', 'grass', 'deadwood'},
    'Elevation and moisture must be supplied by a future habitat classifier.',
    {
      status = 'candidate_review_required', sourceModule = 'flora',
      candidateModelKeys = {'douglas_fir', 'pine', 'spruce', 'fir', 'larch', 'aspen', 'black_cottonwood'},
      scope = {'ponderosa_open_woodland', 'mixed_conifer_forest', 'subalpine_conifer_forest', 'riparian'},
      excludes = {'species_level_native_range_claims', 'elevation_or_aspect_selection', 'approved_spawn_weights'},
      note = 'These are existing model keys to inspect, not a Northern Rockies species palette. Most keys are generic; Douglas-fir alone is explicitly named, and its local suitability is not established by this list.',
    }
  ),

  central_valley_mosaic = profile(
    'California Central Valley mosaic', 'Nearctic', 'grassland_savanna_shrubland',
    {385}, {'valley_grassland', 'oak_savanna', 'foothill_oak_woodland', 'riparian_woodland', 'vernal_pool', 'seasonal_wetland'},
    {'canopy', 'shrub', 'herb', 'grass', 'reed', 'deadwood'},
    'Open grassland, savanna, foothill, riparian and seasonal wetland remain distinct.',
    {
      status = 'candidate_review_required', sourceModule = 'flora',
      candidateModelKeys = {'oak', 'poplar', 'willow', 'alder', 'aspen'},
      scope = {'oak_savanna', 'foothill_oak_woodland', 'riparian_woodland'},
      excludes = {'valley_grassland_species', 'vernal_pool_and_seasonal_wetland_species', 'valley_oak_or_blue_oak_identity', 'approved_spawn_weights'},
      note = 'Existing generic model keys form a visual-review queue only. The stock oak family is not confirmed as valley oak or blue oak; poplar is not confirmed Fremont cottonwood. Grassland and seasonal wetland flora remain unsupported.',
    }
  ),

  great_basin_shrub_steppe = profile(
    'Great Basin shrub-steppe', 'Nearctic', 'desert_xeric_shrubland',
    {430}, {'sagebrush_steppe', 'salt_desert_shrub', 'pinyon_juniper_woodland', 'montane_shrub_woodland'},
    {'canopy', 'shrub', 'herb', 'grass', 'deadwood'},
    'Sagebrush-steppe remains the dominant open-basin structure; pinyon-juniper is a separate upland habitat.',
    {
      status = 'candidate_review_required', sourceModule = 'flora',
      candidateFamilies = {'utah_juniper', 'generic_bush', 'dry_grass'},
      scope = {'pinyon_juniper_woodland'},
      excludes = {'sagebrush_and_bitterbrush_identity', 'salt_desert_shrub_taxa', 'singleleaf_pinyon_identity', 'basin_floor_juniper_canopy', 'approved_spawn_weights'},
      note = 'The path-derived Utah juniper family and generic bush/dry-grass forms are visual-review candidates only. The juniper mesh identity is not taxonomically verified; do not extend it to sagebrush-steppe or salt-desert basin floors. No reviewed asset confirms sagebrush, bitterbrush, shadscale, greasewood or singleleaf pinyon.',
    }
  ),

  mojave_desert_scrub = profile(
    'Mojave desert scrub', 'Nearctic', 'desert_xeric_shrubland',
    {433}, {'creosote_bursage_scrub', 'saline_basin', 'joshua_tree_woodland', 'montane_transition'},
    {'canopy', 'shrub', 'herb', 'grass'},
    'Low-desert scrub, saline basins, Joshua-tree woodland and mountain transitions require separate habitat evidence.',
    {
      status = 'candidate_review_required', sourceModule = 'flora',
      candidateFamilies = {'generic_bush', 'dry_grass', 'juniper'},
      scope = {'creosote_bursage_scrub', 'montane_transition'},
      excludes = {'creosote_bush_and_white_bursage_identity', 'saline_basin_halophytes', 'joshua_tree_or_yucca_identity', 'saguaro_and_sonoran_cactus_assignment', 'juniper_as_low_desert_canopy', 'approved_spawn_weights'},
      note = 'Generic bush and dry-grass models are structure-only review candidates for open low scrub; they do not represent Larrea or Ambrosia. The juniper family is limited to visual review for montane transition and is not a Joshua-tree or basin-floor substitute. No reviewed stock model confirms creosote, bursage, Joshua tree, Mojave yucca, saltbush or cactus identity.',
    }
  ),

  cape_floristic_mosaic = profile(
    'Cape Floristic Region mosaic', 'Afrotropic', 'mediterranean_woodland_scrub',
    {90}, {'fynbos_heath', 'renosterveld', 'strandveld', 'succulent_karoo_transition', 'indigenous_forest_pocket'},
    {'canopy', 'shrub', 'herb', 'grass'},
    'Fynbos, renosterveld, strandveld, succulent transitions and sheltered forest pockets require separate substrate and moisture evidence.',
    {
      status = 'candidate_review_required', sourceModule = 'flora',
      candidateFamilies = {'generic_bush', 'dry_grass', 'eucalyptus'},
      scope = {'fynbos_heath', 'renosterveld', 'strandveld'},
      excludes = {'proteaceae_protea_banksia_identity', 'erica_and_restio_identity', 'renosterbos_identity', 'cape_geophyte_identity', 'strandveld_coastal_succulent_identity', 'succulent_karoo_aizoaceae_identity', 'indigenous_forest_tree_identity', 'eucalyptus_as_native_cape_proxy', 'approved_spawn_weights'},
      note = 'Generic bush and dry-grass families are broad structural review candidates only; they do not represent proteoid/ericoid/restioid fynbos, renosterbos, native Cape grasses or geophytes by identity. The generic eucalyptus family is excluded as a Cape native proxy. No reviewed stock model confirms Protea, Erica, restio, renosterbos, Cape geophyte, strandveld succulent or Aizoaceae-rich succulent Karoo identity. Succulent Karoo and indigenous forest pockets receive no candidate authorization.',
    }
  ),

  southwest_australia_mosaic = profile(
    'Southwest Australia woodland and heath', 'Australasia', 'mediterranean_woodland_scrub',
    {206}, {'jarrah_marri_woodland', 'kwongan_heath', 'mallee_woodland', 'saline_woodland_transition'},
    {'canopy', 'subcanopy', 'shrub', 'herb', 'grass'},
    'Jarrah-marri woodland, kwongan heath, mallee and saline transitions are separate communities; tall eucalyptus is not a universal regional proxy.',
    {
      status = 'candidate_review_required', sourceModule = 'flora',
      candidateFamilies = {'eucalyptus', 'generic_bush', 'dry_grass'},
      scope = {'jarrah_marri_woodland', 'kwongan_heath'},
      excludes = {'jarrah_marri_karri_species_identity', 'banksia_hakea_grevillea_identity', 'kwongan_restoid_identity', 'mallee_multistem_growth_form', 'triodia_hummock_grass_identity', 'saline_halophyte_and_saltbush_identity', 'eucalyptus_as_mallee_proxy', 'radiata_pine_as_native_canopy', 'approved_spawn_weights'},
      note = 'Generic eucalyptus is a canopy-silhouette candidate for visual review only in jarrah-marri woodland; it does not confirm jarrah, marri or karri identity and is not authorized for mallee. Generic bush and dry-grass are broad structural candidates for kwongan review only, not Banksia, Hakea, Grevillea or restioid identity. No reviewed asset confirms multi-stem mallee architecture, Triodia hummock grass or saline halophytes. Saline woodland transition and mallee receive no candidate authorization. Radiata pine remains managed/introduced, not native regional canopy.',
    }
  ),

  chilean_matorral_mosaic = profile(
    'Chilean matorral and espinal', 'Neotropic', 'mediterranean_woodland_scrub',
    {596}, {'sclerophyllous_woodland', 'matorral_scrub', 'espinal_savanna', 'coastal_mountain_transition', 'andean_transition'},
    {'canopy', 'shrub', 'herb', 'grass'},
    'Sclerophyllous woodland, open matorral, espinal and mountain transitions require distinct aspect, elevation and moisture evidence; the mixed EKG1 neighbourhood is not a habitat selector.',
    {
      status = 'candidate_review_required', sourceModule = 'flora',
      candidateFamilies = {'generic_bush', 'dry_grass'},
      scope = {'matorral_scrub', 'espinal_savanna'},
      excludes = {'peumo_boldo_litre_quillay_or_patagua_identity', 'vachellia_caven_espino_identity', 'chilean_native_grass_identity', 'chilean_cactus_and_bromeliad_identity', 'nothofagus_species_or_andean_range_identity', 'generic_oak_beech_or_eucalyptus_as_sclerophyllous_native_proxy', 'radiata_pine_as_native_canopy', 'approved_spawn_weights'},
      note = 'Generic bush and dry-grass are visual structural candidates only for open matorral and espinal review; they do not establish native shrub, espino or grass identity. No reviewed asset confirms Chilean sclerophyllous canopy taxa, Vachellia caven, local cacti/bromeliads or Andean Nothofagus identity. Sclerophyllous woodland, coastal/mountain transition and Andean transition receive no candidate authorization. Generic oak, beech and eucalyptus are not accepted as native Chilean canopy substitutes; radiata pine remains managed/introduced.',
    }
  ),

  arabian_desert_mosaic = profile(
    'Arabian desert and wadi communities', 'Palearctic', 'desert_xeric_shrubland',
    {809}, {'gravel_rock_desert', 'wadi_corridor', 'sand_desert', 'southwest_montane_transition'},
    {'canopy', 'shrub', 'herb', 'grass'},
    'Gravel desert, wadis, sand dunes and montane transitions require separate habitat evidence; oasis planting is managed.',
    {
      status = 'candidate_review_required', sourceModule = 'flora',
      candidateFamilies = {'acacia', 'generic_bush', 'dry_grass', 'date_palm'},
      scope = {'wadi_corridor', 'sand_desert'},
      managedScope = {'oasis_or_irrigated_settlement'},
      excludes = {'vachellia_or_ghaf_species_identity', 'tamarix_identity', 'calligonum_and_haloxylon_identity', 'panicum_turgidum_identity', 'date_palm_as_wild_desert_canopy', 'fan_palm_as_date_palm_substitute', 'gravel_desert_dense_woody_cover', 'approved_spawn_weights'},
      note = 'Existing acacia, generic bush and dry-grass families are visual-review candidates only; filenames do not confirm Vachellia, ghaf, Tamarix, Calligonum, Haloxylon or native desert grass identity. Date palm is restricted to managed oasis/irrigated contexts and must not be used as wild desert canopy. No candidate is approved for the gravel-rock desert without a sparse-cover policy.',
    }
  ),

  java_bali_tropical_mosaic = profile(
    'Eastern Java-Bali tropical forest', 'Indomalayan', 'tropical_moist_broadleaf_forest',
    {230}, {'seasonal_moist_deciduous_forest', 'semi_evergreen_lowland_forest', 'limestone_forest', 'montane_volcanic_transition'},
    {'canopy', 'subcanopy', 'shrub', 'herb', 'grass', 'vine', 'deadwood'},
    'Monsoon seasonality, substrate and elevation remain independent habitat inputs; the Denpasar point is not a pristine forest plot.',
    {
      status = 'candidate_review_required', sourceModule = 'flora',
      candidateModelKeys = {'tree_fern', 'bamboo', 'pandan', 'liana_hang', 'liana_trunk', 'fern', 'monstera', 'alocasia'},
      scope = {'semi_evergreen_lowland_forest', 'montane_volcanic_transition'},
      excludes = {'native_java_bali_canopy_species_identity', 'dipterocarp_identity_or_family_dominance', 'seasonal_deciduous_tree_identity', 'limestone_specialist_identity', 'coconut_palm_as_wild_forest_canopy', 'mango_rubber_tree_breadfruit_and_banana_as_wild_native_defaults', 'managed_plantation_or_garden_species_in_wild_pool', 'approved_spawn_weights'},
      note = 'Existing Flora keys tree_fern, bamboo, pandan and liana forms are structural visual-review candidates only; fern, monstera and alocasia are understory-form candidates only. Their presence in the species table does not prove a resolved model or native range. No reviewed asset confirms the documented eastern Java-Bali canopy taxa. Coconut palm, mango, rubber tree, breadfruit and banana are excluded from wild native defaults; managed cultivation must be explicit. Seasonal-deciduous, limestone and lowland canopy species remain unassigned.',
    }
  ),

  central_amazon_mosaic = profile(
    'Central Amazon forest mosaic', 'Neotropic', 'tropical_moist_broadleaf_forest',
    {473}, {'terra_firme', 'white_water_varzea', 'black_water_igapo', 'white_sand_campina'},
    {'canopy', 'subcanopy', 'shrub', 'herb', 'grass', 'vine', 'deadwood'},
    'Flood-water type and white-sand substrate must not be inferred from rainforest climate; Manaus contains urban, secondary, riparian and upland habitats.',
    {
      status = 'candidate_review_required', sourceModule = 'flora',
      candidateModelKeys = {'tree_fern', 'bamboo', 'liana_hang', 'liana_trunk', 'fern', 'reed', 'sedge'},
      scope = {'terra_firme', 'white_water_varzea', 'black_water_igapo'},
      excludes = {'central_amazon_canopy_species_identity', 'fabaceae_lecythidaceae_sapotaceae_burseraceae_or_moraceae_taxonomic_identity', 'strangler_fig_and_epiphyte_identity', 'várzea_flood_adapted_tree_identity', 'igapo_flood_adapted_tree_identity', 'campinarana_white_sand_specialist_identity', 'coconut_palm_as_generic_rainforest_canopy', 'mango_rubber_tree_breadfruit_banana_and_papaya_as_wild_native_defaults', 'water_lily_as_floodplain_forest_proxy', 'approved_spawn_weights'},
      note = 'Tree fern, bamboo, liana forms and fern are broad structural visual-review candidates only. Reed and sedge require independently established wetland or margin context and are not forest-understory defaults. No reviewed asset confirms terra-firme, várzea, igapó or campinarana canopy taxa. White-sand campina/campinarana receives no candidate authorization. Coconut palm is not a generic Amazon canopy proxy; cultivated tropical species remain managed-only. Flood regime, river-water type and substrate must be resolved independently before any habitat-specific palette can be considered.',
    }
  ),
}

