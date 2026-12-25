# Mapterhorn Regional Elevation — Integration Design

Status: regional acquisition, recursive sampling, global DSM filtering and conservative overlap alignment implemented; runtime and visual validation pending.

## What BeamNG.Earth actually uses

The current BeamNG.Earth implementation separates the global surface from regional high-resolution archives:

- Global Mapterhorn coverage is supplied at z0–z12 by 512 px WebP tiles.
- Regional elevation archives are PMTiles v3 files, one archive per Web-Mercator z6 tile with LiDAR coverage.
- The release's `download_urls.json` identifies each archive by name, byte size, MD5 and maximum zoom. Current upstream code expects zooms 13 through each archive's `max_zoom`.
- The same archives are mirrored at Source Cooperative and download.mapterhorn.com.
- Upstream prefers checksum/ETag-bound archive copies and HTTP Range reads. The tile endpoint is only a fallback; do not build a high-volume downloader that blindly requests every deep tile from it.
- PMTiles stores tiles in Hilbert order behind a root directory and leaf directories. A tile lookup is not a simple byte offset; the header, directory varints, leaf pointers and range boundaries must be parsed correctly.

Reference implementation files (read-only research):
- `server/dem.py`: release pinning, global/deep tile selection, coverage map, source fallback and cache identity.
- `server/mtarchive.py`: release archive metadata, bindings, PMTiles directory lookups, integrity-bound mirrors and range reads.
- `server/mtrelease.py`: release pin and coverage-list URL.
- `native/earthfast/src/pmtiles.rs`: PMTiles v3 header/directory parser, Hilbert tile IDs and range planning.
- `server/dsmground.py`: DSM-to-ground filtering.
- `server/hrdem.py`: separate NRCan HRDEM COG integration.

## Critical EarthNG constraint discovered

EarthNG's current terrain sampler is not a general zoom pyramid:

- `fast_sources.dem_zoom()` returns only z12 or z13.
- `fast_sources.Terrain` reads 256 px Terrarium tiles at the selected zoom; its only fallback is z13 -> bilinear z12.
- `source_identity()` fingerprints z12 tiles and their four z13 children.
- `build_country.py` uses `GRID=25` and `GRID_FINE=10` metres; the fine grid is selected only when a z13 tile exists.

Therefore downloading z15/z16 LiDAR files alone would not improve the final map. The current pipeline cannot sample those zooms, and its exported fine grid is still 10 m. Claiming that deeper archives are integrated before changing these constraints would be misleading.

## Recommended integration strategy

### Stage A — safe regional source acquisition
1. Pin a Mapterhorn release and persist its `download_urls.json` with the build cache.
2. Parse and validate the z6 coverage index, archive names, MD5, size and max zoom.
3. Read PMTiles v3 through HTTP Range requests against a mirror whose ETag is bound to the release. Reject unbound or changed mirrors; fall back rather than accepting unverifiable bytes.
4. Cache raw archive metadata, leaf directories and individual decoded source tiles under a release/MD5-specific cache namespace.
5. Keep the game ZIP independent of all remote archives.

### Stage B — extend EarthNG's offline sampler
1. Generalize `fast_sources.Terrain` to sample a selected source zoom and parent fallback, while keeping deterministic tile-edge sampling.
2. Extend `source_identity()` so every source tile/coverage/release/algorithm version affecting the sample invalidates the dependent index.
3. Select the deepest reliable source available under each region, not one zoom globally for an entire country.
4. Resample/aggregate high-resolution source data into the map's chosen output grid. Do not pretend that upsampling a 10 m grid creates 1 m terrain.
5. Keep a global Mapterhorn z12 fallback for gaps and regions without LiDAR.

### Stage C — increase output detail where worthwhile
1. Add an adaptive terrain grid resolution (current 25 m / 10 m).
2. Decide whether regional LiDAR should produce 2 m, 5 m or 10 m output based on actual source coverage and map-pack/runtime cost.
3. Extend the pack manifest to record per-region resolution and source provenance.
4. Ensure roads and other infrastructure are solved against the exact same final terrain mosaic.

## DSM / DTM processing

Mapterhorn's global z12 layer is a surface model in some regions. BeamNG.Earth applies a context-aware morphological ground filter to remove narrow buildings and tree stands while preserving hills and mountains. Regional LiDAR products can be bare-earth DTM and should not receive that filter blindly.

EarthNG should apply source-specific processing:
- DSM: ground filtering with neighbouring tile context and explicit no-data handling.
- DTM: preserve measured ground; only perform seam/noise correction justified by source metadata.
- Source transitions: blend with a controlled feather and vertical-datum reconciliation, never average incompatible datums without conversion.

The upstream `dsmground.py` parameters are a research reference, not approved defaults for EarthNG's 10 m output. They require adaptation and visual review before production use.

## Offline contract

All regional archive downloads, metadata, range-read caches and intermediate rasters belong to the generator's persistent cache. The final ZIP contains only the generated terrain grids and other runtime assets. The game must never read PMTiles or contact a remote source.

## Current implementation boundary

The existing `mapterhorn_dem.py` currently consumes the global z12/512 tile endpoint, splits its samples into EarthNG's z13/256 tiles, and falls back to AWS Terrarium when Mapterhorn has no tile. It does not yet read PMTiles, use a regional coverage index, apply DSM filtering, or raise the output grid above 10 m.

## Implemented downstream foundation

EarthNG's `fast_sources.Terrain` now supports recursive z12–z16 tile sampling with parent fallback, and source-index identity tracks cached tiles through z16. `dem_zoom()` selects the deepest zoom found in the selected region. The existing native sampler is deliberately limited to z12/z13; z14+ currently uses the Python path. Map-pack terrain sampling selects a 5 m output grid for z14+ data.

This does not fetch or create regional tiles yet. It makes the downstream pipeline capable of consuming normalized 256 px Terrarium PNGs at z14–z16 once a release-bound PMTiles reader and normalizer are implemented.

## Implemented: release coverage metadata

`earthng/mapterhorn_coverage.py` now reads the pinned `0.0.13` `download_urls.json` catalogue, validates archive names and metadata, caches the last known-good list, and resolves z6 archive coverage / maximum zoom. The builder reports the number of regional archives intersecting the selected map and the deepest listed zoom.

This is a discovery step only. It does not fetch PMTiles bytes, and the sampler continues to use the global/local tiles currently present in its cache. A release-bound PMTiles range reader remains required before regional archive data can be consumed.

## Implemented: PMTiles v3 range-reader foundation

`earthng/mapterhorn_pmtiles.py` now parses the PMTiles v3 header and directory format and retrieves one raster tile by its Web-Mercator z/x/y coordinate. It supports gzip and uncompressed internal directories, Hilbert tile IDs, run-length entries, and leaf directories. Header/root and leaf byte ranges are cached separately; the archive itself is never downloaded wholesale.

The HTTP reader is release-pinned: a caller must provide strong per-mirror ETags, requests use `If-Match`, and the reader validates HTTP 206, ETag, exact Content-Range, and total archive size. `mapterhorn_coverage.py` validates the optional format-1 binding document and maps each archive to its host-specific ETags. Configure `EARTHNG_MAPTERHORN_BINDINGS` with a trusted binding JSON file or HTTPS endpoint. Without one, the implementation tries the quoted archive MD5 as ETag; only a single-part object whose ETag is its full MD5 will pass.

Unsupported internal compression is rejected. This is intentionally a fail-closed parser foundation: no archive tile is yet wired into the map build's terrain audit/fetch pipeline, and no z14–z16 tile cache population is claimed.

## Implemented: regional tile acquisition and sampler normalization

The PMTiles reader now follows the PMTiles v3 compression enum used by Mapterhorn: internal compression 1 = none, 2 = gzip; tile compression 1 = none; tile type 4 = WebP. The first 16 KiB range contains the header but does not have to contain the entire root directory; a second bounded range is requested when necessary.

The build uses the published archive binding catalogue at `https://tiles.tgforever.net/dem/mapterhorn/archives.json` by default (override with `EARTHNG_MAPTERHORN_BINDINGS`). Per-mirror strong ETags are tied to the exact archive name, MD5 and size. If the binding cannot be obtained or a mirror rejects `If-Match`, the regional source is skipped and the already acquired global Mapterhorn z12 source remains available.

`earthng/mapterhorn_regional.py` currently plans source zooms z13–z14 under the OSM footprint plus a one-source-tile halo. Each regional archive tile is a 512×512 WebP image. It is split without resampling into four 256×256 Terrarium PNGs at EarthNG zoom z+1 (z14–z15). These normalized tiles land in the existing `terrain/<zoom>/<x>/<y>.png` cache and are consumed by the existing recursive sampler. A release-scoped raw cache and archive-MD5 provenance sidecar prevent stale normalized tiles from surviving a source revision.

The current cap at source z14 is deliberate: it gives roughly 3 m source pixels at mid-latitudes and keeps the first offline build bounded. Source z15/z16 are reserved for a future selective near-road/near-landing detail pass; fetching them uniformly across a country-sized map would be excessive.

Regional acquisition runs after the global z12 pass and is best-effort. Missing archive tiles and unavailable archives are cached as misses, so the global terrain remains the fallback. No runtime network access is introduced.

## Higher-detail regional acquisition: source z15/z16

The regional builder now reads Mapterhorn's 512×512 Terrarium WebP tiles through source z15, splitting them losslessly into EarthNG's 256×256 z16 sampler tiles. Source z16 is enabled only when the map footprint intersects no more than 4,096 archive-covered z16 tiles; this bounds the deepest acquisition pass without suppressing a small LiDAR-covered area inside a larger map. Source z16 tiles become EarthNG z17 tiles.

The recursive Python sampler and source identity fingerprint now include z17. Native sampling remains restricted to z12/z13. Cells whose own footprint intersects z16/z17 sampler data are exported at 2.5 m; cells without deep coverage remain at 5 m for z14/z15. This is a quality/performance compromise, not a claim that the final mesh preserves every sub-metre source feature. The original WebP is retained in the external build cache, and the 512→4×256 conversion does not resample pixels.

BeamNG.Earth's current near-terrain path can use Mapterhorn source z16 (512 px) and a roughly 2 m terrain lattice. EarthNG Plus is approaching that input detail in bounded areas, but does not yet have equivalent dynamic near/far terrain LOD or an unbounded z16 pass.


## DSM ground filtering policy

BeamNG.Earth's current ground-removal pass is not a generic blur. It uses a morphological opening over a roughly 400 m window, slope-aware thresholds, local-relief protection, a maximum cut and a neighbouring-tile halo. The upstream implementation applies it only where its separate class12 map identifies global z12 surface-model (DSM) tiles. Other classes and known bare-earth sources receive different handling; the regional archive list itself does not establish that every archive is a DTM. Source classification and hole handling are part of the decision.

EarthNG Plus must not run this filter indiscriminately over all Mapterhorn PNGs. The same operation on a bare-earth DTM could erase real narrow landforms; on mixed coastal/no-data tiles it could create false slopes; independently filtering each tile could create visible seams. Before implementation, the acquisition pipeline needs an explicit per-tile source class (DSM, DTM, unknown), a land/valid-data mask, neighbour context across tile boundaries, and a provenance/version key for the derived ground surface. Keep raw WebP and unfiltered normalized samples so the derived surface can always be regenerated.

The safe first target is known global Mapterhorn DSM coverage only. Unknown source classification must retain raw elevations rather than guess. Regional LiDAR/DTM remains unfiltered unless its metadata explicitly says otherwise.


## PMTiles cache concurrency and memory bounds

The archive reader's shared header, root-directory and leaf-directory cache files are now published through unique same-directory temporary files and atomic replacement. A PID-only temporary filename is not unique across threads in one process, and the regional builder has multiple workers that may request the same archive concurrently. The parsed-directory LRU is bounded to 16 entries (at most 256 MiB of compressed-directory input at the configured 16 MiB per-directory cap, plus parsed Python-object overhead). All range reads retain release-bound `If-Match`, strong ETag and exact `Content-Range` validation.


## Bounded regional acquisition planning

Regional tile planning now intersects the map's OSM coverage cells with the z6 archive catalogue before expanding to z13–z16 tile coordinates. This avoids materializing large sets of tiles that are guaranteed to have no archive. Candidate ceilings are z13: 65,536; z14: 32,768; z15: 16,384; z16: 4,096. A pass that exceeds its ceiling is skipped as a whole; the global z12 fallback and other bounded zoom passes remain available. The one-source-tile interpolation halo may cross a z6 archive edge only when the neighbouring archive is listed and supports that zoom.

## Source classification evidence and limitation

The release `download_urls.json` entries contain archive name, MD5, size and maximum zoom. They do not declare whether the regional elevation samples are DSM or bare-earth DTM. BeamNG.Earth's current global z12 ground-filter decision uses a separate pinned class12 map; the archive list is not that classification map. Consequently, the current EarthNG acquisition code cannot infer DSM/DTM semantics from the archive catalogue and must leave regional source class as unknown. Do not apply a DSM ground filter to these regional tiles until authoritative per-source metadata or a validated classification layer is available. The global z12 layer likewise needs its class map integrated before claiming source-aware filtering parity with upstream.


The first bounded-planner source review also caught and corrected a missing local archive lookup in the audit loop before the change was considered complete. The loop now re-resolves the exact z6 archive entry for each planned coordinate before comparing its MD5 provenance or scheduling a fetch.


## Regional catalogue failure isolation

The global Mapterhorn z12 tile endpoint is independent of the regional PMTiles release catalogue. A missing or malformed regional catalogue must therefore disable only the optional high-resolution overlay, not abort a map build that can still use global elevation. The elevation stage now catches catalogue-summary and regional-audit `OSError`/`ValueError` failures, logs the degradation and proceeds with the global z12 terrain. The global provider's own fetch errors remain subject to the normal build retry/failure behavior.


## Upstream class-map format and evidence chain

A source review of BeamNG.Earth's current `native/dempack/examples/class12.rs`, `native/dempack/src/coverage.rs` and `native/dempack/src/formats.rs` clarified what a safe classification layer actually requires:

- The global z12 map stores four 2-bit classes per byte in row-major tile order: `Sea`/unknown (0), `G` (GLO30 DSM, 1), `D` (confirmed DTM, 2), and `P` (possible DTM, 3).
- The builder pins and hashes both a Mapterhorn coverage-index PMTiles and a separate source registry. The registry maps source IDs to product types (DSM/DTM) and carries resolution/licence/attribution metadata. GLO30 is explicitly required to be DSM.
- Index-only mode marks national DTM candidates as possible DTM. Exact DTM classification requires the corresponding DPC2 exports, whose GeoPackage polygon coverage is rasterized to tile masks. Partial coverage remains possible DTM; only full tile coverage is classified as confirmed DTM.
- Therefore neither the regional archive catalogue nor the mere presence of a high-zoom tile can identify its vertical surface semantics. A safe EarthNG implementation needs the pinned source registry and authoritative per-source coverage, with an explicit unknown state. The upstream class map's provenance notice records hashes for its inputs and output; licensing/redistribution must be reviewed before reusing its binary or derived data.

Until that evidence chain is available, retain raw regional samples and do not run the DSM ground filter on them.


## Pinned global z12 class-map reader

`earthng/mapterhorn_class.py` now provides a build-time reader for the upstream Mapterhorn 0.0.13 class map. The source URL is pinned to a specific BeamNG.Earth commit and the compressed payload is accepted only when its SHA-256 matches the hash in the upstream class-map notice. The decoder intentionally supports only the upstream encoder's simple single-segment Zstandard frame with raw/RLE blocks, fixed content size and strict output bounds; it does not accept arbitrary compressed Zstandard input.

The 4096×4096 tile grid uses two row-major bits per z12 tile: 0 sea/unknown, 1 GLO30 DSM, 2 confirmed DTM, 3 possible DTM. The published index-only class map uses the possible-DTM state for candidate national sources because exact polygon coverage was not supplied to that build. It must not be interpreted as confirmed bare-earth coverage.

The reader deliberately returns no class for z13+ regional PMTiles tiles. The global class map describes global z12 source selection only; it cannot classify a regional archive tile. The binary remains in the generator cache and is not packaged into the game ZIP. At the time this reader was first added, ground filtering was not yet active; the later “Classified global DSM ground filtering” section documents its subsequent implementation. Redistribution and derived-data licensing remain subject to review.


## Classified global DSM ground filtering

`earthng/mapterhorn_ground.py` applies a slope- and relief-aware morphological opening only to global z12 tiles explicitly classified as `glo30_dsm` by the pinned class map. It does not infer a class for missing/unknown tiles, possible-DTM tiles, or regional PMTiles. AWS fallback tiles are excluded using the global Mapterhorn miss marker.

The independently implemented NumPy pipeline follows the published method and parameters: a 400 m morphological opening; a 2 m base cut threshold increased by 0.35 times the ground rise over half the opening window; a soft cut transition; a 45 m maximum lowering; local relief measured over 600 m after a 150 m opening; and protection for deep terrain cuts in the 35–55 m range. The filter uses the z12 tile's local Web-Mercator pixel size at its centre latitude.

Filtering runs after global acquisition, with a 96 px halo taken from the eight raw neighbouring WebP tiles. The antimeridian wraps horizontally; the outer Web-Mercator y edge is replicated; known 404 neighbours contribute zero-height ocean; an unacquired neighbour causes the centre tile to be skipped. This avoids applying morphology with an incomplete context. Raw WebP inputs are never modified. The filtered 512 px result is split into the four 256 px z13 PNG children and downsampled in height space for the z12 overview. A sidecar binds the outputs to the filter version, class-map SHA-256 and nine source-tile hashes/states.

This is a generator-side enhancement only. Regional PMTiles, DTM candidates, unknown classes and AWS fallback remain unfiltered. No Lua runtime or ZIP format change is involved. The implementation has not been run or visually validated yet; do not treat the first generated terrain as quality-approved until the user tests representative flat cities, wooded areas, hills and mountains.


## Current implementation state (supersedes earlier exploratory status notes)

The regional PMTiles acquisition pipeline is now connected to the offline build: source z13–z16 tiles are read through release-bound PMTiles ranges, split into lossless 256 px EarthNG tiles, and sampled through the recursive z12–z17 terrain sampler. The final adaptive output grid is selected per map cell from actual source coverage. Regional acquisition remains best-effort, with global z12 fallback and no runtime network dependency.

The global DSM ground filter is now connected after global tile acquisition. It runs only for explicitly classed global z12 GLO30 DSM tiles, with a neighbouring-tile halo. It does not process regional PMTiles, confirmed/possible DTM, unknown classes or AWS fallback.

### Regional vertical alignment and datum limits

The regional archive catalogue provides no authoritative per-tile vertical datum declaration. EarthNG Plus therefore does not assume that every regional tile is EGM2008, nor does it apply a fixed geoid correction. `earthng/mapterhorn_vertical.py` estimates a small overlap bias between a regional tile and its trusted global z13 reference. The reference must be classed as confirmed DTM or filtered GLO30 DSM; AWS fallback, unknown and possible-DTM references are excluded.

The estimate uses a common 256×256 lattice, physical slope masks, a robust median residual and median absolute deviation. At least 256 samples are required, MAD must be at most 2.5 m, residuals are limited to 20 m, and only offsets within ±3 m are eligible. Accepted offsets are interpolated from neighbouring same-zoom tile-centre estimates to avoid per-tile hard steps. Raw regional WebP remains unchanged; normalized outputs can be regenerated, and stale corrections are removed if the overlap evidence disappears.

This is conservative empirical alignment, not a geodetic datum transformation. It cannot prove the true vertical datum or correct spatially varying geoid differences. A source's official datum metadata and independent control points remain necessary for formal vertical accuracy. No tests or in-game validation have yet been performed.


For continuity, the correction field is materialized into neighbouring regional tiles that have no independent offset estimate, using their zero offset as an interpolation anchor. Where a regional neighbour is absent, the field fades toward zero at the source boundary. This avoids applying an abrupt constant correction to only one tile in a connected regional patch.
