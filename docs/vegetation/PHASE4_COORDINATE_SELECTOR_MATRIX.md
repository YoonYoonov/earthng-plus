# Phase 4 — Coordinate-level geographic selector matrix (preliminary)

Branch: feature/earthng-1.3-radar  
Scope: static evaluation of the existing coordinate predicates and vegetation selector branches. This is a rule-path matrix, not a live game execution or a validation of the exact climate class returned by the installed planet files.

## Important data boundary

The runtime climate reader is `biome.lua`:

- `biome.class(lon, lat)` reads `/earthng/planet/climate/<col>_<row>.bin`.
- `biome.dithered()` applies a deterministic offset up to 0.016 degrees before sampling.
- `biome.regional()` can replace sea/ice/ridge cells with a surrounding class.
- `generator.lua` caches climate places by 100 m bin and samples at the bin centre.

The source builder is `earthng/build_climate.py`. It documents the Beck et al. (2023) 1991–2020 Köppen-Geiger raster and produces the runtime binary blocks. The actual generated `.bin` blocks are not present in the repository tree fetched for this audit. Therefore the climate labels below are reference classes reported for representative city coordinates, not values read back from the game's exact binary block. Near climate boundaries, the game's dithered sample may differ.

## Coordinate matrix

The flags below are computed directly from the source predicates:
- `west = longitude < -30`
- `pacificNorthwest = -125 <= longitude <= -116.5 AND 42 <= latitude <= 49.5`
- `australia = 112 < longitude < 155 AND -45 < latitude < -10`
- palm eligibility follows the exact class/latitude expression in `biome.lua`.

| Test point (lon, lat) | Reference climate | Code flags | Expected selector path | Main audit observation |
|---|---|---|---|---|
| Sacramento, California (-121.4944, 38.5816) | Csa, Mediterranean | west=yes; PNW=no; Australia=no; palms=yes | Natural broadleaf -> `oakWest`; needle/high elevation -> `pineWest`; shrub -> `chaparralWest`; turf -> `pacific`. Settled trees can become `palmFan` on the palm roll. | The west-longitude flag sends a California set here, which is thematically plausible, but it is not checking the California ecoregion. |
| Santiago, central Chile (-70.6483, -33.4569) | Conflicting public point classifications: Csb in one Beck-derived source; BSk in another 1991–2020 source | west=yes; PNW=no; Australia=no; palms depend on the class | If Csb: same `oakWest`/`pineWest`/`chaparralWest` and `pacific` turf as Sacramento. If BSk: western-steppe path, `juniper` or `pineWest`, `desertShrub`, `basin` turf; global steppe flora zone is explicitly declined. | This is a high-value boundary test. The public class disagreement must be resolved against the exact runtime raster before recording a definitive expected output. Either branch demonstrates why longitude alone is not a biogeographic key. |
| Reno, Nevada (-119.8138, 39.5296) | BSk, cold steppe | west=yes; PNW=no; Australia=no; palms=no | Global steppe flora zone is declined; wild tree -> `juniper` or elevation-dependent `pineWest`; shrub -> `desertShrub`; turf -> `basin`. | The code comment explicitly intends an American Great Basin treatment here. It is still selected by the broad west/steppe combination, not by an ecoregion polygon. |
| Las Vegas, Nevada (-115.1372, 36.1750) | BWh, hot desert | west=yes; PNW=no; Australia=no; palms=yes | At this latitude the flora desert zone is declined by the 35.5° N cutoff. Wild tree -> `juniper` or elevation-dependent `pineWest`; shrub -> `desertShrubHot`; turf -> `desert`. Settled trees may be `palmFan` on the palm roll, otherwise the settled desert set. | The 35.5° cutoff is a broad latitude proxy for the saguaro boundary, not a local species-range test. The palm flag also enables planted fan palms at this latitude. |
| Seattle, Washington (-122.3321, 47.6062) | Csb, warm-summer Mediterranean | west=yes; PNW=yes; Australia=no; palms=yes | Despite being inside the PNW rectangle, `flora.worldZone()` only selects `pacific_northwest` when the climate group is temperate or boreal. For Csb the group is Mediterranean, so the global Mediterranean zone/set path wins; `bio.species` uses `oakWest`/`pineWest`, shrubs use `chaparralWest`, turf uses `pacific`. | Confirmed selector interaction: geographic PNW membership alone does not activate the PNW community for a Csb cell. |
| Vancouver, British Columbia (-123.1193, 49.2497) | Cfb, oceanic temperate | west=yes; PNW=yes; Australia=no; palms=no | PNW climate group condition passes; `flora.worldZone()` can select `pacific_northwest` if its stock/model gate passes. Turf class 15 selects `atlantic` via the special Cfb/Cfc branch. | Nearby to Seattle, but a Cfb rather than Csb class changes both the canopy community and the ground-cover set. The PNW canopy community and Atlantic-named GroundCover set can coexist. |
| Spokane, Washington (-117.4291, 47.6597) | BSk in one 1991–2020 city source | west=yes; PNW=yes; Australia=no; palms=no | Climate group is steppe, so the PNW community condition fails; western steppe flora zone is declined; tree -> `juniper` or `pineWest`; shrub -> `desertShrub`; turf -> `basin`. | The rectangular PNW flag does not imply a PNW forest community. Climate group gates it out. |
| Cape Town, South Africa (18.4232, -33.9258) | Csb, warm-summer Mediterranean | west=no; PNW=no; Australia=no; palms=yes | Mediterranean world zone if the Flora Pack's own-model threshold passes; otherwise stock `med`/`medPine`; shrub -> `chaparral`; turf -> `mediterranean`. Settled trees can become `palmFan` on the palm roll. | A Mediterranean climate in the Cape uses the same broad Old World Mediterranean selector as the Mediterranean basin. Climate analogy is not proof of native Cape flora. |
| Perth, Western Australia (115.8614, -31.9522) | Csa, hot-summer Mediterranean | west=no; PNW=no; Australia=yes; palms=yes | `flora.worldZone()` declines Australia. Non-settled tree -> `eucalyptus`; settled tree may be `palmFan` before the Australia branch; shrub still follows Mediterranean `chaparral`; turf -> `mediterranean`. | The Australia rectangle changes canopy trees but does not select Australian shrubland or a dedicated Australian GroundCover set. |
| Riyadh, Saudi Arabia (46.6753, 24.7136) | BWh, hot desert | west=no; PNW=no; Australia=no; palms=yes | If desert_east model gate passes, global Old World desert flora zone; otherwise stock desert sets. Settled trees can be `palmFan`; wild trees use the eastern desert pine/juniper path; shrubs -> `desertShrubHot`; turf -> `desert`. | The planted palm is a generic fan-palm choice, not a date-palm-specific native-range rule. |
| Denpasar, Bali (115.2167, -8.6500) | Am, tropical monsoon | west=no; PNW=no; Australia=no; palms=yes | Tropical world zone if model gate passes; otherwise tropical stock sets. Tree -> `tropical`, with low-elevation non-settled candidates sometimes `palmCoco`; shrub -> `tropicalBush`; turf -> `tropics`. Settled tree palm roll uses `palmCoco`. | Broad tropical grouping selects coconut palms in a region where cultivation is common, but does not distinguish planted coconut from wild native vegetation. |
| Manaus, Brazil (-60.0200, -3.1200) | Af, tropical rainforest | west=yes; PNW=no; Australia=no; palms=yes | Same broad tropical selector as Denpasar: `tropical`, occasional low-elevation `palmCoco`, `tropicalBush`, turf `tropics`. | The west flag has no effect in this rainforest branch. Two distant tropical realms are treated as the same broad model community. |

## Selector details that explain the matrix

### Climate groups

The source groups Köppen classes into broad selectors. The relevant groups are:
- Af/Am/Aw -> rainforest/rainforest/savanna.
- BWh/BWk -> desert; BSh/BSk -> steppe.
- Csa/Csb/Csc -> Mediterranean.
- Cfb/Cfc -> temperate, with separate oceanic tree-line handling and the `atlantic` GroundCover set for class 15/16.

The code's class-index mapping is the one in `biome.lua`'s GROUP table; do not replace it with an independently reordered legend.

### Palm rules

`biome.lua` sets `p.palms` for:
- all rainforest and savanna classes;
- BWh/BSh below 38° absolute latitude;
- Csa below 44°;
- Csb below 40°;
- Cwa/Cfa below 32°.

In `bio.species()`, settled trees use a hash roll of 55% in rainforest/savanna and 35% in other palm-eligible climates. Tree rows use a separate 40% roll. Beach candidates choose coconut in rainforest/savanna and fan palm otherwise. None of these checks a palm species' native-range polygon.

### Flora Pack availability gates

The global climate community is not guaranteed solely by climate and coordinates. `flora.worldZone()` calls `zoneOwn()`; most world zones are active only when at least 60% of their weighted canopy models are available as Flora Pack models. The PNW zone is marked stock-backed and is evaluated differently. The matrix therefore records both the intended branch and its availability condition.

### Ground cover is not the same selector as canopy

`turf.setOf()` independently maps:
- Mediterranean + west -> `pacific`; Mediterranean + non-west -> `mediterranean`.
- Steppe + west -> `basin`.
- Temperate Cfa -> `subtropic`; Cfb/Cfc -> `atlantic`; other temperate -> `temperate`.
- Rainforest -> `tropics`; savanna -> `savanna`; desert -> `desert`; boreal/tundra/ice -> `taiga`.

This explains why Vancouver can receive the PNW canopy community while its ground cover is selected from the Atlantic set.

## Confirmed findings from coordinate evaluation

1. **The PNW rectangle is not sufficient to activate the PNW flora.** The climate-group condition must also be temperate or boreal. A Csb point inside the rectangle follows the Mediterranean path.
2. **The same west flag crosses biogeographic realms.** Sacramento, Santiago, Reno, Las Vegas and Manaus all satisfy longitude < -30. Their very different climates then select West Coast, Great Basin or tropical assets using the same boolean.
3. **Perth has a partial Australia override.** It changes the non-settled tree set to eucalyptus and disables the global flora zone, but shrubs and GroundCover remain in the generic Mediterranean path.
4. **Cape Town is climate-analogous to Mediterranean Europe in the selector.** The current code has no Cape Floristic Region key, so climate similarity stands in for regional identity.
5. **Palm eligibility is a planting/climate heuristic, not native-range validation.** It can produce fan palms in Mediterranean and hot-desert towns and coconut palms in all rainforest/savanna towns.
6. **The PNW canopy and turf systems can disagree by design.** Vancouver's Cfb class can activate the PNW canopy zone while the turf selector chooses `atlantic`.

## Recommended next tests

1. Read the actual binary block for every listed coordinate using the exact game sampling algorithm, including dither and 100 m bin-centre sampling. Store raw class, dithered class, regional class and resulting group.
2. Repeat each point with a small local neighbourhood (at least a 5x5 sample at 1 km spacing) to detect climate-boundary sensitivity.
3. Query the RESOLVE 2017 ecoregion polygon at each coordinate and store `ECO_ID`, `ECO_NAME`, `BIOME_NAME` and `REALM`; use it as an independent geography key, not as a substitute for habitat/elevation.
4. Add explicit paired tests for Flora Pack present/absent, since the 60% model-availability gate changes which selector actually supplies the canopy.
5. Keep wild trees, planted trees, tree rows, street palms and decorative street props as separate expected-output assertions.

## Sources

### Project implementation
- `mod/lua/ge/extensions/e2r/biome.lua`
- `mod/lua/ge/extensions/e2r/generator.lua`
- `mod/lua/ge/extensions/e2r/flora.lua`
- `mod/lua/ge/extensions/e2r/turf.lua`
- `earthng/build_climate.py`

### External geography and climate references
- Beck et al. (2023), 1 km Köppen-Geiger maps 1901–2099, Scientific Data: https://www.nature.com/articles/s41597-023-02549-6
- GloH2O source map and data access: https://www.gloh2o.org/koppen/
- RESOLVE Ecoregions 2017, 846 terrestrial ecoregions, 14 biomes and 8 realms: https://developers.google.com/earth-engine/datasets/catalog/RESOLVE_ECOREGIONS_2017
- Sacramento Csa (1991–2020): https://statsclimat.com/climate/united-states/sacramento-5389489
- Santiago class disagreement: https://climatezonemap.com/city/santiago-cl and https://gettinghot.org/en/places/santiago
- Reno BSk: https://statsclimat.com/climate/united-states/reno-5511077
- Las Vegas BWh: https://climatezonemap.com/city/las-vegas-us
- Seattle Csb: https://climatezonemap.com/city/seattle-us
- Vancouver Cfb: https://climatezonemap.com/city/vancouver-ca
- Spokane BSk: https://statsclimat.com/climate/united-states/spokane-5811696
- Cape Town Csb: https://climatezonemap.com/city/cape-town-za
- Perth Csa: https://climatezonemap.com/city/perth-au
- Riyadh BWh: https://climate-world.space/en/cities/riyadh/climate/
- Denpasar Am: https://climatezonemap.com/city/denpasar-id
- Manaus Af: https://climatezonemap.com/city/manaus-br

The city-class references are screening evidence. The exact in-game class must be read from the exact planet binary block before turning a row into an automated regression assertion.

## Scope confirmation

Documentation-only. No generator, flora, biome, turf, world, detail, climate data, registry, model, archive, runtime behavior, diagnostic mix, branch or history was modified. No in-game result is claimed.


## Follow-up: reproducible EKG1 climate sampler (2026-12-16)

The repository includes `earthng/vegetation_geo_audit.py`, a standalone reader for the exact `EKG1` blocks generated by `earthng/build_climate.py`. It reproduces the current `biome.lua` block/pixel lookup, deterministic dither, regional ring selection, class-to-group mapping and the geographic/palm flags. It samples the 12 listed test points on a 5x5, 1 km neighbourhood by default.

Usage and limits are documented in `docs/vegetation/PHASE4_CLIMATE_BLOCK_SAMPLER.md`.

**Source version clarification:** `build_climate.py` points to Figshare file `61012822`, identified by the dataset documentation as the corrected January 2026 v2 archive (v1 file 45057352 is superseded). The archive is CC BY 4.0. The source builder extracts `1991_2020/koppen_geiger_0p00833333.tif` and downsamples every second source pixel to the one-arc-minute EKG1 grid. This makes the sampler reproducible against the exact project build input, rather than a third-party city-climate lookup.

The generated climate blocks were not available in the assistant execution environment, so no coordinate sample output is claimed. The helper also does not emulate generator.lua's 100 m cache-centre selection or Flora Pack availability gate; it provides the exact biome.lua climate result at the requested geographic point. Unit tests cover the binary format and selector predicates using synthetic data; CI result is tracked separately.


## Independent ecoregion lookup tooling (2026-12-16)

Added `earthng/vegetation_ecoregion_audit.py` and mocked unit tests. The utility queries the RESOLVE 2017 ArcGIS FeatureServer layer 0 for each of the 12 coordinate centres and returns ECO_ID, ECO_NAME, BIOME_NAME, REALM and LICENSE. Multiple intersecting features are retained to expose boundary overlaps. Run instructions are in `PHASE4_CLIMATE_BLOCK_SAMPLER.md`.

The service metadata confirms the polygon layer and requested fields, but the live point queries have not yet been executed in this environment. Therefore the matrix still contains no claimed RESOLVE polygon assignments. RESOLVE is an independent biogeographic context layer, not a replacement for climate, elevation, land cover or habitat evidence.
