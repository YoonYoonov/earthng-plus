# Phase 5 — Indomalayan and Neotropical tropical forest communities

Date: 2026-12-17  
Branch: `feature/earthng-1.3-radar`  
Scope: ecological research, candidate community design and conservative asset/selector cross-check only

## Purpose and evidence boundary

This note compares the Denpasar, Bali and Manaus, Brazilian Amazon reference points. Both fall into the broad tropical/rainforest climate family in the project's EKG1 sample, but they belong to different biogeographic realms and have different rainfall seasonality, floristic composition, soils and hydrological habitat mosaics.

The point-level RESOLVE ecoregion result is geographic context, not a species-range database. EKG1 is a coarse climate screen, not a vegetation or land-cover map. Botanical literature describes candidate communities; it does not prove that a BeamNG mesh depicts a named taxon. Existing path-derived registry families, stock selector names and generic tropical model sets are not botanical identifications.

No Lua, generator rule, runtime selector, model, archive, registry record, spawn weight, diagnostic mix or branch history was changed.

## Phase 4 evidence carried forward

| Test point | RESOLVE 2017 context | EKG1 5x5 neighbourhood | Selector implication |
|---|---|---|---|
| Denpasar, Bali | Eastern Java-Bali rain forests; ECO_ID 230; Indomalayan realm; tropical moist broadleaf forest | Am / rainforest, 25 of 25 | Current broad tropical/rainforest classification does not distinguish monsoon-seasonal eastern Java-Bali lowland forest from ever-wet equatorial rainforest. No Bali-specific native-range resolver is established. |
| Manaus, Amazonas | Japurá-Solimões-Negro moist forests; ECO_ID 473; Neotropical realm; tropical moist broadleaf forest | Af / rainforest, 25 of 25 | Current broad tropical path does not distinguish terra-firme uplands, white-water várzea, black-water igapó, or white-sand campinarana. |

The two 5x5 samples are spatially correlated and do not resolve local land cover, soil, topography, groundwater, flood duration, disturbance or urban planting. Denpasar is a coastal urban reference point; its current natural lowland vegetation is heavily altered and the exact local pre-conversion community cannot be inferred from the city coordinate alone. Manaus likewise contains urban, secondary, riparian and upland habitats within a relatively small region.

## A. Bali / eastern Java-Bali

### Context: monsoon-seasonal lowland forest, not a generic equatorial dipterocarp forest

Eastern Java and Bali are seasonally drier than western Java. Regional descriptions report a pronounced dry season and a mixture of moist deciduous lowland forest and semi-evergreen rainforest in wetter settings. Unlike many other Southeast Asian rainforest regions, no single plant family universally dominates the eastern Java-Bali lowland forest. The remaining natural lowland forest in Bali is limited, so exact local composition is less certain than a broad ecoregion label might suggest.

### BALI-DEC — Seasonal moist-deciduous lowland forest

**Context:** lower elevations and sites with a stronger dry-season signal.

**Documented structural candidates:**
- A relatively open or seasonally deciduous canopy, with trees such as *Homalium tomentosum*, *Albizia lebbekoides*, *Acacia leucophloea*, *A. tomentosa*, *Bauhinia malabarica*, *Dillenia pentagyna* and *Tetrameles nudiflora* reported in eastern Java-Bali lowland deciduous forests.
- A seasonal understory and herb layer, with leaf loss and canopy openness varying across the dry season.
- Do not assume the evergreen, multi-layered structure of wet equatorial forest at every lowland Bali location.

**Asset implications:** generic broadleaf trees could be reviewed as silhouette candidates only. No reviewed BeamNG asset identity establishes any of the listed taxa. A generic tropical evergreen canopy would miss the seasonal structure.

### BALI-SEMI — Semi-evergreen lowland rainforest

**Context:** wetter lowland and south-coast settings, with a shorter or less severe dry season than the seasonal-deciduous profile.

**Documented structural candidates:**
- *Artocarpus elasticus*, *Dysoxylum caulostachyum*, *Lansium domesticum* and *Planchonia valida* are reported as characteristic trees in Java semi-evergreen rainforest descriptions.
- Remaining Bali lowland forest descriptions also list *Dipterocarpus hasseltii*, *Palaquium javense*, *Duabanga moluccana*, *Meliosma ferruginea* and *Pterospermum javanicum* among plausible or recorded components. The source explicitly cautions that the natural Bali lowland forest composition is difficult to establish because little remains.
- A mixed broadleaf canopy and layered understory are more defensible than a single dominant dipterocarp family assumption.

**Asset implications:** broadleaf/tropical tree meshes may be structural candidates after visual inspection, not taxonomic matches. Do not label generic trees as dipterocarps, *Artocarpus* or *Palaquium* without model-level evidence.

### BALI-LIME — Limestone and shallow-soil forest

**Context:** limestone terrain, including steep slopes and shallow-soil settings such as Nusa Penida and comparable regional substrates.

**Structure:** local edaphic conditions and shallow soils can alter growth form and forest structure. This is a substrate/landform variant, not a climate-only subtype.

**Asset implications:** no limestone-specific species palette or ground substrate mapping has been established. Keep this as a future habitat refinement, not a coordinate-only rule.

### BALI-MONT — Montane and volcanic-slope transitions

**Context:** higher elevations and volcanic mountain slopes beyond the Denpasar lowland reference.

**Structure:** elevation, cloud exposure, rainfall and temperature create transitions away from lowland seasonal forest. Do not extrapolate lowland Bali species lists to the entire island.

**Asset implications:** no elevation-resolved native palette is approved in this phase.

### Bali design findings

1. Keep eastern Java-Bali seasonal deciduous and semi-evergreen lowland forest distinct from ever-wet equatorial rainforest.
2. Do not assume dipterocarps dominate the whole Bali lowland palette; regional sources describe a mixed flora without one universally dominant family.
3. Preserve a meaningful dry-season canopy/understory distinction. An evergreen canopy everywhere would erase a major ecological signal.
4. Treat limestone and montane communities as habitat/elevation transitions, not as arbitrary extra species rolls.
5. The Denpasar point is not a pristine forest plot. Do not claim that a point-level ecoregion label identifies the original vegetation immediately around the modern city.

## B. Central Amazon / Manaus

### Context: terra-firme forest matrix with strong hydrological and edaphic mosaics

The Manaus region is commonly described as dense, tall, non-flooded terra-firme tropical moist forest on uplands and plateaus, with local valleys, streams and low-lying areas supporting different vegetation. Central Amazon forest is not structurally homogeneous: river-water chemistry and flood regime distinguish white-water várzea from black-water igapó, while nutrient-poor white-sand soils support campina/campinarana formations.

A tree inventory in terra-firme forest near Manaus recorded at least 698 tree species in 53 families within its sampled 40 km-radius study area. This demonstrates why a small generic species palette should be treated as a visual approximation rather than a complete ecological inventory.

### AMA-TF — Terra-firme upland rainforest

**Context:** non-flooded plateaus and slopes; this is the principal reference profile for the upland forest around Manaus.

**Documented structural candidates:**
- Tall, dense, strongly stratified evergreen forest. Published Manaus site descriptions report canopy heights around 30–40 m, with emergent trees above the main canopy.
- Tree families frequently prominent in central Amazon inventories include Fabaceae/Leguminosae, Lecythidaceae, Sapotaceae, Burseraceae and Moraceae; other regional summaries also identify Rubiaceae, Chrysobalanaceae, Lauraceae and Annonaceae as important.
- Lianas, strangler forms, epiphytes, buttressed trunks and irregular canopy gaps contribute to the forest structure.
- Species-level examples in central Amazon plots include *Eschweilera coriacea*, *Protium hebetatum* and *Clathrotropis macrocarpa*. These are research references, not approved mesh labels.

**Asset implications:** generic tall broadleaf meshes can only approximate canopy mass and height after visual review. A few repeated tree models cannot represent the documented diversity. No reviewed asset identity confirms the named Amazonian taxa, lianas, stranglers or epiphyte load.

### AMA-VAR — White-water várzea floodplain forest

**Context:** seasonally inundated floodplains associated with sediment-rich white-water rivers.

**Structure:**
- Flood timing, depth and duration create strong vertical and horizontal zonation.
- White-water alluvial soils and nutrient supply differ from upland terra-firme and black-water igapó.
- Woody composition and growth forms are flood-adapted; this is not simply terra-firme forest with more palms or a wetter spawn density.

**Asset implications:** requires hydrological/river adjacency and floodplain evidence before any placement policy. No runtime floodplain selector or native várzea asset palette is approved here.

### AMA-IGA — Black-water igapó forest

**Context:** seasonally flooded black-water systems, including the Rio Negro basin around Manaus.

**Structure:**
- Acidic, nutrient-poor water and soils, with flood adaptation and species zonation along flood-level gradients.
- Some sites have lower, thinner-stemmed forest, abundant epiphytes and locally common palms; composition differs from white-water várzea.
- Do not use the presence of palms as a sufficient igapó classifier.

**Asset implications:** a generic palm model cannot stand in for an igapó community. This profile needs water-type and inundation context, neither of which is represented by the current broad climate selector.

### AMA-CAMP — Campina and campinarana on white sands

**Context:** localized patches on highly leached, nutrient-poor quartzitic/white-sand or podzolized soils, including areas around the Rio Negro basin.

**Structure:**
- Open campina can be grass- and sedge-rich with shrubs and low trees.
- Campinarana ranges from shrub woodland to taller forest, depending on soil, drainage and local conditions.
- White-sand vegetation is compositionally distinct from adjacent terra-firme forest and can contain locally endemic or specialized taxa.

**Asset implications:** generic grass/shrub assets may only provide coarse physiognomic proxies. Do not spread this open structure across the whole Manaus region; the habitat occurs as localized patches and requires soil/landform evidence.

### Amazon design findings

1. Use dense terra-firme rainforest as the default upland reference, not as a universal Amazon landscape.
2. Keep várzea and igapó separate because white-water and black-water floodplains differ in water chemistry, soils and floristic composition.
3. Keep campina/campinarana as localized white-sand habitats, not a broad dry-season or generic grassland fallback.
4. River proximity alone is insufficient to identify floodplain type; water regime and river system matter.
5. High species richness and structural complexity make a tiny repeated asset palette visibly and ecologically incomplete. The registry must retain uncertainty rather than inventing species identities.

## Cross-region design findings

1. **Same broad climate group, different floras.** Denpasar's Am sample and Manaus's Af sample both enter the broad rainforest family, but the Indomalayan and Neotropical realms must not share a single native species palette.
2. **Seasonality matters in Bali.** The eastern Java-Bali lowland reference includes moist deciduous and semi-evergreen forest expressions; an always-wet evergreen model is too coarse.
3. **Hydrology matters in Amazonia.** Terra-firme, várzea and igapó are not interchangeable. Flood regime and water type must be explicit habitat dimensions before they can influence placement.
4. **Soils matter in both regions.** Bali limestone/shallow-soil settings and Amazon white-sand campinarana cannot be resolved from climate or longitude alone.
5. **Managed vegetation is separate.** Coconut, ornamental palms, fruit trees and urban landscaping around Denpasar or Manaus should not be treated as evidence of the surrounding native forest palette.
6. **No species assignment from names alone.** A generic tropical, palm, broadleaf, bush or grass asset may be a structural candidate, but it is not a confirmed species or community match.

## Registry and runtime cross-check

- Phase 4 confirms the broad climate classification only: Denpasar Am 25/25; Manaus Af 25/25.
- Existing broad tropical/palm selector behavior does not encode the distinctions documented here: Bali monsoon seasonality; Amazon flood-water type; white-sand patches; or local land use.
- The Phase 1/2 asset inventory and Phase 3 path-derived registry can support a candidate search, but neither proves species identity or rendered ecological suitability.
- No Bali-specific or Amazon habitat-specific species assignment is approved by this note.
- Any future asset shortlist must record exact archive path, model/forest-definition evidence, material-binding evidence, visual review and unresolved identity separately.

## Recommended next research work

1. Inspect the complete tropical stock candidate subset and forest-definition references, keeping palms, broadleaf canopy, understory, vines/epiphytes and ground cover as separate roles.
2. Add targeted geographic points outside the two city centres if regional design expands: wetter western Java vs eastern Java/Bali seasonal lowlands; Manaus uplands vs Rio Negro black-water margins and white-water floodplains.
3. Seek soil, elevation, land-cover and hydrography layers before designing a habitat resolver. Do not infer these from climate or RESOLVE ecoregion IDs.
4. Consolidate all Phase 5 regional profiles into a cross-region community matrix and a list of asset coverage gaps before Phase 6 integration design.
5. Keep the current diagnostic mix and all runtime behavior unchanged until the user reviews and explicitly approves a separate integration design.

## Sources and further reading

### Bali / eastern Java-Bali
- One Earth, Eastern Java-Bali Rain Forests (regional climate, seasonal forest structure and reported lowland taxa): https://www.oneearth.org/ecoregions/eastern-java-bali-rainforests/
- USAID, *Report on Biodiversity and Tropical Forests* (Java-Bali lowland rainforest composition and seasonal deciduous forests): https://pdf.usaid.gov/pdf_docs/pnada949.pdf
- Government of Indonesia, *Indonesia Biodiversity Strategy and Action Plan 2025–2045* (ecosystem distinctions including dipterocarp, heath, swamp and peat-swamp forests): https://perpustakaan.bappenas.go.id/e-library/file_upload/koleksi/dokumenbappenas/konten/Dokumen%202026/IBSAP%20EN%20Package_rev0227.pdf

### Central Amazon / Manaus
- Guillaumet, J.-L., *Some structural and floristic aspects of the forest* (INPA, Manaus; terra-firme, várzea, igapó and campina/campinarana distinctions): https://horizon.documentation.ird.fr/exl-doc/pleins_textes/pleins_textes_5/b_fdi_30-30/32044.pdf
- Rankin-de-Mérona et al., *Preliminary results of a large-scale tree inventory of upland rain forest in the central Amazon* (Manaus region; tree diversity and family composition): https://cpba.inpa.gov.br/fasciculos/22-4/PDF/v22n4a02.pdf
- UNEP-WCMC, Central Amazon Conservation Complex (terra-firme, várzea, igapó and campina/campinarana structure): https://world-heritage-datasheets.unep-wcmc.org/datasheet/output/site/central-amazon-conservation-complex/
- Science Panel for the Amazon, Chapter 4: Amazonian ecosystems and their ecological functions (white-sand forests and edaphic specialization): https://www.theamazonwewant.org/wp-content/uploads/2021/07/SPA-Chapter-4-PC-Amazonian-ecosystems-and-their-ecological-functions.pdf
- *Ecosystem type affects how Amazonian tree species invest in stem and twig wood* (central Amazon terra-firme, várzea and igapó comparison): https://besjournals.onlinelibrary.wiley.com/doi/10.1111/1365-2435.14572

## Status

Research/design note only. No implementation approval is implied. Phase 6 must produce a concrete integration proposal, file list, test plan and rollback plan for review. Phase 7 runtime changes remain blocked until the user explicitly approves that proposal.


## Runtime selector guard (2026-12-17)

The climate-only world flora profiles for rainforest and western-hemisphere savanna are now withheld in `flora.lua` until the runtime has community-level geography.

- The existing rainforest world profile mixes Indo-Pacific/cultivated taxa (including coconut, breadfruit and mango) into one climate bucket. That is not defensible for Manaus's Neotropical forests, and it also erases the seasonal lowland forest distinction around Bali.
- The current savanna world profile is an African-leaning acacia/date-palm palette. It is not a valid universal profile for the Cerrado and other American savannas.
- Those cases now fall through to the generator's generic climate structural sets rather than receiving a region-specific species list from the wrong realm.
- This is deliberately conservative: the fallback still does not distinguish terra-firme, várzea, igapó, campinarana, Bali seasonal-deciduous forest or semi-evergreen forest. Those require local habitat/hydrology/soil context and their own evidence-backed profiles.


## Phase 7 targeted asset/selector crosswalk (2026-12-17)

This is a static source review of the existing tropical Flora Pack catalog and the active `flora.lua` selectors. It does not approve any of these assets for a native Amazon palette and does not change runtime behavior.

### Existing tropical pack inventory

`earthng/flora/tropics.json` declares 12 model species: coconut palm, banana, mango, rubber tree, breadfruit, tree fern, bamboo, hanging/trunk lianas, papaya, pandan, monstera and alocasia. Their source is the existing FoliMesh wet-tropics pack. The manifest's `use` labels (`jungle`, `coast`, `village`) are pack authoring categories, not biogeographic native-range evidence. Several entries are explicitly cultivated food plants or broad horticultural groups; none should be promoted to a Central Amazon native taxon merely because it appears in the tropical pack.

### Existing selector behavior

- `flora.lua` declares a broad `tropics` zone with rubber tree, mango, breadfruit, coconut palm, banana, pandan, tree fern, bamboo and liana entries; the rainforest floor layer uses monstera, alocasia and bracken.
- The general world-zone resolver explicitly returns no world zone for every `rainforest` climate group. This guard prevents the Indo-Pacific/cultivated tropical pool from being assigned to Neotropical Amazonia or other rainforest regions without community context.
- Tropical planted-set entries are separate managed-land-use candidates and must not be interpreted as wild Amazon forest composition.
- `M.models(species)` first uses installed Flora Pack manifest models and otherwise falls back to `STOCK[species]`. The current stock table has no dedicated tropical entries for these pack species, so effective availability depends on the installed pack manifest and VFS checks. A species declaration alone does not prove a model is available.
- Existing `jungle_floor` layer is a Flora Pack layer. Its presence does not establish that the forest canopy, understorey or hydrological community is classified locally.

### Consequence for the Amazon profile

The Phase 5 AMA-TF / AMA-VAR / AMA-IGA / AMA-CAMP distinctions remain valid design targets, but there is currently no approved species-to-model palette for any of them. The generic tropical pack is a structural candidate source for targeted review only. In particular:

- Do not use coconut, mango, breadfruit or papaya as default wild terra-firme canopy species; managed/cultivated use must remain separate.
- Do not treat palms as a sufficient igapó classifier.
- Tree fern, bamboo, lianas, monstera and alocasia are broad growth-form candidates, not verified Amazon taxa or universal rainforest understory.
- The pack contains no demonstrated white-sand campina-specific palette and no evidence-backed white-water vs black-water tree split.

### Next bounded step

Build a read-only candidate crosswalk from the existing 492-record asset registry and installed Flora Pack species metadata to the four Amazon habitat profiles, preserving separate statuses for (1) model exists in archive/manifest, (2) technical validation, (3) visual review, (4) taxonomic identity, (5) habitat suitability and (6) generator placement path. Do not edit weights, world-zone gates, spawn paths or regional selectors until that crosswalk identifies evidence-backed candidates and the user approves a narrowly scoped integration change.


### Existing BeamNG tropical-shape candidate subset (registry query)

A targeted query of the existing deduplicated 492-record `VEGETATION_ASSET_REGISTRY.json` found 69 unique records with tropical/palm/fern/vine/broadleaf-growth-form path or family hints. This is a candidate subset, not 69 approved Amazon assets. Role counts are: 16 tree, 14 shrub, 16 groundcover, 12 specialized plant, 3 vine and 8 deadwood records. Family-hint counts are: `trees_palm` 10, `trees_tropical_1` 2, `trees_tropical_2` 10, `bush_tropical_1` 9, `bush_tropical_2` 4, `tropical_wide_leaves` 10, `vines_tropical` 1, `groundcover` 16, `trees_italy` 5 and `vine_wall_painting` 2. Two of these 69 have Phase 2 warnings: `tro_bush_2_small.dae` and the special-placement `tro_bush_2_wall.dae`.

Representative archive paths include:
- Canopy morphotypes: `levels/jungle_rock_island/art/shapes/trees/trees_tropical_1/tro_tree_1_huge.dae`, `.../trees_tropical_2/tro_tree_2_large.dae`, `.../tropical_wide_leaves/tropical_plant_01_a.dae` through the other numbered variants.
- Shrubs: `.../bush_tropical_1/tro_bush_huge.dae`, `.../bush_tropical_2/tro_bush_2_tiny.dae`.
- Palms: `.../trees_palm/palm_tall.dae` and size/bend variants.
- Ground layer: `levels/east_coast_usa/art/shapes/groundcover/lush_ferns_01_a.dae` and `levels/snowy_mountain/art/shapes/groundcover/s_gc_fern_dry_01.dae` (the latter is a dry-form candidate, not an Amazon suitability claim).
- Vine candidates include `.../vines_tropical/vines_test.dae`; wall-painting monstera assets remain special-placement forms, not ordinary free-standing plants.

All 69 records still have `visual_status = unreviewed` and `ecological_status = unreviewed`; material dependencies remain unresolved in the registry. Phase 2 `verified` means static model validation only. These path hints identify a useful already-inventoried candidate pool, but not taxon identity, native range, installed VFS availability, or rendering quality. The next crosswalk must use exact VFS paths and separate free-standing instance assets from walls, groups, LODs and deadwood.


## Phase 7 read-only Amazon/Bali asset-to-habitat crosswalk (2026-12-17)

This pass converts the existing 69-record tropical candidate subset into a conservative role/habitat crosswalk. It does not repeat the broad asset inventory and does not approve any species identity. Exact paths below are archive paths from the existing registry snapshot; they are not proof of installed VFS availability or rendered quality.

### Evidence dimensions kept separate

| Evidence dimension | Current result |
|---|---|
| Archive inventory | Candidate path exists in the existing BeamNG asset registry snapshot. |
| Static geometry validation | The representative free-standing candidates below are Phase 2 verified; two tropical bush exceptions remain warnings. |
| Material dependencies | Not resolved in the registry; material/texture closure is not established by the DAE geometry pass. |
| Installed VFS / Flora Pack availability | Not established by the offline asset registry. Tropical pack entries require the installed manifest and VFS checks at runtime. |
| Visual review | Unreviewed; no silhouette, scale, ground-contact or material appearance approval is claimed. |
| Taxonomic identity | Unknown unless the Flora Pack manifest explicitly names a cultivated/broad horticultural taxon; generic stock meshes remain unnamed morphotypes. |
| Habitat suitability | Structural candidate only; no named Amazon/Bali native-species assignment is approved. |
| Generator path | Existing canopy, shrub/undergrowth, ground-layer and deadwood paths exist. Tropical vine species metadata exists, but no general free-standing vine spawn path is wired by the current crosswalk. |

### Exact stock candidate groups

| Structural role | Representative exact archive paths | Conservative interpretation |
|---|---|---|
| Tall tropical canopy morphotypes | assets: levels/jungle_rock_island/art/shapes/trees/trees_tropical_1/tro_tree_1_huge.dae; levels/jungle_rock_island/art/shapes/trees/trees_tropical_2/tro_tree_2_large.dae; tro_tree_2_medium.dae; tro_tree_2_tall.dae; levels/jungle_rock_island/art/shapes/trees/tropical_wide_leaves/tropical_plant_01_a.dae | Generic broadleaf/canopy silhouettes for visual review. Not confirmed Amazonian or Java-Bali taxa. |
| Tropical shrub / lower woody layer | levels/jungle_rock_island/art/shapes/trees/bush_tropical_1/tro_bush_huge.dae; tro_bush_small.dae; levels/jungle_rock_island/art/shapes/trees/bush_tropical_2/tro_bush_2_tiny.dae; levels/jungle_rock_island/art/shapes/trees/trees_tropical_2/tro_tree_2_bush_huge.dae | Understory/edge structural candidates. tro_bush_2_small.dae is warning-status and tro_bush_2_wall.dae is special-placement; neither is promoted as a normal free-standing candidate. |
| Fern / broad-leaf ground layer | levels/east_coast_usa/art/shapes/groundcover/lush_ferns_01_a.dae; lush_ferns_02_a.dae; levels/snowy_mountain/art/shapes/groundcover/s_gc_fern_dry_01.dae | Fern forms can be reviewed for moist forest floor; the Snowy Mountain dry fern is a separate dry-form candidate, not an Amazon wet-forest default. |
| Palm forms | levels/jungle_rock_island/art/shapes/trees/trees_palm/palm_tall.dae; palm_medium.dae; palm_bend.dae | Separate specialized role. Do not use palm presence as a proxy for igapó, várzea or generic rainforest; do not make palms the default Amazon canopy. |
| Vines | levels/jungle_rock_island/art/shapes/trees/vines_tropical/vines_test.dae; free-standing generic vine forms under levels/jungle_rock_island/art/shapes/trees/vines/ | Candidate geometry only. Wall-painted monstera assets and roof/wall-attached vines are not free-standing ground plants. A general vine placement path remains an implementation gap. |
| Deadwood | levels/jungle_rock_island/art/shapes/trees/trees_tropical_1/tro_tree_1_fallen.dae; levels/jungle_rock_island/art/shapes/trees/trees_tropical_2/deadbranch_01.dae | Forest-floor structural candidates; use existing deadwood scatter role, not canopy or living-species palette. |

Sibling variants within the same inventoried family are intentionally grouped; abbreviated names above are not independent model approvals.

### Habitat crosswalk

| Habitat profile | Candidate roles worth visual review | Explicit exclusions / unresolved evidence |
|---|---|---|
| AMA-TF — terra-firme upland rainforest | Tall canopy morphotypes; mixed broadleaf silhouettes; shrub/undergrowth; moist-forest fern/ground layer; lianas only where a valid attachment/placement mechanism exists; deadwood | No Amazon taxon identity. No approved family/species weights. Do not use cultivated fruit trees or generic palms as default canopy. |
| AMA-VAR — white-water várzea | Canopy, shrub, ground layer and deadwood roles may eventually be selected from a distinct flood-adapted palette | No flood timing/depth/duration or sediment-rich water classification currently authorizes a distinct palette. River adjacency alone is insufficient. |
| AMA-IGA — black-water igapó | Canopy, shrub, ground layer and optional locally appropriate palm/epiphyte structural forms | No black-water chemistry/inundation evidence or species split. Palm assets are not an igapó classifier. |
| AMA-CAMP — white-sand campina/campinarana | Open shrub, low-tree, grass/groundcover roles; potentially a different density/structure policy | No soil/substrate evidence or campina-specific asset palette. Do not spread this open structure across the wider Manaus region. |
| BALI-DEC — seasonal moist-deciduous lowland | Broadleaf canopy morphotypes, seasonally open understory, shrub and ground-layer candidates | No verified Java-Bali taxon. Seasonal leaf phenology is not represented by the candidate list alone. |
| BALI-SEMI — semi-evergreen lowland rainforest | Mixed broadleaf canopy, understory, fern/ground layer, liana candidates | Do not merge with Amazon/Neotropical pool merely because both are rainforest. No verified Bali/Java native species palette. |
| BALI-LIME / BALI-MONT | Only generic structural candidates pending substrate/elevation review | No limestone- or elevation-specific palette; no coordinate-only assignment. |

### Existing placement-path boundary

- Canopy candidates belong to the existing forest stand/tree selection path.
- Shrub candidates belong to the existing undergrowth/shrub role; they must not be silently promoted to canopy.
- Fern/ground-cover candidates can only use an existing compatible flora layer when the model is actually available.
- Deadwood stays in the existing deadwood scatter role.
- Vines remain metadata/candidate assets until a suitable general placement mechanism exists. Wall/roof-attached and painted forms are excluded from ordinary ground scatter.
- The current flora.lua rainforest world-zone guard remains correct and unchanged. It prevents the generic Indo-Pacific/cultivated tropical set from being applied to the Neotropical Amazon or unrelated rainforest regions.
- Existing shoreline bank reeds/aquatic plants are not a floodplain forest classifier and do not distinguish várzea from igapó.

### Decision

The previous research already identified the right regional distinctions and the existing registry already contains a useful tropical stock candidate pool. The actual gap is not another species search: it is visual/material review, verified installed availability, local habitat evidence and role-specific palette approval. Keep the 69-record candidate subset as the source pool; do not expand it by broad filename matching, and do not activate any candidate in generator weights or selectors from this document alone.

Next bounded implementation work should prioritize a reviewable visual shortlist for AMA-TF and BALI-DEC/BALI-SEMI, while keeping AMA-VAR, AMA-IGA and AMA-CAMP blocked on habitat evidence. No new hydrology builder is justified by this crosswalk. No runtime, selector, registry assignment, density or spawn-weight changes were made.
