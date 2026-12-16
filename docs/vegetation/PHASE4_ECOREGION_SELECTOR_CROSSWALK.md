# Phase 4 — RESOLVE ecoregion / current selector crosswalk

**Date:** 2026-12-16  
**Branch:** `feature/earthng-1.3-radar`  
**Reviewed baseline HEAD:** `c753714ba600de57084ed1585cc9980914c33bac`  
**Scope:** Documentation-only comparison of the completed RESOLVE point lookups with the existing climate/geographic selector audit. No Lua, assets, runtime behavior, generator rules or registry records were changed.

## Purpose and evidence

This crosswalk joins two existing Phase 4 evidence sets:

1. Live user-run RESOLVE 2017 point-in-polygon results for 12 coordinate cases, recorded in [PHASE4_RESOLVE_ECOREGION_RESULTS.md](PHASE4_RESOLVE_ECOREGION_RESULTS.md).
2. Static source analysis of the current selectors, recorded in [PHASE4_COORDINATE_SELECTOR_MATRIX.md](PHASE4_COORDINATE_SELECTOR_MATRIX.md) and [PHASE4_SPAWN_PATH_GEOGRAPHY_AUDIT.md](PHASE4_SPAWN_PATH_GEOGRAPHY_AUDIT.md).

RESOLVE gives an independent ecoregion/biome/realm label at each point. The selector matrix describes current code paths using representative climate classes and source predicates. These are complementary layers, not a direct validation of exact in-game output: the exact binary climate sample, dither, 100 m generator cache-centre behavior, Flora Pack availability gates and actual spawned assets have not all been observed for these coordinates in-game.

## Point-by-point crosswalk

| Point | RESOLVE ecoregion / biome | Existing selector behavior from static audit | Finding and design implication |
|---|---|---|---|
| Sacramento, CA | California Central Valley grasslands; Temperate Grasslands, Savannas & Shrublands; Nearctic | Reference climate Csa. `west=true`; Mediterranean path uses western oak/pine/chaparral sets; turf uses `pacific`; settled-tree palm roll is eligible. | **Clear ecological-resolution gap.** The broad Mediterranean climate and west-longitude selectors do not identify the Central Valley grassland ecoregion. Future design must distinguish valley grassland/savanna, riparian corridors, foothill woodland and planted urban trees. The RESOLVE label alone is not a planting palette. |
| Santiago, CL | Chilean Matorral; Mediterranean Forests, Woodlands & Scrub; Neotropic | `west=true`. If runtime class is Csb, it follows the same broad western Mediterranean sets as Sacramento; if BSk, it follows western steppe logic. Public city references disagree, so the exact game raster sample is unresolved. | **High-priority climate/ecoregion cross-check.** The ecoregion strongly supports a distinct Chilean matorral community, but first read the exact in-game climate class and neighborhood. Do not treat the conflicting public class as settled. |
| Reno, NV | Great Basin shrub steppe; Deserts & Xeric Shrublands; Nearctic | Reference climate BSk; `west=true`; western steppe route, global steppe Flora zone declined, tree selection uses western juniper/pine logic, shrubs use `desertShrub`, turf `basin`. | Current climate logic already differs from hot desert, but it does not explicitly key on Great Basin ecoregion. Candidate community should emphasize Great Basin shrub-steppe and elevation/moisture variation. |
| Las Vegas, NV | Mojave desert; Deserts & Xeric Shrublands; Nearctic | Reference climate BWh; `west=true`; hot-desert tree/shrub/turf path; shrubs use `desertShrubHot`, turf `desert`; settled-tree palm roll can apply. | **Partial distinction already exists through climate**, not through ecoregion identity. The Mojave should remain distinct from Great Basin even though both share the RESOLVE macro-biome. Review planted fan-palm eligibility separately from wild desert vegetation. |
| Seattle, WA | Puget lowland forests; Temperate Conifer Forests; Nearctic | Reference climate Csb; inside PNW rectangle, but Mediterranean climate group prevents PNW canopy zone activation; western Mediterranean sets and `pacific` turf are selected. | **Selector discontinuity.** The point lies in the same RESOLVE ecoregion as Vancouver but follows a different canopy selector because of the climate-group gate. This may or may not be desirable; exact in-game climate and actual pack gate need confirmation before proposing a correction. |
| Vancouver, BC | Puget lowland forests; Temperate Conifer Forests; Nearctic | Reference climate Cfb; PNW rectangle and temperate group pass, so PNW canopy zone can activate if its model-availability gate passes; turf class 15 selects `atlantic`. | Same ecoregion as Seattle, but a different canopy/turf path. The canopy/turf split is an existing independent selector design, not proof of an error. Compare neighborhood climate and actual Flora Pack gate before deciding whether both points should share one community profile. |
| Spokane, WA | Northern Rockies conifer forests; Temperate Conifer Forests; Nearctic | Reference climate BSk; geometrically inside PNW rectangle, but steppe group blocks PNW zone; western steppe tree/shrub/turf path is used. | **Potential mismatch worth targeted review.** RESOLVE identifies a conifer-forest ecoregion while the point climate reference selects steppe logic. Could reflect local aridity, elevation, point placement or coarse climate resolution. Need exact runtime climate, elevation/landform and neighborhood samples; do not override the climate based on one polygon label. |
| Cape Town, ZA | Renosterveld shrubland; Mediterranean Forests, Woodlands & Scrub; Afrotropic | Reference climate Csb; `west=false`; generic Mediterranean world-zone path if its Flora Pack gate passes; otherwise stock Mediterranean sets; chaparral shrubs and Mediterranean turf. | **Biogeographic distinction missing from climate analogy.** A generic Mediterranean selector does not identify Cape Renosterveld or Cape flora. A dedicated regional community is a Phase 5 candidate, subject to asset/range evidence. |
| Perth, AU | Southwest Australia woodlands; Mediterranean Forests, Woodlands & Scrub; Australasia | Australia rectangle is true; global Flora world-zone path declines Australia; non-settled canopy can use eucalyptus, but shrubs remain generic chaparral and turf remains Mediterranean. Settled-tree palm roll occurs before the Australia tree branch. | **Partial regional override.** Canopy has an Australia-specific route, but shrub and ground-cover selectors remain generic Mediterranean, and planted palms are a separate path. A Southwest Australia profile should consider woodland structure, understory and planted-vs-wild distinctions. |
| Riyadh, SA | Arabian desert; Deserts & Xeric Shrublands; Palearctic | BWh, `west=false`; eastern desert route if the relevant Flora model gate passes, otherwise stock desert sets; hot-desert shrubs and desert turf; settled palms may be selected by broad eligibility. | Climate selects desert correctly at a broad level, but there is no explicit Arabian ecoregion/native-range selector. Review date palm vs fan palm and wild vs urban planting separately. |
| Denpasar, ID | Eastern Java-Bali rain forests; Tropical & Subtropical Moist Broadleaf Forests; Indomalayan | Am tropical monsoon; broad tropical world zone if its model gate passes, otherwise stock tropical sets; tropical bushes/turf; low-elevation coconut candidates and settled coconut-palm roll. | **Realm-level distinction absent.** The current tropical selector is broad and does not encode Java-Bali composition. Coconut should be treated as cultivated/land-use dependent rather than assumed to be the default wild canopy. |
| Manaus, BR | Japurá-Solimões-Negro moist forests; Tropical & Subtropical Moist Broadleaf Forests; Neotropic | Af rainforest; same broad tropical tree/shrub/turf selector family as Denpasar; `west=true` has no meaningful effect in this rainforest branch. | **Realm-level distinction absent.** Same macro-biome does not mean same flora. Amazonian communities need a separate Neotropical profile from Indomalayan island rainforest, supported by verified assets and botanical evidence. |

## Cross-cutting findings

### 1. Climate group is not an ecoregion

The RESOLVE results show several cases where a climate-only selector cannot express the local ecological unit:

- Sacramento: Mediterranean climate reference versus Central Valley grassland ecoregion.
- Cape Town: Mediterranean climate reference versus Renosterveld shrubland in Afrotropic.
- Perth: Mediterranean climate reference versus Southwest Australia woodland in Australasia.

This does not make climate selection useless. Climate is an environmental constraint; ecoregion is a biogeographic context. The eventual design should combine them rather than replace one with the other.

### 2. A shared biome or climate does not imply a shared species pool

- Santiago and Cape Town share the RESOLVE Mediterranean macro-biome but belong to different realms and ecoregions.
- Denpasar and Manaus share tropical moist broadleaf forest biome but belong to Indomalayan and Neotropic realms.
- Reno, Las Vegas and Riyadh share the RESOLVE deserts/xeric-shrublands macro-biome but represent different ecoregions and biogeographic settings.

The Phase 5 community model should not use the RESOLVE biome name as a direct species list.

### 3. Nearby points can expose selector boundaries

Seattle and Vancouver share ECO_ID 364, but the representative climate classes lead to different canopy and ground-cover paths. Spokane is inside the PNW rectangle but its steppe climate group blocks the PNW zone. This is a valuable targeted test cluster, not yet proof that any one branch is wrong.

### 4. Existing regional overrides are incomplete across vegetation layers

Perth is the clearest example: its Australia rule affects non-settled canopy selection, while shrub and turf paths remain Mediterranean. More generally, canopy, shrub, herb, ground-cover, decorative planting, palm and OSM point paths are independent selectors. A future regional design must specify which layers each community controls and which remain separate.

### 5. Planted vegetation must remain separate from native/wild communities

Urban trees, orchards, roadside rows, street palms and decorative props must not be assigned native-range rules as if they were wild stands. The existing spawn-path audit already distinguishes many of these paths; Phase 5 should preserve that distinction.

## Priority list for Phase 5 design

These are research/design priorities, not approved code changes:

1. **Pacific Northwest / Northern Rockies boundary:** reconcile Seattle, Vancouver and Spokane with exact in-game climate samples, elevation and local neighborhood samples; preserve the distinction between coastal and interior communities where evidence supports it.
2. **California Central Valley:** separate grassland/open savanna and riparian/foothill contexts from generic western Mediterranean canopy.
3. **Southwest Australia:** extend beyond the current eucalyptus canopy override to evaluate shrub, ground-cover and planted-tree layers.
4. **Cape Floristic Region and Chilean Matorral:** avoid treating all Mediterranean-climate regions as one Old World/West Coast species pool.
5. **Indomalayan vs. Neotropical rainforest:** define distinct regional community candidates; do not assume coconut is a default wild tree.
6. **Great Basin, Mojave and Arabian deserts:** preserve separate regional candidates even where the RESOLVE macro-biome is shared.

## Required follow-up evidence before implementation

- Run `vegetation_geo_audit.py` against the user's actual generated EKG1 blocks for all 12 points and retain the output.
- Compare a local neighborhood (the existing 5×5, 1 km sampler) to identify climate boundaries and mixed conditions.
- Record elevation/landform and relevant water/riparian context for priority cases.
- Confirm Flora Pack present/absent availability gates for the current selectors.
- Use authoritative botanical/range references before assigning species to any ecoregion.
- Join candidate species to Phase 3 registry records without promoting filename hints to confirmed taxonomy.
- Keep wild and planted/decorative selectors separate.

## Scope and status

This is a static, evidence-based crosswalk. It does not claim that the current generated world has been sampled at these exact points, that a species is native solely because of an ecoregion label, or that a specific asset is approved for any community. No generator, flora, biome, turf, world, detail, climate data, asset registry, model, archive, runtime behavior, branch history or temporary diagnostic was modified.

**Recommended next phase:** begin Phase 5 community design as a documentation-only candidate matrix after completing the exact EKG1 climate sample and neighborhood review for the priority coordinates. Phase 6 integration planning and approval remain separate; Phase 7 implementation is not authorized by this report.
