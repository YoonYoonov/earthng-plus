# Phase 4 climate block sampler

## Purpose

`earthng/vegetation_geo_audit.py` is a standalone, offline audit utility. It reads the exact `EKG1` binary blocks produced by `earthng/build_climate.py` and reproduces the climate sampling functions in `biome.lua`:

- geographic block selection and pixel indexing;
- deterministic `dithered()` noise (same seeds, interpolation, jitter and modulus);
- `regional()` ring sampling and class tie-breaking;
- the `GROUP` mapping and the `west`, Pacific Northwest, Australia, palm and arid flags in `placeOf()`.

It does not import, patch or execute game Lua code. It does not modify generator, flora, biome or runtime files.

## Obtain the same climate blocks as the game

The project builder downloads Figshare file `61012822`, the corrected January 2026 v2 archive for Beck et al. (2023), extracts the `1991_2020/koppen_geiger_0p00833333.tif` source and builds one-minute EKG1 blocks.

From the repository root:

```powershell
py -3 earthng/build_climate.py
```

The generated files are written to `out/climate/1/`. The builder needs its existing Python dependencies (including NumPy and Rasterio) and network access for the first source download. The source archive is approximately 125 MB.

## Run the coordinate matrix

From the repository root:

```powershell
py -3 earthng/vegetation_geo_audit.py --climate-dir out/climate/1 --format csv --output out/vegetation-climate-matrix.csv
```

The default run samples the 12 Phase 4 test locations on a 5x5 neighbourhood at 1 km spacing (300 rows). JSON is also available:

```powershell
py -3 earthng/vegetation_geo_audit.py --climate-dir out/climate/1 --format json --output out/vegetation-climate-matrix.json
```

To sample only the centre point for each location, use `--radius 0`. Change neighbourhood spacing with `--spacing-km`.

Each row includes base class, dithered class, ocean-fallback raw class, regional class and symbol, climate group, and the geographic/palm flags. A missing or malformed EKG1 block reads as class 0, matching the runtime's unavailable/ocean result; the output summary reports how many base samples are zero.

## Important limits

- This utility samples the exact generated EKG1 blocks, but the generated blocks were not available in the assistant's execution environment. No coordinate output is claimed yet.
- It evaluates `biome.lua` at the supplied geographic coordinate. It does not reproduce the generator's separate 100 m world-bin cache-centre choice, map affine transform, or tile-specific sampling context.
- It does not evaluate `flora.worldZone()`'s optional Flora Pack model-availability threshold, the actual tree/shrub candidate list, OSM tags, elevation/habitat rules, or the final model spawn.
- The 5x5 neighbourhood is a climate-boundary sensitivity screen, not an ecological or visual suitability test.
- The class-symbol order and group mapping are copied from the current `biome.lua` and should be reviewed whenever that source changes.

## Tests

```powershell
py -3 -m unittest discover -s earthng -p "test_vegetation_geo_audit.py"
```

The unit tests use a synthetic uniform EKG1 block to test the binary reader, deterministic dither, regional filtering, climate grouping, flags and missing-block handling. They do not validate the real global raster.


## Independent geography: RESOLVE ecoregion lookup

The companion utility `earthng/vegetation_ecoregion_audit.py` queries the public RESOLVE 2017 ArcGIS FeatureServer (layer 0) for the 12 Phase 4 coordinate centres. It requests `ECO_ID`, `ECO_NAME`, `BIOME_NAME`, `REALM` and `LICENSE`, returning all intersecting polygons so shared-boundary cases are not silently discarded.

Run from the repository root with network access:

```powershell
py -3 earthng/vegetation_ecoregion_audit.py --format csv --output out/vegetation-ecoregions.csv
```

JSON output is also supported. The endpoint and layer schema are documented by Esri; the RESOLVE 2017 dataset represents 846 terrestrial ecoregions and is licensed CC BY 4.0. This utility is read-only and does not change runtime code. No point-in-polygon results are claimed until it is run against the live service.

The client retries HTTP 429 and ArcGIS JSON error code 429, honoring numeric `Retry-After` or using exponential waits starting at 65 seconds (5 retries by default). It checkpoints the output after every successful coordinate. To continue from an existing CSV or JSON without repeating completed sites, add `--resume`:

```powershell
py -3 earthng/vegetation_ecoregion_audit.py --format csv --output out/vegetation-ecoregions.csv --resume
```

The CSV `matches` column contains JSON so it can be parsed safely when resuming. A service-wide quota can still delay completion; retries are bounded and a later `--resume` continues from the last checkpoint.

Source: https://services.arcgis.com/P3ePLMYs2RVChkJx/ArcGIS/rest/services/Resolve_Ecoregions/FeatureServer/0
