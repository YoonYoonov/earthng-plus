# Phase 5 — Cross-region vegetation community matrix and asset coverage gaps

Date: 2026-12-17  
Branch: `feature/earthng-1.3-radar`  
Scope: synthesis of Phase 4 geography/climate evidence and Phase 5 ecological research / static asset audits. Documentation only.

## 1. Purpose and decision boundary

This document consolidates the current Phase 5 community research for all 12 Phase 4 reference points. It is the bridge between ecological research and the later Phase 6 integration design; it is **not** a runtime specification and does not approve any species-to-mesh assignment.

Evidence classes must remain separate:

- **RESOLVE 2017:** ecoregion, broad biome and biogeographic realm at a point. It is not a native species range map, habitat map or land-cover survey.
- **EKG1 1991–2020:** a 5x5 local climate-class sensitivity screen. Samples are spatially correlated and do not resolve soil, hydrology, terrain, land cover or exact generator cache-centre behavior.
- **Botanical/ecological sources:** describe regional communities and candidate taxa. They do not identify BeamNG meshes.
- **Asset inventory / registry / Phase 2 validator:** establish archive paths, path-derived role hints, static DAE structure and some forest/material metadata. They do not establish visual similarity, botanical identity, in-game material resolution, scale, LOD quality or performance.
- **Current selectors:** climate/geographic heuristics and separate spawn paths, not a global ecoregion × native-range resolver.

No Lua, generator, selector, spawn weight, registry taxonomy/ecology field, asset, archive, runtime behavior, diagnostic mix or branch history was changed for this synthesis.

## 2. Twelve-point regional matrix

| Phase 4 point | RESOLVE ecoregion / realm | EKG1 5x5 | Phase 5 community profiles to keep distinct | Main current-selector gap |
|---|---|---|---|---|
| Seattle, WA | Puget lowland forests / Nearctic / temperate conifer forest | Csb 25/25 | Maritime coastal/wet lowland forest; local wetland/riparian and urban planting layers | The PNW flora climate gate previously excluded Csb; the 2026-12-17 selector correction now permits the stock-backed PNW profile in Csb as well as Cfb. Habitat/species accuracy remains unverified. |
| Vancouver, BC | Puget lowland forests / Nearctic / temperate conifer forest | Cfb 25/25 | Maritime coastal/wet lowland forest; wetland/riparian and urban planting layers | Same RESOLVE ecoregion as Seattle, but Cfb passes the PNW canopy gate. Canopy and turf selectors remain independent. |
| Spokane, WA | Northern Rockies conifer forests / Nearctic / temperate conifer forest | Dsa 25/25 | Interior dry mixed-conifer/ponderosa woodland; montane wet mixed-conifer; subalpine spruce-fir only where elevation supports it | City-point climate and broad rectangle do not resolve elevation, aspect, moisture or forest type; Dsa selector path can be steppe-like. |
| Sacramento, CA | California Central Valley grasslands / Nearctic / temperate grassland-savanna-shrubland | Csa 25/25 | Valley grassland/open plain; valley oak savanna; foothill oak-pine woodland; riparian woodland; vernal pools/seasonal wetlands; urban/agricultural planting | Broad western Mediterranean selector does not resolve Central Valley grassland or riparian/wetland mosaics. |
| Reno, NV | Great Basin shrub steppe / Nearctic / deserts-xeric shrublands | BSk 18/25; Csa 7/25 | Sagebrush steppe; salt-desert shrub; pinyon-juniper woodland; montane shrub/woodland | No ecoregion or landform resolver; mixed climate neighbourhood; tree density and soil/altitude distinctions absent. |
| Las Vegas, NV | Mojave desert / Nearctic / deserts-xeric shrublands | BWh 25/25 | Creosote-bursage scrub; saline basin patches; Joshua-tree woodland; montane transitions | Hot-desert climate route is broad; no creosote/bursage identity, elevation band or habitat/soil resolver. |
| Cape Town, ZA | Renosterveld shrubland / Afrotropic / Mediterranean forests-woodlands-scrub | Csb 25/25 | Fynbos; renosterveld; strandveld; succulent Karoo transition; sheltered indigenous forest pockets | Generic Mediterranean/chaparral path lacks Cape realm and soil/community distinctions. |
| Perth, AU | Southwest Australia woodlands / Australasia / Mediterranean forests-woodlands-scrub | Csa 25/25 | Jarrah-marri woodland/forest; kwongan heath; mallee; saline woodland transition; managed plantings | Australia canopy override does not resolve understory, heath, mallee form or saline ground layer; managed palms separate. |
| Santiago, CL | Chilean Matorral / Neotropic / Mediterranean forests-woodlands-scrub | BSk 18/25; Csa 7/25 | Sclerophyllous evergreen woodland; matorral scrub; espinal thorn savanna; coastal/Andean elevation transitions | Broad west steppe vs Mediterranean branch is climate-sensitive; exact game climate/cache-centre result remains unresolved. |
| Riyadh, SA | Arabian desert / Palearctic / deserts-xeric shrublands | BWh 25/25 | Gravel/rock desert; wadi/run-on woody corridors; sand desert; oasis/irrigated managed planting; separate montane southwest Arabia | Generic eastern hot-desert/palm rules do not resolve wadis, sand vs gravel, water access or native ranges. |
| Denpasar, ID | Eastern Java-Bali rain forests / Indomalayan / tropical moist broadleaf forest | Am 25/25 | Seasonal moist-deciduous lowland forest; semi-evergreen lowland rainforest; limestone/shallow-soil forest; montane/volcanic transitions; managed planting | Broad rainforest selector does not encode monsoon seasonality, island realm, substrate or urban horticulture. |
| Manaus, BR | Japurá-Solimões-Negro moist forests / Neotropical / tropical moist broadleaf forest | Af 25/25 | Terra-firme upland rainforest; white-water várzea; black-water igapó; localized white-sand campina/campinarana; managed planting | Same broad tropical family as Denpasar despite different realm; no flood-water type, soil or habitat selector. |

### Reading the matrix

1. The climate class is a useful filter, not the final community key.
2. Same RESOLVE ecoregion does not guarantee same climate-gated selector (Seattle/Vancouver).
3. Same broad climate group does not imply the same species pool (Las Vegas/Riyadh; Denpasar/Manaus; Cape Town/Perth/Santiago).
4. One ecoregion can contain multiple habitats requiring different density and vegetation layers (Central Valley, Amazonia, Arabian desert, Southwest Australia).
5. City-centre points are anchors for comparison, not proof of the vegetation at every nearby spawn coordinate.

## 3. Community structure matrix

The following is the minimum conceptual structure that should survive into any later regional resolver. It is a design taxonomy, not an instruction to create all these profiles as code immediately.

| Community dimension | Examples in this research set | Minimum distinction to preserve |
|---|---|---|
| Maritime evergreen conifer forest | Puget/Georgia Basin coastal lowlands | Moist coastal forest vs inland dry forest; wetland microsites separate. |
| Interior conifer woodland/forest | Spokane / Northern Rockies | Open ponderosa woodland vs mixed-conifer forest vs subalpine spruce-fir; elevation and moisture required. |
| Grassland and open savanna | Central Valley grassland, valley oak savanna, espinal | Low herbaceous matrix vs widely spaced canopy trees; don't fill open plains with forest lattice. |
| Riparian / floodplain forest | Central Valley riparian; Amazon várzea and igapó | River proximity is insufficient; flood regime, water type and terrace position matter. |
| Seasonal wetland | Central Valley vernal pools | Seasonal herbaceous basin and low woody cover vs permanent wetland/forest. |
| Temperate dry shrub-steppe | Great Basin | Sagebrush/bunchgrass vs saline basin shrub vs pinyon-juniper upland. |
| Hot desert scrub | Mojave and Arabian arid lands | Creosote-bursage vs dune/rock/wadi assemblages; substrate and runoff matter. |
| Mediterranean sclerophyll / heath | Cape, Southwest Australia, Chile | Fynbos vs renosterveld vs kwongan vs Chilean matorral; same climate label does not merge them. |
| Tropical seasonal / semi-evergreen | Eastern Java-Bali | Dry-season deciduousness vs semi-evergreen canopy; limestone and elevation refine. |
| Tropical ever-wet upland forest | Central Amazon terra-firme | Tall stratified upland forest vs floodplain and white-sand habitats. |
| Edaphic specialist vegetation | Cape sandstone/shale; kwongan sands; Amazon white sands; Bali limestone | Soil/substrate can override a coarse climate expectation. |
| Managed / planted vegetation | Towns, parks, gardens, orchards, oasis, street trees | Keep separate from native/wild communities and native-range inference. |

## 4. Asset coverage and evidence status

### 4.1 What is currently supported

The 20261216_111643 inventory snapshot contains 740 retained plant-model paths after manual candidate cleanup, represented by 492 CRC32+size fingerprints. All 740 DAE paths have same-archive CDAE pairs in that snapshot. The Phase 2 static model validation summary previously recorded 725 verified and 15 warning. These are inventory/static-validation facts, not an in-game asset approval.

The registry contains useful path-derived families and broad roles, including:
- Douglas fir, aspen/birch-conflict, poplar, juniper, redwood, beech and oak tree hints;
- generic bushes/shrubs and grass/groundcover candidates;
- eucalyptus, radiata pine and palm-related candidates;
- deadwood and special-placement/group/LOD variants that must not be mixed into ordinary single-tree pools.

A model may be technically parseable and still be the wrong shape, species, size, material, placement role or region.

### 4.2 Coverage matrix

| Ecological requirement | Current inventory/registry evidence | Status for ecological use |
|---|---|---|
| Pacific Northwest coastal conifers (hemlock, Sitka spruce, western redcedar, Pacific silver fir) | Douglas-fir family/asset is available; no clearly identified matching family for the others in the reviewed registry summary | Major native-identity gap; Douglas-fir is one component, not a complete coast palette. |
| Inland Northwest / Northern Rockies conifers (ponderosa pine, western larch, grand fir, Engelmann spruce, subalpine fir, western white pine, whitebark pine) | Douglas-fir plus ambiguous aspen/poplar and other generic conifer hints | Major gap; no exact species assignment. |
| Central Valley oak canopy | Generic oak and West Coast oak candidates; oak large/bush static checks and forest references exist | Best visual-review queue, but no confirmed valley oak/blue oak identity. |
| Central Valley riparian canopy | Three resolved poplar paths; stale unresolved poplar IDs also exist | Weak proxy queue only; not verified Fremont cottonwood. No clearly named willow/sycamore/alder/ash family in reviewed inventory. |
| Central Valley grassland/wetland flora | Generic green/dry grass and groundcover candidates | Structural-only; native perennial grass, vernal-pool and seasonal wetland species unverified. |
| Great Basin woodland | Utah juniper candidates and generic shrubs/grass | Conditional visual candidates; no confirmed sagebrush, bitterbrush, shadscale, greasewood or singleleaf pinyon. |
| Mojave scrub | Generic shrubs/grass; no confirmed creosote, bursage, Joshua tree, cactus or saltbush identity in reviewed shortlist | Major gap. |
| Arabian desert/wadi/dune | Generic shrubs/grass and fan-palm candidate family | Major gap; no confirmed *Vachellia*, *Tamarix*, *Calligonum*, *Haloxylon* or desert grass identity. Fan palm is not date palm. |
| Southwest Australia woodland/heath/mallee | Generic tall eucalyptus and radiata pine candidates; generic shrubs/grass | Partial structural candidates only; no confirmed jarrah, marri, karri, mallee form, Banksia/Hakea/Grevillea or kwongan restioid identity. |
| Cape fynbos/renosterveld/strandveld | Generic shrubs/grass and broadleaf hints | Major gap; no confirmed Proteaceae, Ericaceae, Restionaceae, renosterbos, geophyte or succulent-community identity. |
| Chilean matorral/espinal | Generic bush, grass and broadleaf/oak/beech hints | Major gap; no confirmed sclerophyllous native tree/shrub or espinal species identity. |
| Java-Bali seasonal/semi-evergreen forest | Generic tropical/broadleaf/palm candidates | Major gap; no reviewed candidate has confirmed identity for the listed Java-Bali taxa. |
| Amazon terra-firme / várzea / igapó / campinarana | Generic tropical/broadleaf/palm/shrub/grass candidates | Major gap; no confirmed Amazonian tree, floodplain, white-sand or liana/epiphyte asset palette. |

### 4.3 Candidate confidence vocabulary

Use these labels consistently in future asset review:

- `inventory_candidate`: path/family/role suggests a possible use; no technical or visual approval implied.
- `static_verified`: DAE structural checks passed; no renderer or ecological claim implied.
- `metadata_resolved`: a forest definition or managed-item reference resolves to the model path; no botanical identity implied.
- `material_binding_audited`: a DAE material binding matched a catalog definition; in-game VFS/material rendering remains unverified.
- `visual_proxy_candidate`: screenshot/model-viewer review suggests a useful broad silhouette; taxonomic identity remains unknown.
- `visual_approved_proxy`: explicitly reviewed for a named structural role and target scene context; still not a species identification.
- `species_verified`: requires trustworthy model provenance or authoritative asset metadata establishing the depicted taxon. Filename resemblance alone never qualifies.
- `runtime_verified`: exact active VFS path, material, scale/placement, LOD and in-game appearance have been tested in the intended spawn path.

These statuses are independent evidence dimensions where appropriate. For example, `static_verified` does not automatically imply `metadata_resolved`, `visual_approved_proxy` or `runtime_verified`.

## 5. Cross-cutting design rules for the future system

1. **Resolve habitat before selecting a model.** A community should be chosen from geographic context plus available habitat signals, then a role-specific model candidate selected. Do not select species directly from Köppen group or longitude.
2. **Separate wild and managed paths.** Towns, parks, gardens, orchards, OSM tree points/rows, street props and irrigated oasis plantings are not native stands.
3. **Keep vegetation layers independent.** Canopy trees, small trees, shrubs, vines, herbs, grasses, reeds, palms, deadwood and groundcover must not be collapsed into one tree list.
4. **Preserve density/structure as first-class properties.** Grassland, heath, desert scrub, open savanna and closed forest differ as much in cover and spacing as in species.
5. **Use conservative fallbacks.** If the regional asset is unavailable or unverified, use an explicitly generic structural proxy or omit the role; do not silently relabel a foreign species.
6. **Keep near/far consistency.** Any future mapping must account for ForestItemData, TSStatic fallback, far cards/imposters, OSM rows/points, turf GroundCover and detail-cell scatter as separate representations/paths.
7. **Respect optional pack availability.** Flora Pack presence/absence must be handled without turning missing regional models into invalid shape paths.
8. **Do not infer local habitat from point labels.** Elevation, slope/aspect, soil, hydrology, land cover, disturbance and urban land use remain unresolved inputs.
9. **No blanket palms.** Coconut, fan palm and date palm are not interchangeable, and cultivated/ornamental palms must be separate from wild native vegetation.
10. **Do not overwrite authored objects.** Editor/manual placements must retain their explicitly authored model and transform.

## 6. Priority order for remaining evidence work

### Priority 1 — Close high-impact evidence gaps before integration design

- Finish the tropical stock candidate subset review: exact paths, single-instance vs group/LOD role, forest references, DAE material bindings and screenshot review.
- Complete visual review of oak/poplar/generic shrub/grass candidates already queued for the Central Valley.
- Inspect the Douglas-fir diagnostic and PNW candidate assets as structural references only; do not mistake the known-good diagnostic for ecological approval.
- Verify whether generic/unclassified model paths contain plausible forms for missing regional roles before declaring an absolute asset absence.

### Priority 2 — Improve geographic/habitat evidence

- Sample additional points across the Puget/Georgia Basin, east-of-Cascades and Northern Rockies elevation bands.
- Add Central Valley riparian, foothill, vernal-pool and urban points rather than extrapolating from Sacramento city centre.
- Add Great Basin/Mojave/Arabian landform points for saline basin, wadi, dune, montane and oasis contexts.
- Add Southwest Australia/Cape/Chile points across soil, elevation and coastal gradients.
- Add Bali points across seasonal lowland, wetter lowland, limestone and montane settings; add Amazon points for terra-firme, white-water and black-water systems.
- Obtain terrain/elevation, land cover, soil/substrate and hydrography layers before encoding habitat rules.
- Resolve Santiago's exact runtime climate/cache-centre classification and Reno's local boundary sensitivity with the actual generated climate data and generator coordinate path.

### Priority 3 — Then prepare Phase 6

Phase 6 must not begin by editing runtime code. It must produce:
1. a proposed community/biome/realm/habitat data model;
2. a mapping of each existing spawn path to the proposed resolver and vegetation layer;
3. a candidate asset table with exact VFS paths and evidence statuses;
4. explicit behavior for Flora Pack present/absent and stock fallback;
5. separate treatment of wild, planted, OSM and editor-authored vegetation;
6. near/far/LOD, turf and detail-cell consistency requirements;
7. a file-by-file change list, migration plan, test plan and rollback plan;
8. unresolved questions and known representation gaps;
9. an explicit user review/approval checkpoint.

Only after the user approves that Phase 6 proposal may Phase 7 implementation begin. The existing diagnostic mix remains intact until then.

## 7. Source documents and evidence references

Internal project evidence:
- `docs/vegetation/PHASE4_SPAWN_PATH_GEOGRAPHY_AUDIT.md`
- `docs/vegetation/PHASE4_COORDINATE_SELECTOR_MATRIX.md`
- `docs/vegetation/PHASE4_ECOREGION_SELECTOR_CROSSWALK.md`
- `docs/vegetation/PHASE4_EKG1_CLIMATE_MATRIX_RESULTS.md`
- `docs/vegetation/PHASE5_PNW_NORTHERN_ROCKIES_COMMUNITIES.md`
- `docs/vegetation/PHASE5_CALIFORNIA_CENTRAL_VALLEY_COMMUNITIES.md`
- `docs/vegetation/PHASE5_CALIFORNIA_CENTRAL_VALLEY_ASSET_REVIEW.md`
- `docs/vegetation/PHASE5_GREAT_BASIN_MOJAVE_ARABIAN_COMMUNITIES.md`
- `docs/vegetation/PHASE5_SOUTHWEST_AUSTRALIA_CAPE_CHILE_COMMUNITIES.md`
- `docs/vegetation/PHASE5_TROPICAL_INDOMALAYAN_NEOTROPICAL_COMMUNITIES.md`
- `docs/VEGETATION_WORKLOG.md` (current branch hand-off and constraints)

## Status

The cross-region Phase 5 synthesis is complete for the 12 current reference points at the level of ecological community design and static inventory evidence. It does **not** mean all regions or asset candidates are ready for implementation. The largest remaining blockers are habitat data, tropical and non-US asset visual review, taxonomic identity, and exact runtime climate/cache-centre validation.

Recommended next action: finish the highest-value asset evidence passes and targeted habitat sampling, then draft the Phase 6 integration proposal for review. No runtime implementation is authorized by this document.


## Selector follow-up (2026-12-17)

The PNW world-zone gate in `flora.lua` previously allowed only temperate/boreal climate groups. That excluded Seattle's Csb cells even though Seattle and Vancouver share RESOLVE ECO_ID 364 and the existing geographic PNW flag. The gate now also permits the Mediterranean climate group within the existing PNW geographic bounds. Steppe-classified inland locations such as Spokane remain outside this PNW flora branch. This corrects the known climate-gate mismatch; it does not add a local habitat classifier or establish a complete native-species palette.



## Phase 7 registry status supersedes earlier phase-gate wording (2026-12-17)

The Phase 5 evidence matrix above remains the ecological research and inventory baseline. Its historical recommendation to prepare a Phase 6 proposal before Phase 7 implementation is superseded by the subsequent explicit Phase 7 approval and implementation recorded in the current worklog. For current implementation readiness, use `docs/vegetation/PHASE7_CROSS_REGION_READINESS_AUDIT.md` and `docs/vegetation/PHASE7_COMMUNITY_REGISTRY.md`.

Current registry snapshot: 11 regional profiles for 11 unique reference ECO_IDs; one partial link to the existing PNW Flora zone; ten `candidate_review_required` profiles; zero fully approved new regional palettes; zero registry-backed spawn-weight sets. Candidate families/model keys remain human-review metadata only. They are not generator assignments or taxonomic approvals. The resolver still requires explicit community, habitat and wild land-use context, and the palette accessor rejects all candidate-review profiles.
