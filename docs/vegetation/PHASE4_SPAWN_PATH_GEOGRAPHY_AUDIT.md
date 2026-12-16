# Phase 4 — Spawn-path and geographic-rules audit (initial pass)

Branch: feature/earthng-1.3-radar  
Scope: static source review of vegetation selectors, climate/region classification, ground cover and runtime spawning. No code or asset changes were made.

## Source snapshot reviewed

| File | Reviewed role | Blob SHA |
|---|---|---|
| mod/lua/ge/extensions/e2r/generator.lua | Main procedural vegetation selectors, placement candidates, OSM rows/points, climate-specific sets | ea3611819f7bdebdf3701b3002578f118ef66a24 |
| mod/lua/ge/extensions/e2r/flora.lua | Species/stand model, region and climate communities, planted vegetation and optional Flora Pack | e508b4bc08ddd14b7d709beccdf42ded4a3895e9 |
| mod/lua/ge/extensions/e2r/biome.lua | Köppen climate grid, broad climate groups, latitude/longitude heuristics and palm eligibility | 248cd0a6925060a6c4563d845389af8c473bc8ed |
| mod/lua/ge/extensions/e2r/world.lua | Actual ForestItemData/Forest and TSStatic spawning, queues, far/near streaming | f233a5a7b2221e1929972cf93e6375c793aa2691 |
| mod/lua/ge/extensions/e2r/turf.lua | Engine GroundCover sets and climate-based ground-cover switching | 3eae6d77dc71f48b769c8a758d025ecdbd164471 |
| mod/lua/ge/extensions/e2r/detail.lua | Near-camera grass and loose-rock cell streaming | fabf57e8d8e6578fff1e1348bc36e5b0089cfe00 |

The branch ref is treated as the source of truth. These blob SHAs identify the exact reviewed file contents; this report does not claim an in-game test.

## 1. Spawn-path map

| Path | Selector and inputs | Placement/use class | Runtime route and caveats |
|---|---|---|---|
| Natural forest polygons | generator.lua candidate lattice -> bio.zone -> bio.standAt -> flora.lua stand/weighted species -> flora.plant; otherwise bio.species and VEG.have fallback | Wild canopy in mapped forest polygons; OSM leaf_type/wood tags can override conifer/broadleaf mix | Tree and shrub shapes go through world.lua vegetationShape -> ForestItemData/Forest when available; TSStatic fallback if Forest support fails. Current global diagnostic overrides canopy selection. |
| Open ground, copses and sparse trees | generator.lua open-ground/copse candidate generation -> biome climate and woodland chance -> bio.species or flora.lua stand where a regional zone is active | Wild/sparse trees and shrubs on unclassified ground, pasture and clearings | Same Forest path for eligible tree/shrub shapes. This is not the same as a mapped forest polygon; its density is heuristic. |
| Towns, parks, gardens, orchards and residential yards | bio.plantTree -> flora.lua planted(kind, zone, ...) -> SETTLED or SETTLED_WORLD; generator fallback town/park/garden sets | Deliberately planted/decorative or agricultural trees and shrubs | Distinct from natural stands in the normal selector. The global diagnostic still overrides canopy models. |
| Mapped individual OSM tree points | generator.lua point.kind == tree -> VEG.tree | Surveyed single trees | Bypasses the flora species/stand selector and uses one global shape. During the current diagnostic, TREE is the first available Pacific Northwest diagnostic shape. |
| Mapped OSM tree rows | generator.lua natural=tree_row lattice, tags.leaf_type; broadleaf rows may use flora.lua.planted; conifer rows use ROW_CONIFERS | Surveyed avenues, roadside rows and shelter belts | Broadleaf rows can be region-aware when flora is active. Conifer rows use a fixed spruce/pine/thuja candidate list. Diagnostic model substitution still applies. |
| Inferred street-tree props | generator.lua streetProps treeAt callback -> town, palmFan or Mediterranean set based on bio.at | Decorative street planting inferred from urban context, not a wild stand | Shares the same global diagnostic set override. Its palm choice is a coarse climate category, not a species-range lookup. |
| Wetlands and riparian edges | bio.standAt detects wetland/water proximity and uses zone.wet; wetland tags distinguish bog from other wetland; bank herbs use flora.lua LAYERS | Wetland stands, alder/willow-type edges, reeds and wet herbs | Tree/shrub meshes use Forest; small herbs/reeds are flora-pack-dependent. Bank-layer vegetation is absent where the optional pack has no usable models. |
| Beaches and palms | generator enables beach lattice from tile-centre climate; bio.species returns palmCoco for rainforest/savanna and palmFan otherwise | Coastal planting/scatter | Beach selector is climate-gated at tile level, but the selected palm species is not checked against a local native-range dataset. |
| Shrubs, grasses, flowers, ferns, dryland plants and rocks | generator.lua scatter/bio.decor/bio.layerSet; biome group, surface, elevation and cover kind; stock model sets from East Coast USA, Utah, Johnson Valley, Italy, West Coast USA and Jungle Rock Island | Natural understory and ground detail, plus lawn/park/yard detail | Many low plants are TSStatic/detail.lua streamed cells. Grass/rock paths do not use the ForestItemData path. |
| Forest floor and dense engine ground cover | turf.lua GroundCover definitions; world.lua LIMIT.turfPlace -> biome.lua place -> turf.setOf -> turf.setPlace | Grass, wet grass, dry grass, broadleaf/conifer floor and climate-specific ground cover | Separate engine GroundCover system on a hidden TerrainBlock. Uses stock level definitions and materials, not the vegetation asset registry. |
| Far trees and imposters | generator.lua distant/farCards uses the same candidate and species selectors, then VEG.card; near/far candidate sequence is intended to remain consistent | Horizon/far representation | Not a separate ecological selector, but it has a separate representation and needs visual validation against near models. |
| User-authored/editor objects | generator.lua editorObject/manual shape path | Explicitly placed objects | Preserves authored shape/rotation/scale and bypasses ecological selection. This is expected; do not silently rewrite user placements. |

## 2. Geographic decision chain

1. generator.lua enables biome logic only when the biome module, a geographic transform and the climate grid are available. Otherwise the generator falls back to its earlier latitude/configuration and vegetation-set logic.
2. biome.lua reads a 1-arc-minute Köppen-Geiger 1991–2020 grid, jitters class boundaries, and groups the 30 climate classes into broad categories: rainforest, savanna, desert, steppe, Mediterranean, temperate, boreal, tundra and ice. The source file explicitly describes these as artistic vegetation rules over climate data, not a measured vegetation map.
3. biome.lua.place() also derives west from the single condition longitude < -30, australia from a broad longitude/latitude rectangle, and pacificNorthwest from a fixed rectangle (longitude -125 to -116.5, latitude 42 to 49.5) intersected with temperate/boreal climate.
4. generator.lua.bio.zone() first uses Ukraine-specific flora zones when the coordinates are inside flora.lua.BOX. Outside that box it asks flora.lua.worldZone() for a climate community.
5. flora.lua.worldZone() uses the Pacific Northwest community in its special rectangle, otherwise maps the climate group to a broad global community. It declines several areas (Australia, western steppe, and some American desert) and only activates most global communities when the optional Flora Pack supplies at least 60% of the weighted canopy species as its own models. The PNW community is the stock-model exception.
6. If no flora community is active, generator.lua.bio.species() selects broad climate-specific stock sets. If a flora community is active, flora.lua selects a species and then a model/proxy by height.
7. turf.lua independently maps biome climate groups to GroundCover definition sets. Its setOf() uses the same place.west heuristic for Mediterranean and western steppe ground cover.

This chain means the current system is a climate-and-region heuristic with optional model-availability gates, not a global ecoregion/species-range intersection.

## 3. Confirmed findings and risks

### F4-01 — Global Pacific Northwest diagnostic currently supersedes ecological canopy selection

**Status: confirmed source behavior; intentional temporary diagnostic.**

- generator.lua defines DEBUG_NORTHWEST_TREE_GROUPS and sets DEBUG_ALL_TREES_NORTHWEST when at least two groups are present in the VFS; if not, it falls back to the tested East Coast Douglas fir when available.
- VEG.have() replaces the tree sets in DEBUG_TREE_SETS with the global diagnostic list.
- flora.lua.load() supplies the same diagnostic stock group to every non-shrub/non-herb/non-dead species when enabled. flora.lua.plant() redirects all canopy species to spruce, and flora.lua.on() enables the flora replacer globally while the diagnostic is active.
- Consequence: climate, natural-zone and planted-species selectors still execute, but their chosen canopy species no longer determines the rendered canopy model. The current three-model visual mix is not a valid test of geographic correctness.
- Action: preserve this behavior. When the user separately approves implementation, remove/replace the diagnostic only after the region-aware selector is ready and tested.

### F4-02 — west is a longitude hemisphere heuristic, not a North American/ecoregion test

**Status: confirmed code behavior; ecological impact requires region-by-region review.**

- biome.lua.placeOf() sets west = lon < -30.
- generator.lua.bio.species() uses p.west to select West Coast USA oak, pine, chaparral and Mediterranean tree sets for western Mediterranean/steppe/desert climate cases.
- turf.lua.setOf() also maps western Mediterranean climate to the Pacific ground-cover set and western steppe to the Great Basin basin set.
- A longitude test can include western South America and other western longitudes; it does not prove that a point belongs to the California flora or a Great Basin community.
- Action: replace the binary west/east switch in a future approved design with an explicit biogeographic/region key. Retain the current heuristic only as a documented visual fallback until then.

### F4-03 — Palm eligibility is broad and is not species-range-aware

**Status: confirmed code behavior; exact placement impact requires geographic test cases.**

- biome.lua.placeOf() enables palms for all rainforest/savanna climates, selected desert/steppe/Mediterranean climate classes under broad absolute-latitude cutoffs, and selected temperate classes under another cutoff.
- generator.lua.bio.species() selects palmFan or palmCoco from broad climate group, not from the native range of the palm species.
- The beach path enables palm planting for rainforest/savanna or hot climates with p.palms; for non-rainforest/non-savanna hot climates it selects palmFan. Inferred street trees use palmFan for desert, savanna and rainforest groups.
- Botanical context: Kew POWO lists the native range of Cocos nucifera as Central Malesia to the southwest Pacific; Phoenix dactylifera as Arabian Peninsula to southern Pakistan; and Washingtonia filifera var. robusta (including the synonym W. robusta) as native to northwestern Mexico, principally southern/central Baja California. Cultivation and naturalisation outside these ranges are separate facts.
- Action: distinguish native wild palms from planted/ornamental palms. Give each palm candidate its own native-range and cold/moisture limits; do not let the generic palms boolean imply that one fan-palm or coconut model is valid across every eligible climate.

### F4-04 — The Pacific Northwest region is a rectangle, not a mapped ecoregion

**Status: confirmed code behavior; boundaries need spatial validation.**

- biome.lua uses a fixed -125..-116.5 longitude and 42..49.5 latitude box plus temperate/boreal group to select pacific_northwest.
- flora.lua then applies a community with Douglas fir, pine, spruce, fir, larch, western aspen, black cottonwood, alder, willow and generic supporting species.
- The rectangle is a useful first-pass region but spans multiple coastal, mountain, inland and high-elevation settings. The climate group alone does not distinguish those ecological communities.
- Action: use ecoregion/biogeographic units plus elevation and moisture/habitat filters before assigning wild communities.

### F4-05 — Runtime species names are more specific than some asset evidence

**Status: confirmed mismatch between registry evidence level and runtime labels; proxy intent is partly documented.**

- Phase 3 registry evidence keeps generic oak and beech at genus level, aspen/poplar at genus level, and the Snowy Mountain poplar models at generic poplar level.
- flora.lua labels species such as oak as Quercus robur, beech as Fagus sylvatica, and black_cottonwood as Populus trichocarpa. Its black_cottonwood stock list uses trees_poplar/s_poplar_large_01..03 plus generic aspen stand-ins. Its birch stock list also uses trees_aspen assets; the western_aspen set uses trees_birch folder paths with tree_aspen basenames.
- spruce, fir and larch intentionally use Douglas-fir model stand-ins; this is acceptable as a visual proxy only if the proxy relation stays explicit.
- Action: maintain two separate concepts in the future data model: ecological species selected for a location, and the visual asset/proxy used to represent it. Do not promote generic asset identity to a verified species because the flora rules use a more specific ecological name.

### F4-06 — Mapped individual OSM trees bypass regional species selection

**Status: confirmed source behavior.**

- The individual point.kind == tree path in generator.lua uses VEG.tree directly.
- Mapped natural=tree_row lines have a separate path and can use flora.lua.planted() for broadleaf rows, while conifer rows use the fixed ROW_CONIFERS list.
- Action: preserve explicit OSM species/genus/cultivar tags when present; otherwise route unknown single-tree points through the same local planted/wild selector used by the relevant context, rather than one global model.

### F4-07 — Ground-cover geography is a separate system and shares the coarse west heuristic

**Status: confirmed source behavior; not a runtime failure claim.**

- turf.lua creates engine GroundCover objects on a hidden TerrainBlock, with definitions sourced from Hirochi Raceway, West Coast USA, Driver Training, East Coast USA, Italy, Utah, Johnson Valley, Jungle Rock Island, Small Island and Cliff.
- turf.lua.setOf() maps biome groups to temperate, Atlantic, subtropic, taiga, steppe, Great Basin, Mediterranean, Pacific, desert, savanna and tropics sets. The Pacific set is selected for any Mediterranean climate with place.west; the basin set for any western steppe climate.
- This is independent of the tree registry and generator's scattered 3D grass/flowers/rocks. It needs its own asset provenance and geography audit.
- Action: track GroundCover definition/item/material dependencies separately from DAE scatter assets, then use the same region resolver as trees and shrubs.

### F4-08 — Climate groups are not ecoregions or native species ranges

**Status: confirmed design limitation, explicitly documented in biome.lua.**

- Köppen climate class is useful for broad filters and tree-line/snow-line heuristics, but climate similarity does not establish shared native flora.
- flora.lua.worldZone() intentionally describes broad climate communities where the pack has sufficient models; it is not a complete global flora database.
- Action: intersect climate, ecoregion/biogeographic region, habitat/landform, elevation and moisture. Keep urban planting policy separate from natural range.

### F4-09 — Wetland, ground-layer and far representations need separate acceptance criteria

**Status: confirmed separate selectors; ecological/visual quality not yet verified.**

- Wetland trees use Z.wet when the placement is a wetland or the point lies in the configured water-edge band; bogs are handled separately.
- Bank reeds/cattails and forest-floor/herb layers depend on flora-layer model availability; several of those layers are Flora Pack-only. Stock bushes, grasses, flowers, ferns and deadwood have separate fallback/scatter paths.
- Far trees use the same selected candidates but can be represented as cards/imposters; world.lua streams Forest items by shape kind and falls back to TSStatic if Forest support fails.
- Action: audit these categories by habitat and intended role, and visually validate near/far transitions independently. Do not treat technical presence as proof of ecological or visual suitability.

## 4. Geographic test cases for the next audit pass

These are test regions, not approved species assignments:

| Test area | Why it matters |
|---|---|
| Pacific Northwest coast vs Cascade interior vs inland Columbia Plateau | Tests the single PNW rectangle across distinct ecoregions, moisture and elevation. |
| California Mediterranean climate vs central Chile | Tests the current longitude-based West Coast proxy and the pacific turf set. |
| Mojave/Great Basin vs Sonoran/Chihuahuan deserts | Tests western desert limits, the 35.5° saguaro cutoff and hot-desert shrub/palm rules. |
| Mediterranean basin vs Cape region vs southwest Australia | Tests whether west/australia heuristics misclassify analogous climates. |
| Arabian Peninsula vs Sonoran coast vs subtropical urban coasts | Tests date-palm, fan-palm and coconut-palm separation, including planted vs wild use. |
| Tropical Indo-Pacific vs tropical Americas/Africa | Tests the use of coconut and generic tropical assets outside their native ranges, while allowing documented cultivation where intended. |
| Ukraine Polissia, forest-steppe, steppe, Carpathian belts and Crimea | Tests the existing high-detail regional flora separately from the global climate fallback. |

## 5. Recommended order of work

1. Preserve the current three-model diagnostic and all working-tree/branch history.
2. Build a single region resolver that returns a stable region/ecoregion key rather than only west, australia or broad climate group.
3. Separate wild, wetland/riparian, urban/park, garden/orchard, roadside/OSM, agricultural and decorative placement policies.
4. Reconcile runtime species labels with the Phase 3 registry, recording proxy models separately from confirmed asset identity.
5. Audit and re-key tree/shrub/palm sets, then separately re-key turf GroundCover sets.
6. Add coordinate-based selector tests for the regions above, including both Flora Pack present and absent.
7. Only after the user reviews and approves the design may Phase 7 generator integration begin. No runtime edits are part of this audit.

## 6. Sources

- FAO overview of Terrestrial Ecoregions of the World (TEOW): 867 terrestrial ecoregions, biogeographic units defined by shared natural communities and environmental conditions: https://www.fao.org/land-water/land/land-governance-and-planning/land-resources-planning-toolbox/detail/terrestrial-ecoregions-of-the-world-%28teow%29/en
- Kew POWO, Cocos nucifera: native range Central Malesia to southwest Pacific: https://powo.science.kew.org/taxon/666160-1
- Kew POWO, Phoenix dactylifera: native range Arabian Peninsula to southern Pakistan: https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:668912-1
- Kew POWO, Washingtonia filifera var. robusta (synonym W. robusta): native range in northwestern Mexico, southern/central Baja California: https://powo.science.kew.org/taxon/267791-2

## Scope confirmation

This is a documentation-only audit. No source code, generator/flora/biome/turf runtime file, registry record, model, archive, working mix, branch history or game behavior was modified. No in-game result is claimed.
