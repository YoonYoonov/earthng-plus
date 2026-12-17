# Phase 7 — source stack and habitat evidence policy

## Status and scope

This document selects a conservative candidate source stack for producing the offline tile records consumed by:

- `vegetation_context_provider.lua`
- `vegetation_context_dataset.lua`
- `vegetation_context_cache.lua`
- `vegetation_context_runtime.lua`

It does not create production classifications, download source data, assign regional palettes, or enable the generator. No source-to-vocabulary mapping is approved by this document.

The target runtime tile size remains 500 m unless a later explicit design change updates both the dataset and caller contract. Source rasters retain their native resolution during preprocessing; they are summarized onto the runtime tile grid with per-source coverage and provenance, not resampled into invented 500 m detail.

## Candidate source stack

| Dimension | Candidate source | Native scale / coverage | Intended use | Important limit |
|---|---|---|---|---|
| Geographic constraint | RESOLVE Ecoregions 2017 (existing EGR1 pipeline) | Global terrestrial ecoregion polygons | ECO_ID and source feature identity as broad regional constraint | Not a local habitat or land-use classifier |
| Land cover / land use evidence | ESA WorldCover 2021 v200 | Global, approximately 10 m; 11 classes | Tile-level proportions of tree cover, shrubland, grassland, cropland, built-up, bare/sparse, snow/ice, permanent water, herbaceous wetland, mangrove, moss/lichen | Overall accuracy is 76.7%; global score is not a calibrated per-pixel or per-tile confidence |
| Elevation evidence | Copernicus DEM GLO-30 | Global, 30 m DSM | Broad elevation bands and terrain context; preserve DSM provenance | DSM includes vegetation, buildings and infrastructure; do not describe it as bare-earth terrain |
| Hydrology evidence | HydroSHEDS products, selected per region/product | Global products vary by layer and resolution | Broad basin, river-network and drainage context | Product licenses differ; HydroSHEDS warns global products may be inadequate for small local catchments |
| Soil / substrate evidence | ISRIC SoilGrids | Global, 250 m; soil properties and uncertainty | Broad texture / coarse-fragment / pH constraints where supported | Soil properties do not identify bedrock lithology, dune geomorphology or salinity by themselves; REST API currently paused |
| Specialized substrate evidence | Region-specific geological / geomorphological inventories (to be selected per profile) | Variable | Limestone, gypsum, saline, dune, volcanic, serpentine and other substrate-specific claims | No global source is approved yet; no inference from SoilGrids texture alone |

### Official source references

- ESA WorldCover data access, product versions, download formats, license and validation: https://esa-worldcover.org/en/data-access
- ESA WorldCover 2021 v200 Product User Manual: https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/docs/WorldCover_PUM_V2.0.pdf
- ESA WorldCover 2021 v200 validation report: linked from the official data-access page.
- Copernicus DEM product description, DSM distinction, global GLO-30 coverage and licensing: https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM
- HydroSHEDS product catalog and product-specific licensing: https://www.hydrosheds.org/products
- HydroSHEDS FAQ, including product-specific license caveat and local-scale limitations: https://www.hydrosheds.org/faq
- ISRIC SoilGrids description, 250 m properties, uncertainty and CC BY 4.0: https://isric.org/explore/soilgrids
- SoilGrids technical documentation and alternative access routes: https://docs.isric.org/globaldata/soilgrids/

## Classification contract

### 1. Keep the dimensions separate

- **Community** is the regional ecological profile candidate from the registry. RESOLVE ECO_ID may constrain the candidate profile but cannot establish a local plant community on its own.
- **Habitat** is the local structural/ecological class. WorldCover proportions can support broad structure (tree, shrub, grass, cropland, built-up, bare, wetland, mangrove), but cannot directly prove named plant associations such as ponderosa pine woodland, fynbos, varzea or limestone forest.
- **Land use** is a distinct dimension. WorldCover cropland and built-up are evidence for managed/urban land-cover classes; tree cover is not automatically wild forest, and grassland is not automatically natural grassland.
- **Hydrology**, **substrate**, **elevation** and **wetness** are independent dimensions with their own source evidence. Do not copy one dimension's evidence into another.

### 2. WorldCover class mapping is intentionally coarse

WorldCover 2021 v200 class codes:

| Code | Source label | Allowed evidence interpretation |
|---:|---|---|
| 10 | Tree cover | Tree-cover fraction |
| 20 | Shrubland | Shrub-cover fraction |
| 30 | Grassland | Grass-cover fraction |
| 40 | Cropland | Cropland fraction / managed-land evidence |
| 50 | Built-up | Built-up fraction / artificial-surface evidence |
| 60 | Bare / sparse vegetation | Bare-surface fraction; not a substrate identity |
| 70 | Snow and ice | Snow/ice fraction |
| 80 | Permanent water bodies | Open-water fraction |
| 90 | Herbaceous wetland | Wetland-cover fraction; not proof of flood regime |
| 95 | Mangroves | Mangrove-cover fraction |
| 100 | Moss and lichen | Moss/lichen fraction |

No direct mapping from a single WorldCover class to a registry habitatKey is approved. The preprocessing pipeline must preserve class fractions, valid-pixel coverage, nodata fraction, source tile IDs and source version. A tile with mixed classes remains mixed; no majority class may be silently promoted to a definitive habitat.

### 3. Confidence is not a convenient number

The provider adapter currently requires confidence >= 0.80. This is a software acceptance threshold, not a statistically calibrated probability.

Do not populate every record with 0.80 or copy the WorldCover global overall accuracy into every tile. A future confidence method must be defined per dimension and class, based on the source's validation material, valid-pixel coverage, class composition, source uncertainty and independent corroboration where available. If no defensible calibration exists, the tile/dimension remains unresolved and the provider contract must be revised deliberately rather than bypassed.

### 4. Habitat-specific evidence gates

- Wetland, riparian, floodplain, wadi and vernal-pool labels require hydrology evidence appropriate to the claim. WorldCover class 90 alone is insufficient to identify floodplain dynamics.
- White-sand, limestone, saline, dune, rock, fynbos/renosterveld/strandveld, succulent-Karoo and kwongan claims require substrate or geological evidence. Soil texture alone cannot establish bedrock or landform identity.
- Montane, subalpine, coastal-mountain and Andean transition claims require elevation evidence. The source must state whether elevation is DSM or DTM.
- A source with a coarser native resolution than the runtime tile is not upsampled into false precision. Record native resolution and the aggregation method.

### 5. Boundaries, no-data and time

- Summarize source pixels by area-weighted overlap with each 500 m tile in an equal-area or geodesically correct method. Do not average longitude/latitude pixel areas as if they were constant globally.
- Preserve class fractions and source coverage separately. Low coverage, high nodata, or materially conflicting sources produce unresolved output.
- A tile may be split into sub-tile records only through a future explicit schema revision. Until then, mixed tiles must not be assigned a single specific habitat merely to fill the schema.
- Each source record includes dataset name, exact release/version, acquisition/reference year where available, stable tile/feature identifier, native resolution, license, attribution, and a cryptographic digest of the downloaded source artifact.
- Source vintages are not assumed contemporaneous. A 2021 land-cover layer and older static terrain/hydrography can support a static baseline, but the dataset manifest must expose the dates and flag stale or incompatible evidence.
- HydroSHEDS product and license must be selected explicitly; do not treat the whole family as one license.
- SoilGrids REST API is not a production dependency while ISRIC reports it paused. Use a documented bulk/OGC route and pin exact files and hashes.

## Proposed preprocessing stages

1. **Acquire and pin** source files for a declared geographic build extent. Save URL, retrieval date, release, license text/reference, attribution, byte size and SHA-256 in a source manifest.
2. **Validate source metadata**: CRS, nodata, dimensions, pixel size, bounds, data type, class legend and version. Reject unrecognized metadata; do not guess.
3. **Build per-source tile summaries** on the exact game tile grid. Preserve fractions, valid coverage, nodata, uncertainty and source feature IDs. Do not fuse classes yet.
4. **Apply explicit profile rules** in a separately versioned mapping table. Every rule names its input dimensions, thresholds, excluded cases, applicable ECO_ID constraints and review status.
5. **Generate evidence records** for each accepted dimension. Evidence must bind the exact emitted value to source IDs and the aggregation/rule version.
6. **Quarantine ambiguous tiles**: missing mandatory dimension, mixed incompatible classes, insufficient source coverage, boundary conflicts or unsupported profile/habitat combinations become unresolved.
7. **Emit schema-v2 shards** with deterministic ordering, stable dataset/provider version, tile size, exact RESOLVE source fingerprint, per-tile/per-ecoregion records, source manifest digest and shard digest. The Lua loader must verify the manifest and hashes before constructing the dataset reader.
8. **Audit without activating**: report coverage, unresolved reasons, per-class distribution, source-age gaps, evidence completeness and profile/habitat crosswalk counts. No generator integration follows automatically from a successful build.

## First implementation slice

The first practical data slice should be a small, explicitly bounded pilot region chosen from a registry profile with an existing ECO_ID constraint, not a global dataset download. It should produce source summaries only, with no community/habitat labels until a reviewable crosswalk exists. Before raster aggregation, the implementation must locate and document the authoritative transform from generator tile indices (i, j) and tileSizeM to geographic tile bounds/footprints. The runtime adapter deliberately accepts tile indices and longitude/latitude separately; it does not define their relationship. Do not assume a Web Mercator, equirectangular or local tangent-plane mapping without confirming the generator's actual projection and origin. The pilot should demonstrate:

- deterministic 500 m tile indexing;
- WorldCover class fractions and valid coverage;
- Copernicus GLO-30 elevation summaries with DSM semantics;
- one selected HydroSHEDS product with its own license record;
- SoilGrids only where its bulk/OGC access is stable and relevant;
- unresolved output for every unsupported habitat dimension.

This pilot is a data-pipeline proof, not an ecological palette approval and not permission to change runtime vegetation.

## Explicit non-goals

- No inference from climate, ECO_ID, latitude, longitude, city names or neighboring tiles.
- No species-level native-range claims from land-cover rasters.
- No assumption that tree cover equals forest, shrubland equals scrub community, or wetland equals floodplain.
- No automatic conversion of candidate registry profiles into approved palettes.
- No runtime activation or changes to existing diagnostic vegetation behavior.


## Confirmed game-tile georeferencing (2026-12-17)

The previous open prerequisite to identify the native tile-to-WGS84 transform is now resolved by source inspection. See [PHASE7_GAME_TILE_GEOREFERENCING.md](PHASE7_GAME_TILE_GEOREFERENCING.md).

- Native game tiles are 500 m region-local projected rectangles: x0=i*500, y0=j*500, x1=(i+1)*500, y1=(j+1)*500.
- Current schema-v2 region manifests carry frame.crs and frame.origin. The frame is UTM projected metres minus the region-specific origin; local tile coordinates are translated back by adding origin, then transformed to EPSG:4326.
- native.lua delegates the current frame path to coordinates.lua. earthng/build_country.py writes the frame from fast_sources.Frame.spec(); fast_sources.Frame.geographic() is the authoring-side equivalent.
- Legacy manifests without frame use the runtime's eight-value geo affine. It is an approximation and must not be presented as an exact CRS.
- Added earthng/vegetation_tile_grid.py to export explicit tile footprints as densified WGS84 GeoJSON, and earthng/test_vegetation_tile_grid.py with contract tests. Tests were authored but not run under the active policy.
- This exporter does not enumerate unknown tiles, fetch/aggregate source rasters, classify habitat or alter runtime generation.
- The next source aggregation can now operate on actual country-region footprints, but must preserve mixed ecoregion intersections rather than assigning one ECO_ID from a tile centre.


### Existing WorldCover authoring implementation

The repository already includes earthng/landcover.py and earthng/nature.py. The optional authoring path reads local ESA WorldCover GeoTIFFs, records file checksums and source metadata, and warps nearest-neighbour classes to a 25 m region-aligned grid for the existing 1 km source-cell area fallback. It does not produce 500 m tile class fractions, nodata/valid-coverage statistics or reviewed habitat evidence. The new tile-footprint exporter therefore solves georeferencing only; the missing source-summary product remains separate. See [PHASE7_GAME_TILE_GEOREFERENCING.md](PHASE7_GAME_TILE_GEOREFERENCING.md).


## Per-intersection Copernicus DEM GLO-30 elevation summaries

Added `earthng/build_copernicus_dem_resolve_zonal.py` to summarize local Copernicus DEM GeoTIFFs inside each tile/RESOLVE intersection. It consumes the region manifest and geometry-bearing RESOLVE tile join:

```powershell
py -3 earthng/build_copernicus_dem_resolve_zonal.py path\to\region\region.json `
  --resolve-join out\vegetation\resolve-tile-join.json `
  --dem data\Copernicus_DSM_COG_10_N50_00_E010_00_DEM.tif `
  --output out\vegetation\resolve-dem-zonal.json
```

The builder uses a region-aligned nominal 30 m UTM grid, bilinear reprojection, and pixel-centre inclusion within both the 500 m game tile and the clipped RESOLVE polygon. Per intersection it reports sampled-centre count, valid elevation sample count, valid coverage, min/max/mean/median and p10/p90, plus source-file contributions and SHA-256 provenance. The edge grid is explicitly clipped by the native tile polygon so the final partial grid cell cannot leak into a neighbouring tile.

**Vertical semantics remain DSM.** The artifact identifies Copernicus GLO-30 as a surface model that may include vegetation, buildings and infrastructure. These statistics are not bare-earth terrain, slope, drainage, habitat labels or calibrated confidence. They are source evidence only. Percentiles are sample statistics on the 30 m grid, not exact area-weighted polygon percentiles. Small intersections may contain no sample centres and remain unresolved.

Input region frame and RESOLVE join identity are checked; intersection polygon validity and area are checked; source raster and join hashes are rechecked after processing. Multiple DEM files use deterministic first-valid-source precedence in ascending case-folded filename order. No source rasters are downloaded.

Contract tests are authored in `earthng/test_copernicus_dem_resolve_zonal.py`; they have not been run under the active no-test-run policy.
