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
