# Phase 6 — Vegetation integration design

Date: 2026-12-17  
Branch: `feature/earthng-1.3-radar`  
Scope: approved engineering design and staged implementation reference. Phase 7 implementation is authorized; the current runtime integration remains partial.

## 1. Decision boundary and current baseline

This proposal translates the Phase 4 spawn-path audit and Phase 5 regional community matrix into a future implementation contract. It does not approve any new species-to-mesh assignment.

The former global three-group diagnostic mix (Douglas fir, western aspen, black cottonwood) has been retired. The main generator's regional/climate selectors are restored. This is not a species-accurate global palette and does not imply every regional asset has been validated.

Hard constraints:

- No edits to `generator.lua`, `flora.lua`, `biome.lua`, `turf.lua`, `detail.lua`, `world.lua`, runtime registry data, assets or archives in Phase 6.
- Do not rewrite generic `static()` scene creation or post-process arbitrary scene objects.
- Preserve the existing VFS availability checks and fallback flow.
- `generator.lua`'s large `build()` function is close to LuaJIT's 60-upvalue ceiling. Any future state must be stored on an existing module table or a dedicated context table, not captured as another standalone local in `build()`.
- Do not treat archive inventory, a parseable DAE, a forest definition reference, or a filename as proof of botanical identity or in-game visual suitability.
- The user approved proceeding with Phase 7 implementation on 2026-12-17. Do not treat the design-only restriction in older notes as active.

## 2. Existing implementation surfaces confirmed on the branch

The design is based on the current source, not function-name guesswork:

| Surface | Current responsibility | Integration implication |
|---|---|---|
| `mod/lua/ge/extensions/e2r/biome.lua` | Reads climate blocks, applies dither/regional handling, creates a place context including climate group/class and broad flags such as west, Australia and PNW. | Keep climate as one environmental input. Add biogeographic context separately; do not turn longitude or Köppen group into an ecoregion. |
| `mod/lua/ge/extensions/e2r/flora.lua` | Species definitions, stock stand-ins, optional `/art/shapes/earthng/flora/flora.json` manifest, Ukraine zone/stand selection, world climate zones and Flora Pack-only layers. | Keep botanical identity, structural proxy identity and pack availability distinct. |
| `mod/lua/ge/extensions/e2r/generator.lua` | Owns the primary vegetation sets, `VEG.have()` availability/fallback, `VEG.use()` warm-up tracking, forest/town/park/garden/roadside/OSM placement, climate-specific sets and generated ground scatter. | The future resolver should feed these selectors before placement. Do not substitute shapes in scene creation. |
| `mod/lua/ge/extensions/e2r/turf.lua` | Independently maps biome place to stock GroundCover sets and maintains GroundCover layer/material data. | Ground layer must consume the same community/habitat context, but keep its own compatible resolver and asset availability checks. |
| `mod/lua/ge/extensions/e2r/detail.lua` | Streams near/mid/far detail-cell tufts and grass-like objects around the camera. | Detail scatter and GroundCover must agree on ground-layer role, density and dryness; they are not one renderer. |
| `mod/lua/ge/extensions/e2r/world.lua` | Creates `ForestItemData` and a shared `Forest`, batches crown insertion/removal, and retains TSStatic fallback if Forest creation fails. | Keep selection upstream of this renderer. Preserve forest batching, tile ownership, streaming and fallback behavior. |
| Phase 2 validator / asset inventory | Archive-level DAE, forest placement, managed-item, material and texture checks. | Use evidence labels as gates; validator output is not runtime verification. |

Relevant source facts:

- `VEG.have(name)` filters missing shapes through `FS:fileExists`, caches the result, and falls back through `VEG.fallback` when a set is empty.
- `VEG.use(name)` records climate-specific sets for warm-up and then calls `VEG.have()`.
- The current regional stock families include Utah juniper/desert assets, Johnson Valley desert shrubs and groundcover, West Coast USA oak/radiata pine/eucalyptus/shrub/fan-palm assets, Jungle Rock Island tropical/coconut assets, and Italy Mediterranean assets.
- `flora.lua` checks the optional manifest and chooses pack models or stock stand-ins. `M.worldZone()` currently gates broad world zones on the availability of their own canopy models (normally a 60% weighted threshold); the PNW stock-backed zone is treated specially.
- `turf.setOf(place)` is an independent climate-group mapping. For example, the current canopy PNW path and the turf set can differ for Vancouver.
- `world.lua` uses `ForestItemData`/shared `Forest` for eligible tree/bush shapes and falls back to TSStatic when Forest support fails. Grass and rocks intentionally remain outside that Forest path.
- `detail.lua` expands streamed detail cells into near/mid/far tufts. The same ground sample and deterministic cell layout must not acquire a different ecological identity at the ring boundary.

## 3. Proposed context and data model

Use a two-stage model: resolve *where and what habitat* first, then resolve *which representation* for each vegetation layer and placement origin.

### 3.1 Resolved place context

Proposed immutable result (names illustrative; final field names must be checked against the Phase 7 Lua style and tests):

| Field | Meaning | Evidence / rule |
|---|---|---|
| `realm` | Broad biogeographic realm (Nearctic, Neotropic, Afrotropic, Indomalayan, Australasia, Palearctic). | RESOLVE/ecoregion crosswalk; never infer from longitude alone. |
| `ecoregionId` / `ecoregionKey` | Stable ecoregion identity, e.g. RESOLVE ECO_ID plus normalized internal key. | Geographic polygon lookup; ecoregion is context, not a local habitat claim. |
| `biomeKey` | Broad biome family (temperate conifer, grassland-savanna, desert-xeric shrubland, Mediterranean woodland-scrub, tropical moist forest, etc.). | Ecoregion reference plus climate compatibility. |
| `communityKey` | Ecological community profile, e.g. Puget maritime forest, Great Basin sagebrush steppe, Mojave creosote scrub, Cape fynbos. | Phase 5 profiles; must be explicit, not derived from biome label alone. |
| `habitatKey` | Local structural habitat: closed forest, open woodland, grassland, riparian, wetland, dune, wadi, heath, saline basin, floodplain, white-sand, etc. | Requires land cover, terrain, hydrography, soil/substrate or explicit map evidence. Unknown remains `unknown`; do not fabricate it from a city point. |
| `landUseKey` | Wild, managed urban, park, garden/orchard, agricultural, roadside, mapped OSM, editor-authored. | Placement source and map features, not botanical geography. |
| `climateGroup`, `climateClass` | Existing biome reader output. | Retain as environmental filters and fallback inputs. |
| `elevationBand`, `wetnessClass`, `substrateKey`, `disturbanceKey` | Optional refinements. | Only populate when a data source exists; nil/unknown is valid. |
| `confidence` / `provenance` | Which source selected the context and its confidence. | Record whether polygon, climate, terrain, land-cover, hydrology or explicit authoring contributed. |

Resolution precedence:

1. Explicit editor-authored classification, if present, wins for that authored object.
2. Explicit OSM land-use/vegetation tags and mapped tree features inform managed/mapped placement, not native community identity by themselves.
3. Geographic realm/ecoregion establishes broad biogeographic bounds.
4. Climate is a compatibility filter, not a species/community selector by itself.
5. Habitat/land-cover, terrain/elevation, hydrology and substrate refine the community where data is available.
6. If local evidence is missing or contradictory, return a conservative coarse context and mark the unresolved fields. Never guess a precise habitat.

### 3.2 Community profile

A community profile should describe composition and structure, not merely a list of tree meshes:

- identity: `key`, realm/ecoregion membership, biome family, habitat compatibility;
- canopy: role classes, target height ranges, canopy closure/density, deciduous/evergreen/mixed structure;
- subcanopy / small trees;
- shrub and heath layer;
- herb / grass / reed / fern / vine / epiphyte ground layers;
- deadwood / snags / logs / stumps;
- wetland/riparian modifiers;
- open-ground fraction and patchiness;
- elevation, moisture, substrate and disturbance constraints;
- managed-planting exclusions and permitted cultivated species;
- fallback profile and evidence requirements.

Profiles must support mosaics. A single ecoregion can contain forest, wetland, grassland, riparian corridor, heath and managed land; the resolver must not paint one community uniformly over the entire ecoregion.

### 3.3 Layer and asset records

Keep ecological taxon and visual representation as separate fields.

| Record | Required fields |
|---|---|
| Layer policy | `layerKey`, `role`, density/spacing range, height range, allowed habitats, exclusions, near/far policy. |
| Species/taxon | accepted name, synonyms, native range evidence, cultivated/introduced status, provenance source. |
| Asset candidate | exact VFS path, archive/source level, DAE/CDAE presence, forest/managed-item reference, material dependencies, role hint, dimensions/height, evidence statuses. |
| Asset assignment | candidate ID, intended structural role, target community/layer, proxy-vs-species flag, scale range, availability fallback, approval provenance. |
| Placement policy | origin (wild lattice, wetland, OSM point/row, town, park, garden, roadside, editor), transform and density rules. |

A generic proxy must be labelled as a proxy. A radiata pine mesh must not silently become a taxonomically verified native pine in another realm.

## 4. Existing spawn-path mapping to the proposed resolver

| Existing path / source | Current selector and representation | Proposed context use | Layer / treatment |
|---|---|---|---|
| Natural forest lattice / ordinary wild canopy | `generator.lua` vegetation sets and `bio.species`/Flora stand selection; `VEG.have()` availability gate; eligible trees enter `world.lua` Forest. | Resolve community + habitat + elevation/moisture; select canopy profile and stand structure before placement. | Wild canopy and subcanopy. |
| Forest stand composition (Flora species path) | `flora.lua` `M.zone`, `M.stand`, `M.tree`, `M.plant`; pack model or `STOCK` stand-in. | Use realm/ecoregion community profiles, while retaining existing Ukraine zones as a fully explicit regional profile. | Species-aware canopy where evidence exists; otherwise structural proxy. |
| Climate-specific broad canopy sets | `VEG.use()` / `VEG.have()`: `juniper`, `oakWest`, `pineWest`, `eucalyptus`, `med`, `medPine`, `tropical`, etc. | Replace broad climate/longitude shortcuts incrementally with community-to-layer mapping, not a wholesale rewrite. | Wild canopy, only where community and habitat allow. |
| Shrubs and dry plants | `bush`, `desertShrub`, `desertShrubHot`, `chaparral`, `chaparralWest`, `tropicalBush`, `tundraShrub`, `desertPlants`. Some are Forest shapes, some detail scatter. | Community + substrate + moisture + open-cover fraction. Keep tall shrub, low shrub and herbaceous dry plant separate. | Shrub, heath, succulent/low scrub and dry herb layers. |
| Wetland / bank / riparian | Existing wet selector, water-edge reach, bog/wetland kind handling, Flora bank layer where pack models exist. | Habitat/hydrology must distinguish swamp, marsh, reedbed, wet meadow, riverbank, floodplain and flood-water type where known. | Riparian trees, reeds/sedges, wet herbs and wet ground layer. |
| Town / residential planted trees | `VEG.town`, `VEG.garden`, yard-built share and `flora.lua` settled/yard selection. | Use land-use/settled context and a managed planting palette, not the wild native community. | Street/courtyard/yard trees and shrubs; cultivated species permitted with explicit status. |
| Parks and park woods | `VEG.park`, `VEG.parkWood`, park lawn and park lattice. | Park design is a managed layer. A wooded park may borrow a local visual palette but must not be reclassified as wild forest. | Park canopy, ornamental trees, lawn and park understory. |
| Gardens / orchards / plots | `VEG.garden`, Flora `plot` layer and crop-specific paths. | Use crop/orchard/managed context and explicit planting records; no native-range enforcement on cultivated crops. | Orchard, kitchen garden, crop rows and ornamental beds. |
| OSM single-tree nodes | Separate single-tree selection (documented in generator near tree-set declarations); mapped tree placement is not forest lattice. | OSM species/genus/name and natural/managed tags, if supplied, take precedence for that mapped feature; otherwise use managed or local structural proxy policy. | Mapped individual tree. Preserve mapped transform and identity confidence. |
| OSM tree rows / roadside rows | Separate row selection/spacing; current source comments distinguish mapped rows from forest thinning. | Resolve as mapped/managed linear planting; use row species tags where reliable, else managed roadside palette. | Linear canopy / windbreak / street row. |
| Roadside / settlement props | Roadside and street selectors, separate from ordinary wild stand; generic scene props may be created by other paths. | Only vegetation explicitly owned by this vegetation path may use the resolver. | Managed roadside trees/shrubs; never rewrite arbitrary scene objects. |
| Turf GroundCover | `turf.lua` `M.setOf(place)`, `M.SETS`, GroundCover definitions and layers. | Resolve compatible ground-layer community independently but from the same place context. Preserve existing material/level availability gates. | Lawn, forest floor, dry grass, heath, wetland, meadow, desert and crop ground cover. |
| Near detail-cell scatter | `detail.lua` cells; generator passes ground/cover samples and dry-tuft sets; meshes streamed around camera. | Use the same cell's resolved ground layer, habitat and deterministic seed as turf and canopy. | Near herbs, tufts, weeds, dry plants and detail proxies. |
| Far trees / billboard or imposter LOD | Selected tree shapes are consumed by BeamNG Forest/shape LOD; far/distant tile handling is a separate representation and transition concern. | Carry the same species/proxy assignment and stable per-placement identity into far representation. Do not independently reroll a different community or species. | Far canopy representation of the same placement. |
| Editor-authored / manually placed vegetation | Authored scene objects and transforms are not the generated wild lattice. | Exempt by default. Only opt in through explicit authored metadata or an explicit editor action. | Preserve exact authored shape, transform, materials and ownership. |

### Required resolver boundary

The proposed resolver should return a context/profile and role-level candidate sets. The existing placement algorithms remain responsible for coordinates, transforms, density, thinning, tile ownership and deterministic hashing. The renderer remains responsible for Forest/TSStatic/GroundCover/detail representation. This separation limits regression risk.

## 5. Candidate stock assets and evidence status

The following are exact VFS paths currently referenced by the branch source. Their presence is filtered by runtime VFS checks where the current selector uses `VEG.have()`; that does not make them visually approved or botanically identified. Inventory snapshot evidence and Phase 2 static checks are archive-level evidence only.

Evidence notation:
- `source_referenced`: exact path occurs in current runtime source.
- `inventory_candidate`: path/family appears in the retained stock inventory.
- `static_verified`: DAE structural validation passed in the Phase 2 report; apply only where the exact path is confirmed in that report.
- `runtime_verified`: exact path was observed rendering correctly in the intended path. Do not infer this from source reference.
- `visual_approved_proxy` and `species_verified`: not established by this table.

| Intended role / possible region | Exact VFS candidate paths | Current evidence and restrictions |
|---|---|---|
| Diagnostic canopy, PNW structural reference | `/levels/snowy_mountain/art/shapes/trees/trees_douglasfir/tree_tall_douglasfir_large_a.dae`; `...large_b.dae`; `...large_c.dae`; `...large_d.dae`; `/levels/snowy_mountain/art/shapes/trees/trees_douglasfir/tree_douglasfir_large_a.dae`; `/levels/east_coast_usa/art/shapes/trees/trees_douglasfir/tree_douglasfir_large_b.dae`; `/levels/snowy_mountain/art/shapes/trees/trees_birch/tree_aspen_forest_a.dae`; `...tree_aspen_forest_b.dae`; `/levels/snowy_mountain/art/shapes/trees/trees_poplar/s_poplar_large_01.dae` through `...03.dae`. | `source_referenced`; current diagnostic mix is user-reported working. The group is not an ecological approval for all PNW habitats. Aspen/poplar naming and identity must remain separate until provenance is verified. |
| East Coast broadleaf stock stand-ins | `/levels/east_coast_usa/art/shapes/trees/trees_oak/tree_oak_sml_a.dae`; `...tree_oak_forest_a.dae`; `...tree_oak_large_b.dae`; `/levels/east_coast_usa/art/shapes/trees/trees_beech/tree_beech_small_c.dae`; `...tree_beech_forest_a.dae`; `/levels/east_coast_usa/art/shapes/trees/trees_aspen/tree_aspen_small_a.dae`; `...tree_aspen_forest_b.dae`. | `source_referenced`; generic structural candidates and Flora stock stand-ins. Not confirmed as valley oak, blue oak, beech identity for all target regions, or native PNW species. |
| Great Basin / dry woodland canopy | `/levels/Utah/art/shapes/trees/Juniper/Juniper_tree_01.dae` through `Juniper_tree_04.dae`; `/levels/Utah/art/shapes/trees/Juniper/Juniper_ancient_01.dae`. | `source_referenced`; candidate for juniper-like structure only. Does not establish Utah juniper vs singleleaf pinyon or local range suitability. |
| Desert / dry shrub layer | `/levels/Utah/art/shapes/trees/Juniper/Juniper_bush_small_dry_01.dae`; `...small_dry_02.dae`; `...Juniper_bush_small_01.dae`; `...Juniper_bush_medium_01.dae`; `/levels/johnson_valley/art/shapes/trees/deserttrees/deserttree_bush_medium.dae`; `...deserttree_bush_medium_dead.dae`; `/levels/west_coast_usa/art/shapes/trees/spanishbayonet1.dae`; `...spanishbayonet2.dae`. | `source_referenced`; current comments explicitly describe some as stand-ins for creosote/mesquite. Not taxonomically verified as creosote, mesquite, sagebrush or bursage. |
| Desert low plants / dry grass | `/levels/Utah/art/shapes/groundcover/s_gc_utah_grey_bush_01.dae` through `...04.dae`; `/levels/johnson_valley/art/shapes/groundcover/s_gc_jv_dry_bush_01.dae`; `...s_gc_jv_dry_bush_03.dae`; `...s_gc_jv_dry_plant_01.dae`; `...s_gc_jv_dry_plant_02.dae`; `/levels/johnson_valley/art/shapes/groundcover/s_gc_dry_grass_01.dae` through `...04.dae`. | `source_referenced`; low-plant and tuft structural candidates. Exact native species identity unverified. |
| California / Mediterranean-like canopy | `/levels/west_coast_usa/art/shapes/trees/trees_oak/oak_a.dae` through `oak_d.dae`; `/levels/west_coast_usa/art/shapes/trees/trees_conifer/pine_radiata_small.dae`; `...pine_radiata_forest.dae`; `...pine_radiata_large.dae`; `...pine_radiata_weathered.dae`; `/levels/italy/art/shapes/trees/trees_italy/holm_oak.dae`; `...cork_oak_medium.dae`; `...cork_oak_large_1.dae`; `...olive.dae`; `...cypress_tree.dae`; `...maritime_pine.dae`. | `source_referenced`; visual proxy queue only. Italy and West Coast assets are not interchangeable with Cape fynbos, Chilean matorral or every California Central Valley habitat. |
| Mediterranean / chaparral shrubs | `/levels/west_coast_usa/art/shapes/trees/trees_shrub/shrub_a.dae` through `shrub_g.dae`; `/levels/west_coast_usa/art/shapes/trees/spanishbayonet1.dae`; `/levels/italy/art/shapes/trees/trees_italy/holm_oak_bush.dae`; `...cork_oak_bush_medium.dae`; `...scraggly_bush.dae`; `...maritime_pine_bush.dae`; `...generibush.dae`; `...fluffy_bush.dae`. | `source_referenced`; generic/region-specific structural proxies only; no automatic native identity in Cape/Chile/Southwest Australia. |
| Tropical canopy and palm structure | `/levels/jungle_rock_island/art/shapes/trees/trees_tropical_1/tro_tree_1_huge.dae`; `...tro_tree_1_filler_02.dae`; `/levels/jungle_rock_island/art/shapes/trees/trees_tropical_2/tro_tree_2_medium.dae`; `...tro_tree_2_filler.dae`; `...tro_tree_2_tiny.dae`; `/levels/jungle_rock_island/art/shapes/trees/trees_palm/palm_small.dae`; `...palm_short.dae`; `...palm_medium.dae`; `...palm_tall.dae`; `...palm_bend_sml.dae`. | `source_referenced`; tropical structural candidates. Coconut palm is not a universal tropical wild palm; separate cultivated coconut from native canopy and other palm taxa. |
| Tropical understory | `/levels/jungle_rock_island/art/shapes/trees/bush_tropical_1/tro_bush_huge.dae`; `...tro_bush_small.dae`; `/levels/jungle_rock_island/art/shapes/trees/bush_tropical_2/tro_bush_2_small.dae`; `/levels/jungle_rock_island/art/shapes/trees/tropical_wide_leaves/tropical_plant_01_a.dae` through `...03_a.dae`. | `source_referenced`; broadleaf understory proxy candidates. No verified Java-Bali or Amazon taxon assignment. |
| Fan-palm managed candidate | `/levels/west_coast_usa/art/shapes/trees/trees_palm/fanpalm_full.dae`; `...fanpalm_short.dae`; `...fanpalm_skirt.dae`; `...fanpalm_slim.dae`; `...fanpalm_tall.dae`; `/levels/italy/art/shapes/trees/trees_italy/italy_palm_1.dae`. | `source_referenced`; managed ornamental candidate only unless a precise taxon and native-range source is established. Never substitute for Arabian date palm. |
| Ground-cover base | `/levels/east_coast_usa/art/shapes/groundcover/3d_grass_test/s_grass_green_short_01.dae` through `...03.dae`; `...s_grass_green_long_01.dae`; `...s_grass_green_long_02.dae`; plus the East Coast groundcover folder's clover, daisies and fern meshes. | `source_referenced`; low-level turf/detail proxies. The current stock turf set definitions and material files must be validated independently from canopy meshes. |
| Deadwood / coarse woody debris | `/levels/east_coast_usa/art/shapes/trees/trees_beech/tree_beech_dead_a.dae`; `/levels/east_coast_usa/art/shapes/trees/trees_douglasfir/fir_dead_branches.dae`; `...tree_douglasfir_chopped.dae`; `...tree_douglasfir_dead.dae`; `/levels/east_coast_usa/art/shapes/trees/trees_oak/tree_oak_dead_b.dae`. | `source_referenced`; role candidates only. Deadwood type, scale and habitat distribution need review; don't put these in live canopy pools. |

The Phase 2 inventory summary recorded 740 retained plant-model paths and a static validation summary of 725 verified / 15 warning. This document does not assert that every path above is among the 725 passing records. Before Phase 7, join exact paths against the latest validator CSV and retain per-path status. The inventory snapshot and validator are not a complete simulation of BeamNG VFS priority, external mods, materials, pivots, LOD or runtime rendering.

### Priority visual-review queue

1. Snowy Mountain Douglas fir / aspen / poplar groups: preserve diagnostic role; inspect silhouettes and materials by size.
2. West Coast oak and Italy oak/pine/shrub: Central Valley / Mediterranean structural proxies, not species labels.
3. Utah juniper and Johnson Valley shrub/groundcover: Great Basin/Mojave structure; review scale and density.
4. Jungle Rock Island tropical canopy, understory and palms: review before assigning any tropical profile.
5. Stock GroundCover and East Coast grasses/ferns: separate material and near/far acceptance.
6. Deadwood models: confirm log/snags/stumps are actually distinct and not merely tree LOD variants.

## 6. Flora Pack present / absent contract

The optional pack must be an enhancement, not a hard dependency and not a reason to silently change ecological identity.

### Pack present

- Read and validate `/art/shapes/earthng/flora/flora.json` once through the existing guarded manifest path.
- Accept a model only if the manifest record is structurally valid and the exact shape or compiled equivalent resolves through the VFS.
- Use pack-specific species models only where the community profile has an evidence-backed species assignment and the model has the required materials.
- Missing one species must remove only that candidate, not disable an entire unrelated community or layer.
- Keep pack-only herbs, fungi, reeds, vines, deadwood and other small layers independent from stock canopy.
- The current 60% own-canopy gate is a legacy broad-zone behavior. Phase 7 must decide explicitly whether to retain it, replace it with per-layer/per-role availability, or use profile-level coverage. Do not change it during Phase 6.

### Pack absent / manifest invalid

- Use the stock candidate set for the same structural role only when a reviewed proxy exists.
- If no acceptable stock proxy exists, omit that layer or use a clearly generic fallback approved for that role. Do not insert a foreign species and label it native.
- Preserve current `VEG.have()` VFS filtering and fallback semantics until a separately tested replacement is approved.
- A missing Flora Pack must not produce invalid `shapeFile` values, missing materials, empty-world failure or a forced global diagnostic.
- Report degraded coverage diagnostically so the user can distinguish "no native asset" from "asset failed to load".

### Fallback ladder

1. Verified species model for this community and layer.
2. Visually approved structural proxy for this layer and habitat.
3. Generic stock role proxy with explicit low-confidence tag, if approved.
4. Omit optional layer and retain ground/terrain representation.

Never fallback across incompatible roles (tree to shrub, fan palm to date palm, tropical canopy to grass, deadwood to live tree).

## 7. Wild, managed, OSM and authored ownership

- **Wild:** community/habitat resolver controls profile, structure, density and eligible species/proxies.
- **Town/street/roadside:** managed planting palette, with climate survival constraints but no assumption that the planted tree is native.
- **Parks:** separate park design policy. A park woodland may have canopy density but remains managed and keeps lawn/ornamental planting rules.
- **Gardens/orchards/agriculture:** explicit cultivated/crop records. Cultivated species may be outside native range by design.
- **OSM single trees and rows:** preserve mapped coordinates, yaw, spacing and tags. Use species/genus tags only when meaningful and validated; otherwise managed/mapped structural fallback. Never thin mapped objects as if they were wild lattice points.
- **Editor-authored/manual objects:** preserve exact model and transform by default. No global interception in `static()`, no arbitrary prefix-based replacement. An explicit editor metadata opt-in can be a future feature, not part of the initial integration.
- **Generic props and non-vegetation statics:** remain outside the vegetation resolver.

## 8. Near / far / LOD / turf / detail consistency

1. Each generated placement receives a stable identity derived from world coordinates, placement source and deterministic seed. Species/proxy choice must be a pure deterministic function of that identity and resolved context.
2. Near Forest item and far representation must share the same logical asset assignment and placement identity. A far card/imposter may be a renderer-specific representation of that same tree, not a second ecological selection.
3. Near/far tile overlap, retirement and ownership must not create duplicate crowns or leave orphaned far items. Preserve current `world.lua` tile/Forest handoff logic.
4. LOD silhouettes must not switch to a different species family at distance. If a candidate lacks a valid far representation, prefer a tested fallback or omit that candidate from the far-capable pool.
5. GroundCover and detail-cell scatter must resolve the same ground-layer role, moisture/dryness and habitat. Turf's engine GroundCover and `detail.lua` streamed tufts are separate renderers but one ecological surface.
6. A deterministic cell key must choose the same ground layer at every ring and after streaming/re-entry. Do not reroll by camera distance.
7. Avoid double density: where GroundCover supplies a layer, detail scatter must own only the complementary near detail roles, not duplicate the same grass/herb population.
8. Keep forest floor, meadow, steppe, heath, desert scrub, wetland/reedbed, crop and lawn separate. A single climate-to-turf set is not sufficient for Phase 5 community distinctions.
9. Validate materials and alpha cutouts for all representations. Tree cards, forest billboards, 3D grass and groundcover materials have different rendering constraints.
10. Performance budgets must be measured by role and renderer. Do not solve ecological coverage by increasing every lattice density.

## 9. Phase 7 file-by-file implementation status

This is the implementation map. Status reflects the current branch; it must be updated as code lands.

| File / area | Expected Phase 7 change | Risk / guard |
|---|---|---|
| `mod/lua/ge/extensions/e2r/biome.lua` | Extend place context with stable ecoregion/community/habitat keys and provenance, while retaining existing climate API compatibility. | Avoid extra sampling cost; cache by existing geographic/climate bin; unknown values must be safe. |
| `mod/lua/ge/extensions/e2r/vegetation_context.lua` | Normalizes explicit context and resolves exact community+habitat+land-use matches; fails closed on conflicts. | Implemented as an isolated module; no runtime caller yet. |
| `mod/lua/ge/extensions/e2r/vegetation_registry.lua` | 11 Phase 5 community profiles with realm/biome/ecoregion constraints and role-policy placeholders. | Implemented, but no species, mesh, density or weights; not yet consumed by runtime. |
| `mod/lua/ge/extensions/e2r/flora.lua` | Retains Ukraine-specific stands, climate world zones, optional Flora Pack models and stock fallback. Global diagnostic substitution branches have been removed. | Existing climate/world-zone selection is active; explicit community registry is not yet connected. |
| `mod/lua/ge/extensions/e2r/generator.lua` | Route each existing wild/managed/OSM/understory spawn path to role-specific profile sets before placement; keep `VEG.have/use/warm` compatibility. | Highest regression risk; no `static()` rewrite; no new captured locals in large `build()`; small staged changes. |
| `mod/lua/ge/extensions/e2r/turf.lua` | Map community/habitat ground layers to compatible GroundCover sets. | Preserve material loading, layer IDs, TerrainBlock lifecycle and turf availability fallback. |
| `mod/lua/ge/extensions/e2r/detail.lua` | Consume matching ground-layer profile for streamed near/mid/far detail-cell scatter. | Preserve cell determinism, streaming ownership and performance budget. |
| `mod/lua/ge/extensions/e2r/world.lua` | Only if required, carry stable profile/asset identity through Forest and far-item bookkeeping; ideally renderer changes are unnecessary. | Do not alter ForestItemData/Forest batching unless tests prove it is necessary. |
| `earthng/` documentation and existing regression coverage | Historical resolver/registry/codec tests are retained. | Do not run test suites during the current implementation phase; user will perform the final BeamNG launch. |
| Lua test harness under existing test files | Test module contracts and LuaJIT compile/upvalue safety. | Keep test mocks isolated from runtime files; preserve existing `vec3`/player mocks. |
| Docs | Update registry evidence, worklog and runtime validation guide. | Evidence status must be traceable to exact path and report row. |

Do not split the resolver into many modules without measuring Lua module load overhead and reviewing the current `build()` upvalue pressure. A small data-driven module and a single context table are preferred.

## 10. Migration sequence and current status

1. [x] Retire the global PNW diagnostic and restore existing regional/climate selectors.
2. [x] Complete the static inventory, Phase 2 validator implementation and Phase 5 regional research. Exact visual/runtime approval remains incomplete.
3. [ ] Review and promote only exact-path asset candidates with defensible role/proxy evidence; do not label proxies as native species.
4. [x] Add the isolated context resolver and 11-profile registry. [ ] Connect them only after a real habitat/community source exists.
5. [ ] Implement a bounded, offline runtime context source. The RESOLVE candidate index is not exact geometry and the picodegree codec has not been validated against the full source; do not wire it into runtime yet.
6. [ ] Integrate role paths incrementally once habitat and asset evidence are available: wild canopy, shrubs, ground layer, wetland/deadwood, then managed/OSM.
7. [x] Existing climate/regional selectors remain the active fallback. User-side BeamNG validation is deferred until implementation hand-off.
8. [x] Global diagnostic override retired by user-authorized implementation; no claim of complete species-accurate global coverage.
9. [ ] Expand regional community and habitat coverage without extrapolating the 12 anchor points to the entire planet.

## 11. Test and validation plan

### Static / automated

- Validate all registry records and foreign keys; no duplicate IDs, unknown layer names or missing fallback targets.
- Join every candidate path to current inventory and Phase 2 report; report missing, warning and unresolved material/forest dependencies.
- Test exact VFS path normalization, DAE/CDAE alternatives and missing-pack behavior.
- Unit-test resolver precedence, unknown habitat, ecoregion boundaries, climate incompatibility, elevation/wetness/substrate unknowns and managed-vs-wild separation.
- Coordinate regression cases: Seattle/Vancouver same ecoregion but climate divergence; Spokane interior; Sacramento grassland/riparian/foothill; Reno Great Basin; Las Vegas Mojave; Cape Town; Perth; Santiago; Riyadh; Denpasar; Manaus.
- Add local habitat points for wetland, riparian, dune, wadi, saline basin, heath, floodplain, white-sand and montane transitions. City centres alone are insufficient.
- Test Flora Pack present, absent, malformed manifest, partial species coverage and missing individual model.
- Test deterministic choices across repeated builds, tile order, near/far transition and unload/reload.
- Add LuaJIT compile check and guard the 60-upvalue limit. Run existing Python test suite and focused selector tests.

### In-game

- Confirm initial location chooser and world generation; verify no empty-world regression.
- Check every role in near view: silhouette, species/proxy, scale, materials, alpha, ground contact and density.
- Drive through several streamed locations, cross community and climate boundaries, return to unloaded tiles.
- Inspect far horizon and camera-distance LOD for silhouette changes, gaps, duplicate crowns and pop.
- Check GroundCover and detail-cell transition while stationary and driving; no double grass, bare seams or climate mismatch.
- Check wild forest, town, park, garden, roadside, OSM point/row and editor-authored objects separately.
- Repeat with Flora Pack absent and present.
- Capture fresh `beamng.log` after any failure before editing; inspect missing mesh/material, ForestItemData, generator load, LuaJIT upvalue and spawn errors.
- Profile load time, frame time, Forest commits, active detail cells, memory and streamed object counts at equivalent settings.

## 12. Rollback plan

- Implement each path behind a feature gate or a narrow selector boundary; keep the old selector callable.
- Keep each role/path integration in a separate commit. No history rewrite or force-push.
- On regression, disable only the new resolver path and return to the last known-good selector while retaining diagnostic baseline.
- Never use the generic `static()` substitution as a rollback or emergency patch.
- If the world fails to build, stop further vegetation edits, capture a fresh log, verify module load and LuaJIT upvalue count, then restore only the failing integration commit.
- Preserve registry/design documents and evidence results when runtime integration is rolled back.
- A full removal of the temporary three-group diagnostic is a separate explicit decision, not an automatic rollback step.

## 13. Unresolved questions and representation gaps

1. Which additional RESOLVE/ecoregion coverage is required beyond the current 12 reference points before global rollout?
2. Which terrain, elevation, land-cover, soil/substrate and hydrography datasets can be bundled or sampled at runtime without unacceptable storage, licensing or performance cost?
3. What is the preferred source of local habitat classes: raster layer, vector polygons, OSM tags, procedural terrain inference, or a hybrid?
4. Which current registry file is the canonical source of truth, and how should runtime Lua consume it without parsing a large metadata file on every build?
5. Which exact stock candidates pass visual review for canopy, shrub, heath, grass, fern, reed, vine, deadwood and tropical understory roles?
6. Which pack species have trustworthy taxonomic provenance, and which are only FoliMesh model names?
7. How should the existing 60% Flora Pack world-zone gate be replaced or retained when a profile has strong canopy coverage but no herbs/shrubs, or vice versa?
8. Can far/imposter representations be enumerated and validated for every candidate shape, or must some assets be excluded from near/far pools?
9. How should cultivated/introduced vegetation be represented in OSM and urban areas where tags are absent or inaccurate?
10. Which wetlands and floodplain types need separate hydrological data (e.g. Amazon várzea vs igapó), and which can remain generic until evidence exists?
11. Current candidate inventory does not establish exact native identity for many required regional taxa: PNW hemlock/cedar/fir diversity; Central Valley willow/sycamore and vernal-pool flora; Mojave creosote/bursage/Joshua tree; Arabian wadi and date palm; Cape Proteaceae/restioids; jarrah/mallee/kwongan; Chilean sclerophyll species; Java-Bali and Amazon taxa.
12. The current 12 city-centre anchors cannot establish local vegetation across their whole surrounding regions. Habitat and land-use sampling remains a prerequisite for fine-grained claims.

## 14. Approval checkpoint

**Phase 6 design is submitted for review. Phase 7 implementation is NOT authorized yet.**

Approval must explicitly cover:
- the proposed context/profile/layer model;
- the spawn-path boundaries and wild/managed/OSM/editor separation;
- the Flora Pack and stock fallback contract;
- the near/far/turf/detail consistency requirements;
- the staged file list and migration/test/rollback plan;
- the unresolved evidence gaps accepted for the first implementation slice.

Until the user explicitly approves this Phase 6 proposal, keep the current working diagnostic mix and all runtime files unchanged.


## Approval record and Phase 7 start

On 2026-12-17 the user explicitly approved continuing from this Phase 6 proposal. Phase 7 implementation is therefore authorized within the staged scope described above.

The first implementation slice is an isolated, data-source-agnostic resolver contract in `mod/lua/ge/extensions/e2r/vegetation_context.lua`, with focused LuaJIT-backed tests in `earthng/test_vegetation_context.py`. It is not yet wired into runtime generation. The resolver refuses to infer a community from climate or ecoregion alone and requires an explicit community+habitat pair. This keeps all existing selectors and the diagnostic mix active while the context contract is validated.



## 12. Implementation checkpoint (2026-12-17)

- Phase 7 is authorized and active.
- The global PNW/Douglas-fir diagnostic is retired. `generator.lua` uses the pre-existing climate/regional selector path; `flora.lua` no longer contains dormant global diagnostic model-loading or species-redirection branches.
- The 11-profile community registry and explicit context resolver remain isolated because the runtime has no defensible global habitat classifier or production-ready exact ecoregion geometry payload.
- Do not infer native species or habitat from climate, longitude, a city anchor, or RESOLVE ecoregion name alone.
- No runtime network access and no parsing of the 555 MB source at runtime.
- The user's implementation policy is no test runs during this phase. Final validation is the user's BeamNG launch; fixes will be driven by observed runtime errors/logs.
