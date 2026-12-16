# Phase 4 EKG1 climate matrix results

Date: 2026-12-16

## Scope and reproducibility

The user generated the project's EKG1 climate blocks locally with `earthng/build_climate.py` and ran the offline sampler `earthng/vegetation_geo_audit.py`.

Build command:

```powershell
py -3 .\earthng\build_climate.py
```

Sampler command:

```powershell
py -3 .\earthng\vegetation_geo_audit.py --climate-dir out/climate/1 --radius 2 --spacing-km 1 --format csv --output out/vegetation-climate-matrix.csv
```

User-reported build result:
- Source archive downloaded successfully after one resumable read timeout.
- 464 EKG1 blocks created in `out/climate/1/`.
- Total block size reported as 167,043 kB.
- `index.txt` exists.
- Sampler emitted `samples=300 base_class_zero=10`.

The matrix contains 12 coordinate centres, each sampled on a 5x5 neighbourhood at 1 km spacing. The CSV was independently checked with Python's `csv.DictReader`: Seattle had exactly 25 rows, no blank offset values, and exactly one row with offsets (0,0). The apparent blank `offset_km_y` values and repeated centre rows came from the PowerShell `Import-Csv` display/parsing path, not from the CSV data. PowerShell's cast of an empty string to numeric zero caused the earlier centre filter to match every row with a blank displayed y-offset. No source CSV correction was required.

## Climate neighbourhood results

The following counts are the 25 samples per site grouped by the sampler's `regional_symbol` and `climate_group`.

| Site | Regional class distribution | Interpretation |
|---|---|---|
| Sacramento_CA | Csa Mediterranean: 25 | Uniform across sampled neighbourhood |
| Santiago_CL | BSk steppe: 18; Csa Mediterranean: 7 | Mixed climate-class neighbourhood |
| Reno_NV | BSk steppe: 18; Csa Mediterranean: 7 | Mixed climate-class neighbourhood |
| Las_Vegas_NV | BWh desert: 25 | Uniform |
| Seattle_WA | Csb Mediterranean: 25 | Uniform |
| Vancouver_BC | Cfb temperate: 25 | Uniform |
| Spokane_WA | Dsa temperate: 25 | Uniform |
| Cape_Town_ZA | Csb Mediterranean: 25 | Uniform |
| Perth_AU | Csa Mediterranean: 25 | Uniform |
| Riyadh_SA | BWh desert: 25 | Uniform |
| Denpasar_ID | Am rainforest: 25 | Uniform |
| Manaus_BR | Af rainforest: 25 | Uniform |

Ten of the 300 base-pixel samples had `base_class=0`: six in Seattle, two in Vancouver and two in Cape Town. These are base-pixel results, not necessarily final regional classifications. The sampler's dither and regional fallback can recover a nonzero class from nearby cells. A directly inspected Seattle sample demonstrates this: `base_class=0`, `dithered_class=9`, `raw_class_after_ocean_fallback=9`, `regional_class=9` (Csb). Do not interpret all ten base zeros as ten missing final climate classifications.

## Comparison with RESOLVE 2017 ecoregions and existing selectors

The independent RESOLVE lookup recorded 11 unique ECO_IDs across the 12 centres; Seattle and Vancouver share ECO_ID 364 (Puget lowland forests). Combining that geography with this EKG1 neighbourhood screen confirms several important distinctions:

1. **Seattle and Vancouver:** same RESOLVE ecoregion, but uniformly different climate groups in the sampled matrices: Seattle Csb/Mediterranean; Vancouver Cfb/temperate. The current PNW canopy path is climate-gated as well as geographically gated, so the two centres can take different selector paths inside the same mapped ecoregion.
2. **Spokane:** the RESOLVE label is Northern Rockies conifer forests, while the sampled climate group is uniformly temperate (Dsa). This is not a species-pool definition and should not be used to infer a steppe community from the former point-source uncertainty.
3. **Sacramento:** the RESOLVE polygon is California Central Valley grasslands, while the climate neighbourhood is uniformly Csa/Mediterranean. The broad climate selector does not express the grassland-vs-riparian/foothill/urban land-cover distinction.
4. **Reno and Las Vegas:** the neighbourhoods distinguish BSk steppe around Reno from BWh desert around Las Vegas; RESOLVE independently assigns Great Basin shrub steppe and Mojave desert. The two desert/xeric ecoregions should not be collapsed into one assumed species list.
5. **Santiago and Reno:** both have 18/25 BSk and 7/25 Csa regional classifications. Their sampled neighbourhoods are mixed, so a single centre class is insufficient to describe local boundary sensitivity.
6. **Cape Town and Perth:** both are Csb/Csa Mediterranean-group climates respectively, but RESOLVE assigns distinct Afrotropic Renosterveld and Australasian Southwest Australia woodlands. Perth's existing Australia rectangle is therefore a meaningful separate selector dimension; Cape Town has no equivalent Cape Floristic region key in the reviewed selectors.
7. **Denpasar and Manaus:** both are uniformly rainforest-group climates, but their RESOLVE realms and ecoregions differ (Indomalayan Eastern Java-Bali rain forests vs Neotropical Japurá-Solimões-Negro moist forests). A shared broad tropical climate group is not a shared native species palette.
8. **Riyadh:** uniformly BWh desert and Arabian desert ecoregion. Do not infer Mojave or Great Basin plant ranges from the shared broad arid climate category.

The climate flags are also only coarse selector predicates: `west` is longitude < -30; the PNW flag is the configured rectangle; the Australia flag is the configured rectangle; palm and arid flags follow the copied biome.lua logic. They are not native-range, habitat, elevation or land-use checks.

## Interpretation and limitations

- The EKG1 blocks were generated locally from the project's configured Beck et al. 1991–2020 source archive. This is a user-reported successful build and execution, not an independent checksum or raster provenance audit.
- The sampler reproduces the EKG1 point lookup, dither, regional ring logic and copied climate flags. It is an offline audit utility, not the game runtime.
- It does not reproduce the generator's separate 100 m world-bin cache-centre selection, map affine transform, tile-specific context, all spawn paths, Flora Pack availability threshold, elevation/habitat constraints, OSM tags or final model spawn.
- The 5x5 samples at 1 km spacing are spatially correlated and the source climate grid is coarser (about 1.85 km). Counts describe this local sensitivity screen, not 25 independent climate observations.
- RESOLVE polygons identify ecoregions, not species ranges or local native plant inventories. A point label does not settle mixed land cover or neighbourhood transitions.
- No botanical species assignment, runtime output, visual suitability, performance result or in-game correctness is established by this matrix.
- The earlier first sampler run against a missing climate directory returned 300 base zeros and is invalid. It must not be used as evidence; the successful run described here supersedes it.

## Phase 5 research priorities

Use the combined evidence to guide documentation/research, not implementation:
- PNW coastal vs interior conifer communities and the Seattle/Vancouver selector split.
- Central Valley grassland, riparian, foothill and planted/urban distinctions.
- Great Basin vs Mojave vs Arabian arid communities.
- Cape Floristic/Renosterveld and Chilean Matorral distinctions from generic Mediterranean climate.
- Southwest Australia woodland communities and planted eucalyptus/palm handling.
- Indomalayan vs Neotropical rainforest communities.
- For mixed Santiago/Reno neighbourhoods, investigate additional points, terrain/elevation and local land-cover context before proposing a resolver rule.

No generator, flora, biome, turf, world or detail Lua, game archives/assets, registry contents, temporary diagnostic mix, branch history or runtime behavior was changed. This is Phase 4 documentation/evidence only. Phase 6 integration design and separate explicit approval remain prerequisites before any Phase 7 implementation.
