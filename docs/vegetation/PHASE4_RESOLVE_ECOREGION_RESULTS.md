# Phase 4 RESOLVE ecoregion results

**Date:** 2026-12-16  
**Repository:** Yoooooon666/earthng-plus  
**Branch:** feature/earthng-1.3-radar  
**Scope:** Read-only ecological/geographic audit. No game/runtime files changed.

## Purpose

Record the live user-side point-in-polygon results from the RESOLVE 2017 terrestrial ecoregions service for the 12 Phase 4 coordinate cases. These results provide an independent ecological geography layer to compare with EarthNG's existing climate and coordinate selectors.

RESOLVE provides ecoregion polygons and attributes. It does **not** provide a species planting list or prove that a particular game asset belongs in a location. Species-level assignments require additional botanical/range evidence and review of the Phase 3 asset registry.

## Execution and reliability

The user ran:

    py -3 .\earthng\vegetation_ecoregion_audit.py --format csv --output out/vegetation-ecoregions.csv --resume

Observed output:
- All 12/12 coordinate cases completed.
- 0 points lacked a terrestrial polygon.
- Sacramento encountered ArcGIS HTTP/JSON 429 and succeeded after two retries (65s, then 130s).
- The checkpoint/resume-enabled run completed successfully.

The user then ran:

    py -3 -m unittest discover -s earthng -p "test_vegetation_ecoregion_audit.py"

Observed result: 4 tests passed (OK). The tests cover attribute extraction, no-feature handling, ArcGIS JSON 429 retry, and JSON serialization/parsing of the CSV matches field.

## Observed results

| Site | ECO_ID | ECO_NAME | BIOME_NAME | REALM |
|---|---:|---|---|---|
| Sacramento_CA | 385 | California Central Valley grasslands | Temperate Grasslands, Savannas & Shrublands | Nearctic |
| Santiago_CL | 596 | Chilean Matorral | Mediterranean Forests, Woodlands & Scrub | Neotropic |
| Reno_NV | 430 | Great Basin shrub steppe | Deserts & Xeric Shrublands | Nearctic |
| Las_Vegas_NV | 433 | Mojave desert | Deserts & Xeric Shrublands | Nearctic |
| Seattle_WA | 364 | Puget lowland forests | Temperate Conifer Forests | Nearctic |
| Vancouver_BC | 364 | Puget lowland forests | Temperate Conifer Forests | Nearctic |
| Spokane_WA | 361 | Northern Rockies conifer forests | Temperate Conifer Forests | Nearctic |
| Cape_Town_ZA | 90 | Renosterveld shrubland | Mediterranean Forests, Woodlands & Scrub | Afrotropic |
| Perth_AU | 206 | Southwest Australia woodlands | Mediterranean Forests, Woodlands & Scrub | Australasia |
| Riyadh_SA | 809 | Arabian desert | Deserts & Xeric Shrublands | Palearctic |
| Denpasar_ID | 230 | Eastern Java-Bali rain forests | Tropical & Subtropical Moist Broadleaf Forests | Indomalayan |
| Manaus_BR | 473 | Japurá-Solimões-Negro moist forests | Tropical & Subtropical Moist Broadleaf Forests | Neotropic |

There are **11 unique ECO_IDs across 12 points**. Seattle and Vancouver share ECO_ID 364; the other ten points each map to a different ecoregion.

## Initial interpretation for Phase 4

These are audit findings and design implications, not implementation instructions:

1. **Sacramento:** the point maps to California Central Valley grasslands, despite the broader regional Mediterranean-climate association often used in climate screening. This demonstrates that climate class and ecoregion are distinct dimensions; do not infer a grassland plant palette from the ecoregion label alone.
2. **Reno vs. Las Vegas:** Great Basin shrub steppe and Mojave desert are distinct ecoregions, even though both share the broad deserts/xeric-shrublands biome. A single generic desert selector would lose useful ecological distinctions.
3. **Seattle/Vancouver vs. Spokane:** Seattle and Vancouver share Puget lowland forests (ECO_ID 364), while Spokane maps to Northern Rockies conifer forests (361). This supports investigating coastal-vs-interior community distinctions, while noting that one point per city is not enough to define regional boundaries.
4. **Santiago, Cape Town and Perth:** all three fall within the broad Mediterranean-forest/woodland/scrub biome, but belong to different ecoregions and biogeographic realms. The biome label must not be treated as a shared species list.
5. **Denpasar vs. Manaus:** both are tropical/subtropical moist broadleaf forests, but have different ecoregions and realms. A single universal tropical asset palette would be ecologically overbroad.
6. **Riyadh:** Arabian desert is a distinct ecoregion; it should not automatically inherit Mojave or Great Basin species assumptions.

### Caution about Sacramento

The RESOLVE biome result is a polygon-level classification at the sampled coordinate. It does not by itself establish the exact local vegetation structure at every nearby location, nor does it invalidate a climate-derived Mediterranean class. The two datasets describe different aspects of geography and should be reconciled, not forced into one label.

## Relationship to existing EarthNG audit findings

Compare this result set with:
- docs/vegetation/PHASE4_SPAWN_PATH_GEOGRAPHY_AUDIT.md
- docs/vegetation/PHASE4_COORDINATE_SELECTOR_MATRIX.md
- docs/vegetation/PHASE4_CLIMATE_BLOCK_SAMPLER.md
- docs/vegetation/VEGETATION_ASSET_REGISTRY.md and JSON registry

Previously identified selector issues remain observations, not approved changes:
- west is a longitude predicate (lon < -30), not an ecoregion.
- PNW selection uses a broad coordinate rectangle plus climate-group conditions.
- Perth's Australia rectangle affects the non-settled tree selector, while shrub/turf paths remain separate.
- Cape Town has no dedicated Cape Floristic/Renosterveld selector.
- Palm eligibility uses broad climate/latitude checks rather than species-native-range checks.
- GroundCover, Flora Pack vegetation, deadwood and far-tree representations have separate selection paths.

## Recommended next work

1. Preserve this report as the record of the live RESOLVE lookup.
2. Build a comparison matrix that places each coordinate's RESOLVE ecoregion beside the exact in-game EKG1 climate sample and the current selector outcomes.
3. Add neighbourhood sensitivity checks before treating a single point as representative of a whole city/region.
4. Use the resulting discrepancies to draft Phase 5 ecological community candidates, cross-referencing only suitably evidenced assets in the Phase 3 registry.
5. Keep natural/wild vegetation distinct from urban, roadside, orchard and ornamental plantings.

## Explicit non-actions and limits

- No changes to generator.lua, flora.lua, biome.lua, world.lua, turf.lua, detail.lua, game archives, models, registry contents or runtime behavior were made for this lookup.
- No generator integration is authorized by this report.
- Twelve point samples are a diagnostic sample, not a global ecoregion coverage audit.
- The RESOLVE result is a geographic/ecoregion reference, not a botanical species-range database.
- No in-game rendering, plant abundance, local microclimate or exact vegetation composition is proven by these results.

## Reproduction

Run tests:

    py -3 -m unittest discover -s earthng -p "test_vegetation_ecoregion_audit.py"

Run or resume the lookup:

    py -3 .\earthng\vegetation_ecoregion_audit.py --format csv --output out/vegetation-ecoregions.csv --resume

The user-side CSV is generated under out/; it is not assumed to be committed to the repository. This document records the observed console/table output so a future chat can recover the verified result without relying on local files.
