# Phase 7 — authoritative game-tile georeferencing

## Status

The native EarthNG tile-to-geography transform has been traced in the active branch. This removes the previously open assumption about how game tile indices map to WGS84. It does **not** create habitat classifications, download source rasters, or enable vegetation selection.

## Runtime coordinate contract

The native runtime uses a region-local projected metre grid:

- native.lua validates tileSize == 500.
- For a game tile (i, j), its local rectangle is exactly:
  - x0 = i * tileSize
  - y0 = j * tileSize
  - x1 = (i + 1) * tileSize
  - y1 = (j + 1) * tileSize
- The same rule is used by native.lua for coverage, tile ownership and tile lookup, and by generator.lua when it builds rect from (i, j, options.tileSize).
- Tile indices are therefore **not** global longitude/latitude bins and are not Web Mercator XYZ indices.

### Current schema-v2 region manifests

earthng/build_country.py writes frame = {crs, origin} from the source index's Frame.spec().

earthng/fast_sources.py defines the frame as UTM projected metres minus a region-specific whole-metre origin:

- CRS is a UTM EPSG code selected for the region's landing.
- origin = [cx, cy] is the projected UTM origin in metres.
- Local game coordinates (x, y) map to projected coordinates (x + cx, y + cy).
- Transform those projected coordinates from the manifest CRS to EPSG:4326 using always-XY axis order to obtain (longitude, latitude).

At runtime, native.lua constructs coordinates.frame(d.frame) and geographic(r, x, y) delegates to coordinates.lua's inverse UTM transform. The authoring-side equivalent is fast_sources.Frame.geographic().

### Legacy manifests

For a manifest without frame, native.lua uses the eight-number geo affine:

[ x0, y0, lon0, lat0, dLonDx, dLonDy, dLatDx, dLatDy ]

The runtime computes longitude and latitude as an affine function of local x/y offsets from (x0, y0). This is a first-order approximation, not an exact projection. The new exporter preserves this behavior for legacy inputs, but reports the frame as legacy-affine; new source aggregation should prefer schema-v2 UTM frames and must not silently treat the affine as an exact CRS.

## Implemented offline footprint exporter

earthng/vegetation_tile_grid.py:

- Reads one region manifest directly.
- Uses the manifest's UTM EPSG code and origin when present, matching the runtime's local-to-WGS84 transform.
- Uses the runtime-compatible geo affine only for legacy manifests without frame.
- Requires the current native 500 m tile size.
- Accepts explicit integer game-tile indices; it does not invent a tile enumeration from geographic coverage.
- Densifies all four tile edges (25 m default) before transforming to WGS84, so downstream raster/polygon aggregation is not limited to four transformed corners.
- Emits a GeoJSON FeatureCollection with region, tile indices, frame, origin and edge-step provenance.
- Does not download data, assign ECO_ID, classify habitat, or change any game/runtime module.

Example:

```powershell
py -3 earthng/vegetation_tile_grid.py path\to\region\manifest.json `
  --tile 12,-8 --tile 13,-8 --edge-step-m 25 `
  --output out\vegetation-tile-footprints.geojson
```

The input is the **region** manifest inside the country pack, not the top-level country manifest. Only pass tile indices that are known to be present in that region's source grid.

## Next preprocessing contract

The next source-summary builder should:

1. Consume these exact WGS84 footprints, or perform the same transform internally from the region manifest.
2. Intersect source rasters in their native CRS/resolution; do not reproject them to a fictional 500 m raster.
3. Record per-tile class fractions, valid-data coverage, nodata coverage, source release/version, native resolution, source IDs, license/attribution and source checksums.
4. Preserve tile and RESOLVE feature identity separately. A game tile may intersect more than one ecoregion; it must not be assigned one ECO_ID merely from its centre.
5. Keep all ecological community/habitat labels unresolved until a reviewed crosswalk exists. WorldCover classes, DEM elevation and broad hydrography are source observations, not plant-community labels.
6. Refuse ambiguous or incomplete footprints rather than falling back to a neighboring tile, country, city or climate-derived guess.

## Verification status and limitations

- Source review confirms the transform in native.lua, coordinates.lua, generator.lua, build_country.py and fast_sources.py.
- Contract tests were authored in earthng/test_vegetation_tile_grid.py, but were not executed under the active no-test-run policy.
- No source raster was downloaded or aggregated.
- No RESOLVE spatial query was run from these footprints.
- No production context shard, Lua runtime integration, spawn rule, asset assignment or BeamNG behavior changed.


## Existing WorldCover authoring path

A follow-up source inspection found that the repository already has an optional WorldCover authoring reader in earthng/landcover.py:

- It opens local ESA WorldCover GeoTIFFs, records file SHA-256, CRS, bounds, pixel size and attribution.
- It uses the same country Frame object to warp source classes with nearest-neighbour sampling onto a bounded 25 m region-aligned grid for each 1 km source cell.
- earthng/nature.py maps selected WorldCover codes to broad ordinary area kinds. OSM footprints take precedence; built-up/unknown classes do not become natural cover.
- This is a geometry fallback for the existing country compiler, not a 500 m tile statistics product. It does not emit per-class tile fractions, valid/nodata coverage metrics or habitat/community labels.

The next implementation should reuse its pinned source/provenance conventions where appropriate, but must not mistake the existing 25 m area export for the missing evidence-summary dataset or reinterpret its broad area kinds as ecological communities.
