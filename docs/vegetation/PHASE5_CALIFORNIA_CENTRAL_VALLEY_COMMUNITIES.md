# Phase 5 — California Central Valley ecological communities

Date: 2026-12-16  
Branch: `feature/earthng-1.3-radar`  
Reviewed branch HEAD before this note: `82f92800874493dd642fb7c1bdf9922f485d4a84`  
Scope: documentation, ecological research and registry cross-check only

## Purpose and evidence boundary

This note develops the next Phase 5 community candidate set for the Sacramento / California Central Valley test point. It does not define a statewide California species palette.

Phase 4 evidence for Sacramento:
- RESOLVE 2017 point result: ECO_ID 385, **California Central Valley grasslands**, biome **Temperate Grasslands, Savannas & Shrublands**, realm **Nearctic**.
- EKG1 5x5 neighbourhood screen: Csa in all 25 samples.
- Current selector crosswalk: `west=true`; the broad Mediterranean route currently selects western oak/pine/chaparral-oriented sets and Pacific turf. This is a confirmed climate/geography abstraction gap, not proof that every current spawned asset is wrong.

The RESOLVE polygon and climate samples describe different dimensions. Neither is a species inventory. The 25 climate samples are spatially correlated and do not resolve soil, local hydrology, land cover, terrain, or exact generator cache-centre behavior. Sacramento is one diagnostic point, not a basis for assigning this community to all of California.

The Phase 3 registry contains 492 deduplicated model records. Its path/family hints are search aids, not confirmed botanical identities. Static technical validation does not establish visual suitability, in-game material correctness, scale, LOD, or ecological identity.

No Lua, generator rules, runtime behavior, asset files, registry records, diagnostic mix, or branch history were changed.

## Regional ecological structure

The Great Valley includes hot, dry summers and mild winters. The valley floor and surrounding foothills form a mosaic rather than one continuous forest type. The CDFW / state conservation material describes annual grassland, valley oak, vernal pools and wetlands as characteristic Central Valley habitats. Foothill oak woodland and riparian corridors add distinct woody communities.

For EarthNG, keep at least the following six candidate profiles separate. They are community concepts, not final spawn weights.

## Candidate community profiles

### CV-GRASS — Central Valley grassland and open plain

**Context:** broad valley-floor plains and open sites away from persistent river influence and hardpan wetland depressions.

**Structure:** predominantly low herbaceous cover; extensive open sightlines; sparse or absent canopy trees. Seasonal colour and height variation are more important than a dense tree mix.

**Ecological notes:**
- Native perennial grassland remnants include purple needlegrass (*Nassella pulchra*), California melicgrass (*Melica californica*), blue wildrye (*Elymus glaucus*) and other native bunchgrasses/forbs.
- Much present-day valley grassland is heavily altered and may be dominated by naturalized annual grasses and forbs. Sacramento County's habitat description lists wild oats, soft chess, ripgut brome, wild barley and filaree among common modern components.
- Do not present a modern annual-grassland appearance as proof of intact native perennial prairie.

**Asset implications:** use verified low groundcover/grass forms where available. The current registry has generic grass groundcover candidates, but no species-level match for the native grasses above. Tree models should be rare and habitat-driven, not a default canopy.

### CV-OAK-SAVANNA — Valley oak savanna and open woodland

**Context:** deep alluvial soils and suitable valley-floor / lower-foothill settings with accessible subsurface moisture. A savanna is structurally open, not a closed oak forest.

**Canopy candidates from ecological sources:**
- valley oak (*Quercus lobata*) as the defining candidate;
- occasional blue oak (*Quercus douglasii*) or other local oaks only where terrain/soil context supports them.

**Structure:** widely spaced large trees with a strong grass/forb layer. Use scattered clumps and broad gaps rather than a uniform tree lattice. The exact canopy percentage should be tuned from visual reference and terrain, not invented from a single city point.

**Asset implications:** the registry has generic `oak` tree and shrub records, but no verified *Quercus lobata* asset identity. Generic oak meshes are only visual-proxy candidates pending inspection. Do not assign them the Valley Oak species label in the registry.

### CV-FOOTHILL — Blue oak / foothill pine woodland

**Context:** surrounding Coast Range and Sierra Nevada foothills, generally on better-drained slopes and shallow/drier soils. This is not the default community for the Sacramento valley floor.

**Canopy candidates:**
- blue oak (*Quercus douglasii*);
- foothill pine / gray pine (*Pinus sabiniana*);
- locally, interior live oak (*Quercus wislizeni*) and California buckeye (*Aesculus californica*) where supported by site conditions.

**Structure:** oak-grass mosaic, ranging from open savanna to more continuous woodland on moister sites. Chaparral and annual grassland can form adjacent patches. Elevation, aspect, soil and slope should constrain this profile.

**Asset implications:** generic oak records may be visually testable proxies only. The present registry does not establish a gray pine or blue-oak species match. Avoid importing PNW Douglas-fir/aspen/black-cottonwood diagnostic candidates into this community simply because they are available.

### CV-RIPARIAN — Valley-foothill riparian woodland and forest

**Context:** riverbanks, sloughs, floodplains and terraces. This profile should be selected from water/terrain context, not merely from the Central Valley ecoregion.

**Canopy and subcanopy candidates:**
- Fremont cottonwood (*Populus fremontii*) on low terraces;
- willows (*Salix* spp.) along active channels and wet margins;
- valley oak (*Quercus lobata*) on higher terraces;
- western sycamore (*Platanus racemosa*), boxelder (*Acer negundo*), white alder (*Alnus rhombifolia*) and Oregon ash (*Fraxinus latifolia*) as site-dependent associates.

**Understory candidates:** willows, California blackberry (*Rubus ursinus*), blue elderberry (*Sambucus* spp.), California wild grape (*Vitis californica*), poison oak and other moisture/site-dependent shrubs and vines.

**Structure:** layered hardwood stands with a moisture/terrace gradient. Low river terraces favour cottonwood and willow; intermediate terraces support mixed hardwood; higher terraces can favour valley oak. This should not become one fixed mixed list at every river edge.

**Asset implications:** the registry's three generic `poplar` tree records are not verified Fremont cottonwood. The temporary PNW black-cottonwood diagnostic is not evidence of a Fremont cottonwood match. No verified willow, sycamore, alder or ash tree family was identified in the registry cross-check. Record a representation gap until a mesh is identified and inspected.

### CV-VERNAL — Vernal pools and seasonal wetlands

**Context:** shallow depressions over restrictive subsurface layers, seasonally inundated during cool wet months and drying during the warm season. These are ephemeral wetland mosaics embedded within grassland, not permanent ponds or generic marsh forest.

**Structure:** low seasonal herbs, grasses, sedges and pool-margin vegetation; very low woody cover within pool basins. Surrounding grassland can remain visually dominant. Seasonal water and vegetation state should eventually be considered separately from static species selection.

**Asset implications:** generic low groundcover may represent broad visual structure, but the registry does not currently establish vernal-pool plant taxa. Do not fill the pool basin with generic trees, ferns, or permanent wetland shrubs. No seasonal simulation is proposed in this research note.

### CV-URBAN — Urban, agricultural and planted vegetation

**Context:** streets, parks, gardens, orchards, windbreaks, irrigated yards and other managed land.

This profile must remain separate from native/wild communities. Planted trees can be non-native or drawn from a broader horticultural palette. Agricultural land should not be mistaken for natural grassland or oak savanna. Existing generator paths for towns, parks, gardens, roadside rows and OSM planting should not inherit the wild-community species rules blindly.

**Asset implications:** retain the existing planted/decorative selectors as a separate design layer until their asset sets have been audited. Eucalyptus and other introduced plantings may be appropriate in some managed settings but must not be used as evidence for native Central Valley woodland composition.

## Registry cross-check and representation gaps

The current registry and inventory provide only cautious candidate groups:

| Ecological requirement | Registry evidence | Current assessment |
|---|---|---|
| Valley oak / blue oak canopy | Generic `oak` tree family/path hints | Visual proxy candidate only; no species assignment |
| Fremont cottonwood | Three `poplar` tree records | Genus/common-name hint only; not verified *P. fremontii* |
| Willow, sycamore, alder, ash | No clearly named corresponding tree family in the reviewed registry records | Representation gap pending deeper asset/path and visual review |
| Native perennial grasses / vernal-pool herbs | Generic grass/groundcover records | Broad structural candidates; no species-level match |
| Shrubs and understory | Several generic shrub/bush and groundcover records | Must be reviewed by visual form and technical status; not a native species palette |
| Deadwood / fallen wood | Generic oak deadwood variants | Could support woodland floor variation only after role/appearance checks |

Important cautions:
- The registry deliberately leaves `taxonomy` and `ecology` unknown where evidence is absent.
- The Aspen/Birch naming conflict remains unresolved; do not treat aspen-like models as Central Valley riparian cottonwood.
- Poplar filenames do not distinguish Fremont cottonwood from black cottonwood or other poplars.
- A generic oak family does not distinguish valley oak, blue oak, interior live oak, coast live oak, or ornamental oak.
- Static validator status is not in-game or visual approval.

## Proposed selection contract (research-level only)

A future resolver should return a community profile from multiple inputs, not a single state/longitude flag:

1. **Biogeographic/ecoregion gate:** ECO_ID 385 is a regional context, not sufficient to choose among all six profiles.
2. **Climate gate:** retain the exact in-game EKG1 climate as a constraint; do not use Csa as a species selector.
3. **Habitat/landform gate:** distinguish open valley plain, foothill slope, river/floodplain terrace, vernal-pool basin and managed urban/agricultural land.
4. **Vegetation layer:** resolve canopy, shrub, herb/grass, wetland, deadwood and planted vegetation independently.
5. **Asset validation:** choose only from models with verified existence and suitable technical/visual status; keep unknown taxonomy unknown.
6. **Fallback:** if no suitable asset exists for a layer, use an explicit neutral visual fallback or omit that layer rather than importing an unrelated regional species.
7. **Determinism:** when stable coordinates exist, use coordinate-seeded variation within the selected community; do not make a whole region a uniform random mix.

No numeric species weights are proposed yet. The registry does not currently contain enough visually and taxonomically verified Central Valley assets to justify them.

## Phase 5 findings

1. Sacramento's Central Valley grassland label must not be conflated with the Csa climate group or with California foothill oak woodland.
2. At minimum, grassland, valley-oak savanna, foothill oak woodland, riparian forest, vernal pools and managed planting require separate profiles.
3. Riparian species should follow water proximity and terrace elevation; a single river-edge mixture would erase the main ecological gradient.
4. Vernal pools are seasonal wetlands embedded in grassland, not permanent marsh forest.
5. The current registry has broad oak/poplar/groundcover morphotypes, but no verified Central Valley species palette. This is a real asset coverage gap, not a reason to invent taxonomy.
6. The current global three-species diagnostic remains untouched and is not a permanent ecological design.
7. Next evidence priorities: visually inspect generic oak/poplar/shrub/grass candidates; audit tree and groundcover paths from the installed VFS; obtain representative foothill, floodplain and vernal-pool test coordinates; and only then prepare Phase 6 integration design.

## Sources

1. USGS USNVC, Valley Oak Upland Woodland Alliance: https://data.usgs.gov/usnvc-explorer/unitDetails/899471
2. USGS USNVC, Californian Perennial Grassland Group: https://data.usgs.gov/usnvc-explorer/unitDetails/848782
3. NatureServe Explorer, California Central Valley and Southern Coastal Grassland: https://explorer.natureserve.org/Taxon/ELEMENT_GLOBAL.2.722739/California_Central_Valley_and_Southern_Coastal_Grassland
4. US Forest Service FEIS, Fire Regimes of Woody Riparian Communities of the Central Valley, California: https://research.fs.usda.gov/feis/fire-regimes/woody-riparian-communities-central-valley-california
5. US Forest Service, Region 5 Field Guide Appendix E, Central Valley vegetation composition types: https://www.fs.usda.gov/nrm/documents/fsveg/cse_user_guides/R5FG_appendix.pdf
6. California Department of Fish and Wildlife, California's Vernal Pools: https://wildlife.ca.gov/Conservation/Plants/Vernal-Pools
7. Sacramento County, South Sacramento Habitat Conservation Plan, Biological Resources Setting: https://landuse.saccounty.gov/sshcp/ch03/
8. US Forest Service FEIS, Blue Oak (*Quercus douglasii*): https://research.fs.usda.gov/feis/species-reviews/quedou
9. US Forest Service FEIS, Valley Oak (*Quercus lobata*): https://research.fs.usda.gov/feis/species-reviews/quelob
10. California Department of Fish and Wildlife, Atlas of the Biodiversity of California: https://wildlife.ca.gov/Data/Atlas

## Status

Phase 5 regional research note only. No ecological assignments were written into the registry. No Lua, runtime selector, generator, asset, archive, climate data, temporary diagnostic mix, or branch history was changed. This note does not authorize Phase 6 integration design or Phase 7 implementation; those remain separate steps requiring review and explicit approval.
