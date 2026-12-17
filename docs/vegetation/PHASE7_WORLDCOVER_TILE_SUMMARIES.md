# Phase 7 — WorldCover game-tile source summaries

## Purpose and boundary

`earthng/build_worldcover_tile_summaries.py` creates an offline, source-only ESA WorldCover 2021 v200 summary for explicitly supplied EarthNG game tiles. It is an evidence input, not a habitat classifier or a vegetation selector.

It deliberately refuses legacy affine region manifests. The raster aggregation requires a projected schema-v2 UTM frame so the target sample grid is unambiguous.

## Inputs

- A region-level `region.json` from the country pack, containing `id`, `tileSize: 500`, and `frame: {crs, origin}`.
- One or more locally available ESA WorldCover 2021 v200 single-band uint8 GeoTIFFs.
- Explicit known game tile indices. The tool does not guess which tiles exist from a geographic bounding box.

The authoring environment uses `requirements-nature.txt`, which includes Rasterio and the fast authoring dependencies.

## Example

```powershell
py -3 earthng/build_worldcover_tile_summaries.py path\to\region\region.json `
  --worldcover data\WorldCover_2021_v200.tif `
  --tile 12,-8 --tile 13,-8 `
  --output out\vegetation\worldcover-tile-summaries.json
```

Repeat `--worldcover` for adjacent COG/GeoTIFF source tiles and repeat `--tile` for each game tile to summarize.

## Sampling and mosaic rules

- Samples the native 500 m game tile on a 10 m target grid in the region's UTM CRS: 50 x 50 samples per tile.
- Source pixels are reprojected to this bounded target grid with nearest-neighbour sampling. No bilinear interpolation is used on categorical class codes.
- Source rasters are processed in ascending case-folded filename order; source filenames must be unique. The first recognized WorldCover class wins at overlaps; this is recorded as the mosaic policy and per-source assigned-pixel counts are retained.
- Recognized WorldCover codes are 10, 20, 30, 40, 50, 60, 70, 80, 90, 95 and 100.
- Per-class output includes both fraction of the full tile sample grid and fraction of recognized/valid samples.
- Coverage not represented by a recognized class remains uncovered/NoData; unrecognized nonzero values are counted separately.
- Source files are SHA-256 hashed and their CRS, bounds, pixel size, dimensions, dtype and NoData metadata are included in output.

The output preserves class observations and coverage. It does not convert tree cover into forest community, grassland into natural grassland, water into floodplain, or any other ecological shortcut. No climate, ECO_ID, city, location or neighboring-tile inference is used.

## Output and downstream use

The output is a deterministic JSON document with:

- provider and schema version;
- region ID, projected CRS, origin and tile size;
- exact source release, license, attribution, source checksums and raster metadata;
- per-tile class pixel counts and fractions;
- valid and uncovered/NoData coverage;
- source contribution counts.

This summary is not the final Phase 7 context dataset schema v2. It contains no RESOLVE feature identity, habitat evidence, community labels, ecological crosswalk, confidence score or species palette. A later reviewed join must attach source observations to every intersecting RESOLVE feature without collapsing a tile to its centre ECO_ID.

## Verification status

Contract tests are authored in `earthng/test_worldcover_tile_summaries.py`, but were not executed under the active no-test-run policy. No WorldCover files were downloaded, no production summaries were generated, and no game/runtime generation code was changed.


## RESOLVE spatial join for explicit game tiles

Before any tile is allowed to inherit a regional context, \`earthng/build_vegetation_resolve_tile_join.py\` joins the exported game-tile footprints to the original RESOLVE 2017 GeoJSON by positive-area polygon intersection in the region's projected UTM CRS. The join retains every intersecting terrestrial feature, its original zero-based source FeatureCollection index, ECO_ID, and the intersection area/fraction for each tile. It does not choose a single region by centroid, largest overlap, nearest polygon, or neighbouring tile.

Example (after exporting explicit tile footprints):

```powershell
py -3 earthng/vegetation_tile_grid.py path\to\region\region.json --tile 12,-8 --tile 13,-8 --output out\vegetation\tiles.geojson
py -3 earthng/build_vegetation_resolve_tile_join.py path\to\region\region.json --tiles out\vegetation\tiles.geojson --resolve data\RESOLVE_Ecoregions_2017.geojson --output out\vegetation\resolve-tile-join.json
```

The builder checks that the tile GeoJSON matches the region ID, projected CRS, origin and 500 m tile size. It uses a spatial index over the explicit tile polygons, rejects invalid or antimeridian-crossing RESOLVE geometries without repairing them, records source SHA-256 digests, and checks that inputs did not change during the build. Boundary-only touches have zero area and are not treated as habitat coverage. Summed fractions are deliberately not clamped to 1: overlapping source ecoregion polygons remain visible as an overlap signal.

This is still geographic linkage, not ecological classification. ECO_ID/BIOME_NAME do not become plant communities, and no vegetation dataset or runtime selector is produced. Contract tests are authored in `earthng/test_vegetation_resolve_tile_join.py`; they have not been run under the active no-test-run policy.

## Intermediate evidence bundle

Once both source-only artifacts exist, `earthng/build_vegetation_tile_evidence_bundle.py` packages them into one per-tile evidence document:

```powershell
py -3 earthng/build_vegetation_tile_evidence_bundle.py `
  --worldcover-summary out\vegetation\worldcover-tile-summaries.json `
  --resolve-join out\vegetation\resolve-tile-join.json `
  --output out\vegetation\tile-evidence-bundle.json
```

The packager requires exact region ID, CRS, origin and tile-size agreement, identical explicit tile-index sets, supported provider/schema IDs, valid coverage fractions, valid RESOLVE source fingerprint, and internally consistent intersection areas/fractions. It rejects duplicate tile keys and captures SHA-256 fingerprints of both input artifacts, checking that inputs remain unchanged during packaging.

**Critical spatial limitation:** WorldCover class fractions remain whole-tile observations. They are stored beside the tile's RESOLVE intersection list, never copied or apportioned into each ECO_ID record. A tile crossing two ecoregions does not tell us which side contains the tree cover. That requires a separate raster zonal-statistics stage clipped to each actual tile/RESOLVE intersection geometry. Until that exists, the bundle assigns no habitat, community, land-use, confidence or species palette and is not consumable as the runtime schema-v2 habitat shard.

Contract tests are authored in `earthng/test_vegetation_tile_evidence_bundle.py`; they have not been run under the active no-test-run policy.


## Per-intersection WorldCover zonal statistics

The RESOLVE tile join now retains each clipped intersection polygon in the region's UTM CRS. This is required input for `earthng/build_vegetation_resolve_zonal_stats.py`, which samples the local WorldCover GeoTIFF mosaic separately inside every tile/RESOLVE intersection:

```powershell
py -3 earthng/build_vegetation_resolve_zonal_stats.py path\to\region\region.json `
  --resolve-join out\vegetation\resolve-tile-join.json `
  --worldcover data\WorldCover_2021_v200.tif `
  --output out\vegetation\resolve-worldcover-zonal.json
```

The sampler uses the same 10 m, region-aligned UTM grid and deterministic first-valid-source mosaic precedence as the whole-tile WorldCover aggregator. A pixel contributes only when its centre lies inside the clipped intersection polygon (`all_touched=False`). Per-intersection output includes sample count, recognized coverage, class pixel counts/fractions, unrecognized nonzero pixels, source contributions, ECO_ID and original RESOLVE feature index.

The builder verifies region ID/CRS/origin/tile size, UTM intersection CRS, polygon validity and agreement between serialized geometry area and recorded intersection area. It records source fingerprints and checks that raster/join inputs remain unchanged during processing. It does not repair invalid polygons, distribute tile-wide fractions, infer habitat/community labels, or create a runtime shard.

Sampling fractions are fractions of pixel centres, not exact continuous polygon-area fractions. Small/sliver intersections may contain zero sample centres; those records remain present with zero sampled coverage rather than borrowing pixels from outside the polygon. This is a measurement-resolution limitation, not a reason to fabricate values.

Contract tests are authored in `earthng/test_vegetation_resolve_zonal_stats.py`; they have not been run under the active no-test-run policy.
