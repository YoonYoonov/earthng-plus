# NextGen Terrain — Progress and Handoff Log

This file is the persistent working journal for the NextGen Terrain initiative. Update it whenever work starts, a meaningful step completes, a decision changes, a blocker appears or the next action is redefined.

**Authoritative plan:** [NEXTGEN_TERRAIN_PLAN.md](NEXTGEN_TERRAIN_PLAN.md)  
**Historical exploratory plan:** [DEM_INTEGRATION_PLAN.md](DEM_INTEGRATION_PLAN.md)  
**Working branch:** `feature/nextgen-terrain`  
**Base branch:** `stable/0.2`  
**Repository:** `YoonYoonov/earthng-plus`

## 1. Mission reminder

Build a terrain subsystem for EarthNG Plus that approaches the terrain quality, source quality, ground appearance and distant visibility of BeamNG.Earth while preserving EarthNG's existing buildings/models/materials, roads/materials, bridges, tunnels, vegetation assets, world-generation systems, Lua runtime and ZIP-mod workflow.

Do not confuse “copy the terrain experience” with “replace the whole mod”. Terrain is the target of change. Existing EarthNG content systems are protected by default.

## 2. Current status

**Overall status:** Global Mapterhorn adapter wired; release-pinned regional PMTiles reader and selective LiDAR acquisition integrated into the offline build; recursive sampler supports z12–z17  
**Current phase:** Phase 3 — global and regional source acquisition; Phase 0–2 runtime/LOD and licensing audits remain open  
**Implementation status:** Added `mapterhorn_dem.py` for global z12 tiles, `mapterhorn_coverage.py` for release-pinned z6 regional archive metadata, `mapterhorn_pmtiles.py` for verified range reads, and `mapterhorn_regional.py` for selective regional WebP-to-Terrarium normalization. The Python sampler supports z12–z17; the deepest z16 source pass is capped at 4,096 covered tiles.  
**Runtime status:** No packaged executable or in-game build has been produced or tested. Terrain export now uses a 2.5 m grid when z16/z17 sampler data is selected. The Lua runtime and ZIP pack schema remain unchanged.  
**Release status:** Nothing merged or released.

## 3. Work completed

### 2026-12-25 — Initiative created

- Created branch `feature/nextgen-terrain` from `stable/0.2`.
- Confirmed the branch exists in `YoonYoonov/earthng-plus`.
- Created the master plan `docs/NEXTGEN_TERRAIN_PLAN.md`.
- Created this persistent progress/handoff log.
- Read the existing `docs/DEM_INTEGRATION_PLAN.md`; it is retained as historical context and is superseded in scope by the NextGen Terrain master plan.
- Re-read the current branch versions of `README.md`, `earthng/fast_dem.py`, `earthng/est_dem.py` and `earthng/build_copernicus_dem_resolve_zonal.py`.

### Baseline facts confirmed from inspected files

- The README describes EarthNG as generating roads, buildings and terrain from OSM and elevation data. It says the game runs in Lua with installed ZIP mods and that no companion server is required.
- `earthng/fast_dem.py` downloads/caches AWS Open Data Terrarium z12 PNG tiles. Its own comments identify the Terrarium source as SRTM-derived. It decodes Terrarium heights and contains explicit handling for known extreme seam artefacts.
- `earthng/est_dem.py` integrates Estonia's Maa- ja Ruumiamet 10 m DTM into cached Terrarium tiles, reprojects it, feathers the edges and preserves original tiles for repeatable burns.
- `earthng/build_copernicus_dem_resolve_zonal.py` analyses Copernicus DEM data against a RESOLVE/tile-intersection workflow. Its existence alone does not establish that Copernicus is the active runtime DEM source.
- The complete production path from downloaded DEM to final terrain mesh/assets and Lua runtime has not yet been traced in this phase.

### 2026-12-25 — Infrastructure adaptation audit

- Inspected `earthng/fast_profile.py`: it already solves the complete road graph against the active DEM, with shared junction-node heights, grade smoothing, bridge-span constraints, bridge/road clearance and tunnel/underpass constraints.
- Inspected `earthng/fast_sources.py`: source-index generation invokes `fast_profile.solve()` using a DEM mosaic. The source identity hashes the DEM tile file size/mtime and solver mode, so changed DEM tiles invalidate the dependent source index when regenerated.
- Inspected `earthng/build_country.py`: solved road profiles are exported as interpolated XYZ road points; terrain grids are exported separately.
- Inspected `mod/lua/ge/extensions/e2r/generator.lua`: runtime terrain is pulled toward ground-road profiles, while bridges and tunnels are excluded from that pull. The ground mesh is also lowered where road/junction geometry would otherwise intersect it. Tunnels have separate span classification, tubes, portals and terrain-bore handling.
- Inspected `earthng/test_bridge_structures.py` and `earthng/test_terrain.py` as code references only; no tests were run.
- Inspected BeamNG.Earth `server/grading.py` and `server/roadmesh.py` at upstream revision `8c09ea1d64a49fd1f9ee9e0eda95ba7edce76d9b`. Its grading approach is a useful comparison, not a drop-in replacement.
- Created [INFRASTRUCTURE_ADAPTATION_AUDIT.md](INFRASTRUCTURE_ADAPTATION_AUDIT.md).
- Decision: preserve EarthNG's existing road/bridge/tunnel pipeline. The first implementation priority is to replace/improve terrain input and force dependent profile/index rebuilds. Compare explicit BeamNG-style grading with the existing runtime ground-pull path before changing it.

## 4. Current architecture understanding (incomplete)

Known starting points:
- Global/legacy elevation acquisition and cache: `earthng/fast_dem.py`.
- Estonia high-resolution DTM integration: `earthng/est_dem.py`.
- Copernicus analysis utility: `earthng/build_copernicus_dem_resolve_zonal.py`.
- Existing exploratory integration constraints: `docs/DEM_INTEGRATION_PLAN.md`.

Still to discover and document:
- all callers of the DEM acquisition scripts;
- terrain readers, mosaic/profile classes and country/region builders;
- exact output grid, CRS, vertical datum, interpolation and quantization;
- terrain mesh/heightmap asset generation;
- tile manifest and pack schema;
- Lua runtime terrain loading, visibility, culling and LOD;
- road/bridge/tunnel/building vertical reconciliation;
- current material/biome/ground-cover assignment;
- baseline generation and runtime performance.

Do not treat the list above as a complete architecture map until each connection is verified in code.

## 5. Reference project investigation queue

Reference repository: [TecnaGamer/BeamNG.Earth](https://github.com/TecnaGamer/BeamNG.Earth)

Initial files to inspect and pin to a commit:
- `server/dem.py`
- `server/mtarchive.py`
- `server/mtrelease.py`
- `server/dsmground.py`
- `server/hrdem.py`
- actual terrain mesh/tile/LOD/streaming/rendering implementation (locate by repository search and trace runtime calls).

Questions to answer:
- Which data sources are used in production, and under what regional priority rules?
- How are Mapterhorn PMTiles accessed and versioned?
- How are vertical datums reconciled?
- How are DSMs converted toward bare-earth terrain?
- What output grid and sampling convention are used?
- Which code produces far terrain and horizon continuity?
- Which parts depend on BeamNG.Earth's server and cannot be transplanted directly?
- What are the source-code and data licences for each component?

## 6. Decisions and constraints

- Keep all work on `feature/nextgen-terrain` until reviewed.
- Preserve EarthNG building models/materials, road geometry/materials and existing world systems by default.
- Keep the current no-companion-server runtime model unless a separately approved architecture decision changes it.
- Do not assume all Mapterhorn inputs share one licence.
- Do not assume all sources are bare-earth DTM; distinguish DSM from DTM.
- Do not infer metre-level accuracy from output pixel spacing.
- Do not assume Copernicus is active in the runtime just because an analysis script exists.
- Do not start with a wholesale renderer/runtime rewrite. First trace the current system and identify the actual visibility bottleneck.
- Keep old DEM path available for A/B comparison and rollback during implementation.

## 7. Blockers / open questions

No confirmed blockers yet. The following are open investigations, not assumed facts:

1. What is the exact current DEM-to-terrain runtime path?
2. Which BeamNG.Earth modules actually control distant terrain visibility and LOD?
3. Which Mapterhorn source layers are active in the relevant regions, and what are their exact redistribution licences?
4. What vertical datum does each current EarthNG output use?
5. How does EarthNG currently attach roads, buildings, bridges and tunnels to terrain Z?
6. What are the current terrain mesh resolution and visible-distance limits?
7. Which terrain material assets/shaders are currently used and how are they selected?

## 8. Next actions (do these in order)

- [x] Trace the production DEM acquisition caller in `country_fetch.fetch_dem`; `est_dem` remains an optional regional refinement.
- [x] Trace DEM -> `fast_sources.Terrain` / `fast_profile.solve` -> `build_country.py` terrain grid and road-profile export.
- [x] Confirm the ZIP contains sampled elevation grids and solved road profiles; raw DEM cache stays outside the game ZIP.
- [ ] Trace the Lua runtime from map load to terrain rendering/LOD/culling.
- [ ] Record CRS, horizontal grid, pixel convention, vertical datum, units, interpolation and quantization.
- [ ] Pin the BeamNG.Earth commit and trace its DEM, Mapterhorn, DSM filtering and far-LOD implementations.
- [ ] Build a source/licence/coverage/vertical-datum registry.
- [ ] Select an Alpine pilot region and fixed comparison camera/route.
- [ ] Capture baseline screenshots and generation/runtime performance metrics.

## 9. Session handoff checklist

At the start of every new work session:
1. Read this file first.
2. Read `docs/NEXTGEN_TERRAIN_PLAN.md`.
3. Check the current branch and latest commit before editing.
4. Re-read the files relevant to the next action; do not trust stale summaries.
5. Update the status and next actions here before ending the session.
6. Never claim code, builds, tests or GitHub changes succeeded unless a tool result confirms it.

At the end of every work session:
- append dated work completed;
- record files changed and commit/PR references if available;
- record commands/tests and exact outcomes;
- record decisions, unresolved issues and risks;
- update checkboxes and next actions;
- state clearly whether runtime/game testing was performed.

## 10. Change log

- **2026-12-25:** Initial journal created. Branch created from `stable/0.2`; master plan and baseline notes added. No implementation changes or game tests performed.

### 2026-12-25 — First Mapterhorn adapter and offline pipeline

- Re-read the current branch progress log, master plan and infrastructure audit before implementation.
- Verified branch head before editing: `bfe1c006a589b5c0a037223b065c156775024a19`.
- Traced the actual player workflow from EarthNG.exe's `app_service.py` through `country_fetch._build_place`, `fetch_dem`, source indexing, road-profile solving and `build_country.py` pack export.
- Confirmed the map builder runs acquisition before export; `build_country.py` writes sampled elevation grids and road profiles into the ZIP. Lua runtime does not need the raw DEM source.
- Added `earthng/mapterhorn_dem.py`: downloads Mapterhorn z12/512 WebP tiles, splits them into four 256px z13 Terrarium PNG children without resampling the fine source samples, writes a z12 overview, and falls back to AWS Terrarium on Mapterhorn 404.
- Wired `country_fetch.fetch_dem` to use Mapterhorn by default. `EARTHNG_DEM_SOURCE=terrarium` retains the AWS-only rollback/comparison path.
- Added Mapterhorn and AWS fallback attribution entries to map-pack credits.
- Added [NEXTGEN_TERRAIN_OFFLINE_PIPELINE.md](NEXTGEN_TERRAIN_OFFLINE_PIPELINE.md) documenting the build-time internet / game-time offline contract.
- No packaged executable, full map build, automated suite or in-game test was run. The adapter is source-code implementation only; user-side build/game validation is pending.
- Important scope limit: this first adapter reads Mapterhorn global z12 tiles only. It does not yet read deeper regional PMTiles LiDAR archives.

- Follow-up cleanup: removed unused helper/imports from `mapterhorn_dem.py`; adapter remains build-time only.
- Latest implementation commit at handoff: `27d516b3f8e214cd0320e289233d355469d2b0dc`.

### 2026-12-25 — Regional Mapterhorn / LiDAR architecture audit

- Re-read the current progress log, master plan and implementation files before continuing.
- Inspected current BeamNG.Earth `server/dem.py`, `server/mtarchive.py`, `server/mtrelease.py`, `server/hrdem.py`, `server/dsmground.py`, and the native PMTiles v3 reader `native/earthfast/src/pmtiles.rs`.
- Confirmed the upstream source split: global Mapterhorn z0–z12 512px WebP tiles; regional z13+ LiDAR in one PMTiles v3 archive per z6 tile. The archive list supplies max zoom, size and MD5; upstream uses release-bound ETags and HTTP Range reads against mirrors, preferring Source Cooperative and download.mapterhorn.com. The tile endpoint is fallback, not the intended bulk deep-zoom path.
- Critical EarthNG limitation: `fast_sources.dem_zoom()` only selects z12/z13; `Terrain` only reads those grids and supports z13 -> z12 fallback; `source_identity()` fingerprints only z12 and z13 files; `build_country.py` exports 25 m base / 10 m fine grids. Therefore adding raw z15/z16 downloads without extending the sampler and output grid would not improve map detail.
- Created [MAPTERHORN_REGIONAL_DATA_DESIGN.md](MAPTERHORN_REGIONAL_DATA_DESIGN.md) with the verified upstream architecture, EarthNG constraints, safe PMTiles acquisition requirements, adaptive sampler/output-grid plan, source-specific DSM/DTM processing and offline packaging contract.
- No regional archive reader or DSM filter has been connected yet. No executable/game build or automated tests were run.
- Next implementation milestone: extend the EarthNG sampler/source identity to support a controlled regional source zoom and parent fallback; then add release-bound PMTiles range acquisition and adaptive output resolution. Do not fetch deep tiles until the downstream sampler can consume them.

### 2026-12-25 — Recursive regional DEM sampler foundation

- Extended `fast_sources.Terrain` from the fixed z12/z13 pair to recursive z12–z16 sampling. A missing child tile is bilinearly sampled from its parent, recursively, so sparse regional coverage can coexist with the global fallback without holes.
- `dem_zoom()` now selects the deepest cached zoom present under the requested region (z12–z16).
- `source_identity()` now fingerprints cached child tiles through z16 so a regional tile change invalidates the dependent source index and road-profile solve.
- Native EarthNG sampling remains enabled for z12/z13; deeper zooms use the Python sampler until the native extension is explicitly extended. This avoids passing unsupported zooms into the current native kernel.
- `build_country.grid_step()` now selects a 5 m terrain output grid when z14+ data is present; z13 remains 10 m and global z12 remains 25 m.
- This is a downstream-consumer foundation only: no z14–z16 regional tiles are downloaded or generated yet. PMTiles release metadata, archive integrity bindings, range reader and high-resolution tile normalization remain the next implementation work.
- No tests, executable build or game launch were run, per the agreed workflow. Source-code review only.

### 2026-12-25 — Pinned regional LiDAR coverage catalogue

- Added `earthng/mapterhorn_coverage.py` for Mapterhorn release `0.0.13`.
- The catalogue loader fetches `download_urls.json`, validates the release identifier, z6 archive names, coordinate bounds, MD5 shape, byte size and zoom range, and caches the last known-good metadata for seven days with stale-if-network-error behaviour.
- Added z6 parent lookup and per-tile maximum-zoom lookup helpers. Coverage summary checks every z6 cell intersecting the OSM package's geographic tile bounds.
- Wired the builder's Elevation stage to report how many regional LiDAR archives intersect the selected map and the deepest listed zoom.
- This step is metadata discovery only. It does not download PMTiles archives or claim that LiDAR elevations are already being sampled.
- Source review caught and corrected a regex escaping issue before handoff. No game build, tests or executable packaging were run.
- Next: implement safe PMTiles archive range reads with release-bound mirror validation; do not read unbound archive bytes.

### 2026-12-25 — PMTiles v3 range-reader foundation

- Added `earthng/mapterhorn_pmtiles.py`, a Python PMTiles v3 reader for individual raster tiles.
- Implemented bounded parsing of the 127-byte header, gzip/uncompressed directories, delta-varint directory entries, Hilbert tile IDs, run-length entries, leaf-directory traversal, and tile payload lookup.
- Added conditional HTTP Range reads against the two documented Mapterhorn mirrors. Each mirror has its own strong ETag; every request sends `If-Match`, and responses must have HTTP 206, the exact Content-Range, exact archive size, and the expected ETag.
- Cached the initial 16 KiB header/root directory and leaf-directory byte ranges under the archive MD5 cache namespace. No complete multi-gigabyte archive download is performed.
- Added optional binding-file validation in `mapterhorn_coverage.py`. The builder can be configured with `EARTHNG_MAPTERHORN_BINDINGS` pointing to a trusted local file or HTTPS URL containing the release-bound mirror ETags. Without a binding file, the reader only attempts the quoted-MD5 ETag, which succeeds only for single-part object copies; multipart copies fail closed.
- The parser rejects unsupported PMTiles internal compression (Brotli/Zstandard), malformed directories, oversized ranges/tiles, out-of-bounds section offsets, and unsupported directory nesting rather than guessing.
- This is a reader foundation, not yet connected to the terrain tile audit/fetch planner. No z14–z16 regional elevation tiles are yet written into the sampler cache.
- No tests, game build or executable packaging were run. The parser and network behaviour remain unverified at runtime.
- Next: build a map-footprint-aware regional tile planner, acquire only required z13–z16 tiles via this reader, decode the archive tile payloads into the sampler's Terrarium cache, and preserve the global z12 fallback for uncovered tiles.

### 2026-12-26 — Regional PMTiles acquisition wired into the offline build

- Corrected the PMTiles v3 compression enum handling: internal compression `1` is uncompressed and `2` is gzip; Mapterhorn's regional archive tiles use tile compression `1` and tile type `4` (WebP).
- Removed the invalid assumption that the root directory must fit inside the initial 16 KiB. The reader now fetches a separate bounded root range when required.
- Added bounded gzip decompression and explicit validation of Mapterhorn's WebP tile encoding.
- Configured the published BeamNG.Earth archive binding document as the default binding source (`https://tiles.tgforever.net/dem/mapterhorn/archives.json`); `EARTHNG_MAPTERHORN_BINDINGS` still overrides it. Successful/stale bindings are cached in-process and on disk.
- Added `earthng/mapterhorn_regional.py`: it plans regional z13/z14 source tiles intersecting the OSM map footprint (one source-tile halo), resolves their z6 archive, reads the individual 512x512 WebP tile from PMTiles, and losslessly crops it into four 256x256 Terrarium PNGs at EarthNG z14/z15.
- The initial offline regional acquisition is intentionally capped at source z14 (EarthNG z15). At mid-latitudes this gives approximately 3 m source pixels while avoiding an uncontrolled whole-country download of z15/z16 near-field tiles. Higher zoom acquisition can be introduced later as a bounded near-road/near-landing detail pass.
- Wired regional acquisition after global Mapterhorn z12 acquisition in `country_fetch.fetch_dem`. Regional failures and missing tiles are recorded with short/long retry windows; they do not fail the build because the global z12 source remains the sampler fallback.
- Regional cache entries are release-scoped and carry an archive-MD5 provenance sidecar so a changed archive cannot silently reuse old normalized PNGs. Regional HTTP concurrency is capped at eight workers.
- The game still receives only the normalized offline terrain cache through the existing pack builder; no runtime network dependency or companion server was added.
- No tests, game build or executable packaging were run. The PMTiles parser, mirror bindings endpoint, WebP decode and end-to-end terrain integration remain unverified at runtime.

- Follow-up hardening: root-directory byte ranges are now cached alongside the initial header and leaf directories; parsed PMTiles directories are shared through a bounded process-local LRU. This avoids repeating root/leaf range reads and directory parsing for every tile in the same archive.
- Regional workers are capped at eight concurrent requests to avoid overwhelming the public archive mirrors.

### 2026-12-26 — Preserve LiDAR detail through sampler z17

- Rechecked the actual BeamNG.Earth DEM implementation. Its Mapterhorn source tiles are 512×512 Terrarium-encoded WebP; its near terrain reads regional LiDAR as deep as source z16, while distant terrain uses coarser levels. The source tile's 512 pixels are meaningful samples, not a 512-to-256 resize request.
- Kept the original regional WebP payload in the release/checksum-scoped cache. The existing four-way split is lossless at the pixel level: a 512×512 tile becomes four 256×256 child tiles at zoom z+1; no height resampling occurs during this step.
- Extended regional acquisition from source z13–z14 through z15, producing EarthNG z14–z16 tiles. Source z16 is also enabled where the number of actually archive-covered source tiles is at most 4,096; it produces EarthNG z17. The z16 planner stops once the cap is exceeded and only counts tiles whose z6 archive advertises that zoom.
- Extended the Python recursive sampler and source fingerprint to z17. Native kernels remain limited to the already supported z12/z13 path; z14+ continues through the Python sampler.
- Increased the exported terrain grid to 2.5 m only in individual cells whose own geographic footprint contains z16/z17 LiDAR. Cells without that deep data remain at 5 m (z14/z15) or the existing global/fine spacing. This avoids forcing a sparse LiDAR patch to increase mesh density across an entire large map.
- Bumped the source-index cache version from fast-34 to fast-35 so existing solved indexes are not silently reused after the sampler-depth change.
- This is still not a claim of BeamNG.Earth parity: source z16 is bounded by the 4,096 covered-tile cap, the exported mesh is 2.5 m rather than BeamNG.Earth's approximately 2 m near-terrain lattice, and no dynamic in-game terrain LOD has been added. Those are explicit next quality/performance tasks.
- No tests, game build or executable packaging were run, per the requested workflow. The new z16/z17 path, output size/performance, and runtime appearance remain unverified in-game.

### Current quality boundary

The regional source payload is retained externally and the 512→4×256 conversion is a lossless crop. The sampler can now consume EarthNG z17 tiles, sourced from Mapterhorn z16 where the archive-covered footprint is at most 4,096 tiles. Exported terrain grids use 2.5 m spacing when z16/z17 is selected. This is a meaningful detail increase, but the result is not yet proven visually equivalent to BeamNG.Earth: its dynamic near/far LOD, source-specific DTM/DSM treatment, vertical-datum reconciliation and broader z16 coverage still need implementation and in-game comparison.


### 2026-12-26 — Per-cell output-grid selection hardening

- Re-read the current branch and traced build_country.compile_cell() through terrain grid generation. Confirmed the selected step directly controls the exported cell terrain dimensions and sampled heights.
- Found and fixed a quality/performance bug in the first adaptive-grid implementation: when the package-wide DEM zoom was z16/z17 because of one small LiDAR pocket, cells outside that pocket were always assigned 5 m, even when they only had global z12/z13 data. grid_step(store, rect) now resolves the deepest cached DEM zoom for each cell and applies the existing 25 m (z12), 10 m (z13), 5 m (z14/z15), or 2.5 m (z16/z17) spacing locally.
- This prevents a tiny high-resolution patch from inflating the entire map's exported terrain mesh. The cell's terrain sampling remains at the package-selected recursive zoom, with parent fallback for missing children.
- Re-audited the upstream DSM-ground pipeline. BeamNG.Earth applies its morphological ground filter to global z12 surface-model tiles with a 96-pixel neighbour halo, and uses source classification / regional DTM knowledge to avoid treating every elevation tile identically. Its regional LiDAR DTM is not blindly passed through the DSM filter.
- Decision: do not apply a generic smoothing/ground-removal filter to all EarthNG tiles. That would risk erasing real ridges, altering bare-earth LiDAR, flattening coastal terrain and introducing tile-edge seams. The next implementation must first add explicit source semantics (DSM vs DTM/unknown), land/no-data handling and neighbour-aware processing; only known DSM coverage should be filtered. Preserve original source tiles so filtering can be rebuilt or disabled.
- No tests, game build or executable packaging were run. This was a source-level correction and upstream architecture review only.


### 2026-12-26 — PMTiles cache concurrency hardening

- Re-audited the current PMTiles reader against BeamNG.Earth's archive implementation. Confirmed the upstream binding format is `format: 1` with per-archive MD5, size and per-mirror strong ETags; the configured default CDN host resolves to `tiles.tgforever.net`, matching the current default binding URL.
- Found a same-process race in the shared PMTiles cache: multiple regional workers can request the same archive header/root/leaf range concurrently, while PID-only temporary filenames collide between threads.
- Added a same-directory atomic cache writer using unique temporary files, flush/fsync and `os.replace` for header, root-directory and leaf-directory cache entries. Concurrent writers can no longer overwrite each other's temporary file.
- Reduced the parsed-directory LRU from 128 to 16 entries. The old theoretical upper bound was up to 2 GiB at the 16 MiB per-directory safety limit; the new bound is 256 MiB, before Python object overhead.
- Kept the archive release/MD5 namespace and strict If-Match/ETag/Content-Range checks unchanged. This hardening affects only build-time cache reliability; game runtime and ZIP format are untouched.
- No automated tests, executable build or game launch were run. The change is source-reviewed only.


### 2026-12-26 — Regional acquisition planner bounds

- Reworked regional z13–z16 planning to intersect each OSM footprint cell with the z6 archive catalogue before enumerating source tiles. The previous path enumerated every tile in the map footprint at each zoom and only then discarded tiles whose z6 parent had no archive; on large country extracts this could allocate millions of guaranteed misses.
- Added explicit per-zoom candidate ceilings: z13 65,536; z14 32,768; z15 16,384; z16 4,096. If a zoom pass exceeds its ceiling, that pass is skipped rather than partially downloading an arbitrary prefix. Other zoom passes and the global z12 fallback remain available.
- Preserved the one-source-tile sampling halo across z6 archive boundaries, but only where the neighbouring archive is listed and supports that zoom.
- Re-audited upstream source semantics. Mapterhorn's `download_urls.json` archive entries expose archive name, MD5, size and max zoom, not a DSM/DTM classification. BeamNG.Earth uses a separate pinned class12 map to decide which global z12 tiles need DSM ground filtering and which may have national DTM coverage. The regional archive catalogue alone cannot safely classify regional tiles as DSM or bare-earth DTM.
- Therefore no ground filter was enabled. Regional source class remains unknown until actual archive metadata or an authoritative source catalogue can establish it. This avoids silently carving buildings/trees or real landforms out of the wrong source.
- No automated tests, executable build or game launch were run. Source-reviewed only.


- Follow-up source review caught a missing per-tile archive lookup introduced while restructuring the audit loop. Restored the lookup and max-zoom guard before using the archive MD5 for provenance. The regional audit is not considered runtime-verified; this was a static control-flow correction.


### 2026-12-26 — Regional catalogue failure isolation

- Re-audited the elevation-stage integration against the original stable/0.2 implementation. The global Mapterhorn z12 provider is independent of the regional PMTiles catalogue, but the new coverage summary and regional audit both load that catalogue before/after global acquisition.
- Found a failure-mode regression: if the regional catalogue was unavailable on a first build (no cached copy), its exception could abort the pack even though the global z12 source was available. This contradicted the intended best-effort regional overlay contract.
- Changed `fetch_dem()` so catalogue-summary and regional-audit failures caused by unavailable/invalid catalogue data are logged and treated as “global Mapterhorn only”. The global z12 audit/fetch path remains mandatory and unchanged; regional PMTiles remain optional.
- The original cancellation/retry scheduler and bounded worker pool were retained. No Lua runtime, ZIP schema or offline behavior changed.
- No automated tests, executable build or game launch were run. Source-reviewed only.


### 2026-12-26 — Upstream class-map implementation audit

- Inspected BeamNG.Earth's current `native/dempack/examples/class12.rs`, `coverage.rs` and `formats.rs`, in addition to the class-map notice and DSM filter.
- The class map is a z12 global tile grid with four 2-bit classes packed per byte: Sea/unknown, GLO30 DSM, confirmed DTM, and possible DTM. It is not a classification field in the regional PMTiles archive list.
- The builder reads a pinned Mapterhorn coverage-index PMTiles plus a separately pinned elevation-source registry. The registry identifies source IDs and whether each product is DSM or DTM. In index-only mode, national DTM candidates are marked “possible DTM”; exact DTM coverage requires per-source DPC2 polygon exports and rasterized coverage masks. GLO30 is explicitly required to be classified as DSM.
- This confirms that “regional archive exists” is not enough to decide whether its samples are bare-earth. It also shows that upstream's global class map cannot be reproduced safely from `download_urls.json` alone. We need the coverage index, registry, exact polygon masks where available, and provenance/licence review before enabling source-aware filtering.
- No upstream source code was copied into EarthNG Plus. No ground filter or class-map binary was added. The existing regional samples remain unfiltered.
- No automated tests, executable build or game launch were run. Source and format review only.


### 2026-12-26 — Pinned global source-class map reader

- Added `earthng/mapterhorn_class.py` for the upstream Mapterhorn 0.0.13 z12 class map. The download URL is pinned to a specific BeamNG.Earth Git commit, and the payload must match the published SHA-256 before it is cached.
- Implemented a bounded decoder for the exact Zstandard frame profile used by the upstream encoder: single-segment frame, fixed 4-byte content size, raw and RLE blocks only, 128 KiB maximum block and exact 4 MiB decoded output. Unsupported compressed/reserved blocks, descriptors, lengths and trailing bytes fail closed.
- Added row-major two-bit lookup for the 4096×4096 z12 grid. Class labels distinguish sea/unknown, GLO30 DSM, confirmed DTM and possible DTM. The published index-only map marks candidate national DTM coverage as possible DTM; it does not claim exact DTM coverage.
- The API deliberately returns unknown for z13+ regional tiles. The global z12 classification must not be inherited by a regional PMTiles tile merely because it occupies the same geographic area.
- The class map is cached outside game packs and is not added to ZIP/runtime assets. At the time this class-map reader was first added, DSM filtering was not yet enabled; see the later classified-ground-filter entry below for the subsequent implementation and its remaining validation requirements. Redistribution/licence implications of derived classification data remain subject to review.
- No tests, executable build or game launch were run. This is a source-level implementation and review only.


- Follow-up static review corrected the frame-signature check to compare the four Zstandard magic bytes directly. The class-map reader is pinned to immutable upstream commit `8c09ea1d64a49fd1f9ee9e0eda95ba7edce76d9b`; the payload SHA-256 remains the published `13d9af…498a1`. No runtime test was run.


### 2026-12-26 — Classified global DSM ground filter

- Added `earthng/mapterhorn_ground.py`, an independent NumPy implementation of the documented slope/relief-aware morphological ground filter for the global z12 surface model. Parameters follow the upstream published method: 400 m opening, 2 m base threshold, slope factor 0.35, 45 m maximum cut, 600 m relief window, 150 m relief opening, and hill/terrain protection thresholds.
- The filter runs only after all global Mapterhorn source tiles have completed acquisition. It reads a 96 px halo from the eight raw neighbouring z12 WebP tiles, wraps x at the Web-Mercator antimeridian, repeats the edge beyond the polar tile range, and treats known Mapterhorn 404 neighbours as zero-height ocean. A missing, not-yet-acquired neighbour causes that centre tile to be skipped rather than filtered with an incomplete halo.
- Only tiles explicitly classed `glo30_dsm` by the pinned class map are eligible. Confirmed DTM, possible DTM, sea/unknown, AWS fallback (identified by the Mapterhorn miss marker), and all regional PMTiles remain untouched. Regional samples are never passed through this filter.
- The original raw WebP remains unchanged. Filtered z13 PNG children and z12 overview are written atomically; a sidecar records filter version, class-map hash and hashes/states of all nine source tiles so stale outputs are recomputed. Missing normalized outputs are repaired even if the sidecar matches.
- The implementation is build-time only and does not change Lua runtime, ZIP schema or offline play behavior. The filter is best-effort: a missing class map or invalid/incomplete tile context logs a degradation and retains raw global heights.
- No automated tests, executable build or game launch were run, per the requested workflow. Static source review only; numeric/visual quality and performance remain unverified in-game.


- Performance follow-up: replaced the straightforward sliding-window extrema reductions with a vectorized linear-time van Herk/Gil-Werman running min/max. This keeps the morphology cost proportional to tile pixels rather than window width, which matters as the metric window grows toward high latitudes. No benchmark was run.


### 2026-12-26 — Conservative regional vertical alignment

- Added `earthng/mapterhorn_vertical.py` and connected it after all regional PMTiles tiles have been acquired and normalized.
- Mapterhorn's regional archive catalogue does not declare per-tile vertical datums. The implementation therefore does **not** apply a guessed EGM2008/geoid conversion. It estimates only a small local bias from overlapping regional and global surfaces, using a common 256×256 lattice, physical slope masks (metres per metre), robust median residual and MAD confidence.
- The global comparison surface is accepted only when the pinned class map identifies its z12 ancestor as confirmed DTM or GLO30 DSM. For GLO30 DSM, a completed ground-filter sidecar is mandatory. AWS fallback, unknown and possible-DTM global references are rejected.
- Corrections are capped at ±3 m and require at least 256 low-slope samples, MAD ≤2.5 m, and a residual mask ≤20 m. Larger or ambiguous offsets are left untouched rather than being mislabelled as datum shifts.
- Accepted tile-centre offsets are bilinearly interpolated from same-zoom neighbours to avoid independent hard steps between adjacent calibrated regional tiles. Calibration sidecars bind results to regional raw bytes, global reference PNG, source class, confidence and neighbour offsets. If a previously accepted correction is no longer supported, normalized outputs are restored from the untouched raw WebP.
- This is empirical overlap alignment, not a formal vertical datum transformation. The regional data's true vertical datum remains unknown until authoritative per-source metadata is available. The correction must be evaluated visually and against control elevations before treating it as production-grade.
- No automated tests, benchmark, executable build or game launch were run. Static review only.


- Boundary-continuity follow-up: the interpolated correction is also materialized into already-present neighbouring regional tiles even when those neighbours have no independent offset estimate. Missing regional neighbours are treated as zero-correction continuation boundaries, so the correction fades toward the global fallback instead of stopping as a hard per-tile step. If a neighbour's evidence later changes, its derived PNGs are regenerated from raw WebP.


### 2026-12-26 — Runtime decoder accepts regional-detail terrain grids

- Traced the exported 1 km cell lattice through `build_country.compile_cell()`, `country_format`, and the Lua EGB2/EGB3 decoders.
- Found a format-consumer mismatch: the adaptive exporter can emit 2.5 m terrain spacing (401×401 samples per 1 km cell), while `mod/lua/ge/extensions/e2r/cellformat.lua` rejected any grid dimension above 257. This would make the highest-resolution regional cells fail during runtime decoding even though the Python pack encoder accepted them.
- Raised the Lua decoder's bounded grid dimension to 401 in all full-cell and terrain-only decode paths. The 1 km cell contract therefore supports the current maximum 2.5 m lattice without changing EGB2/EGB3 byte layout or the ZIP schema.
- The runtime still yields periodically while decoding large grids; the existing 8,192-sample pause cadence remains in place.
- Static source review only. No tests, pack build, executable build or game launch were run. The user's in-game verification is still required.


### 2026-12-26 — Adaptive-grid cell-edge continuity

- Traced the per-cell grid through `compile_cell()` and found a second consequence of mixed output spacing: `Despiked.grid()` uses a 5×5 median window measured in the current cell's lattice step. At a shared boundary between, for example, a 2.5 m LiDAR cell and a 25 m global cell, the same world point could therefore be despiked over different physical neighbourhoods.
- Added `_seal_grid_edges()` to re-sample only the four perimeter edges through the existing world-point `Despiked.sample()`, whose neighbourhood is fixed at 25 m. Shared cell edges now use the same coordinates and same physical filter regardless of either cell's interior grid spacing. Interior sampling retains the faster lattice-based 5×5 path.
- The perimeter correction is applied before the existing coastline/harbour shaping. The native compiler is not used for mixed high-resolution packages (its DEM kernel remains limited to z12/z13), so the adaptive Python path receives this edge treatment.
- Static source review only. No tests, pack build or game launch were run. Coastline-specific seam behaviour and the visual result still require in-game validation.


### 2026-12-26 — Road, bridge and footbridge profiles use the despiked terrain surface

- Audited the road-profile solve and confirmed that the existing solver already preserves bridge spans, abutments, tunnel mouths, underpasses, grade limits, shared graph nodes and clearance constraints. Those semantics remain unchanged.
- Found a surface-consistency gap: the solve sampled the raw smoothed DEM, while exported terrain and scenery use `Despiked.sample()` to replace isolated elevation spikes. A spike could therefore affect a road/bridge/tunnel profile even though the ground mesh removes it.
- Added chunked `Mosaic.sample_despiked()` using the same 5×5 neighbourhood at fixed 25 m spacing and the same 40 m spike threshold as the exported ground sampler. Incomplete neighbourhoods retain the centre sample, matching the Python despiker's NaN behaviour.
- Switched the main road/bridge/tunnel profile solve and footbridge bank/deck solve to this sampler. This does not flatten bridges onto the terrain: bridge and tunnel profile constraints, clearances and shared nodes are untouched; only their underlying ground observations now use the same spike-cleaned surface.
- Bumped the source-index generator version from `fast-35` to `fast-36` so cached road profiles are rebuilt instead of silently reusing profiles solved against the old surface.
- Static source review only. No tests, profile benchmark, pack build or game launch were run. The additional 25-neighbour sampling cost and in-game road seating still need user-side validation.


### 2026-12-26 — Adaptive terrain resolution across neighbouring cell seams

- Revisited the mixed-resolution boundary after the fixed-physical-window edge despiker. The edge sampler made heights use a consistent 25 m neighbourhood, but adjacent cells could still export different vertex spacing when one cell contained z16/z17 LiDAR and its neighbour did not.
- Updated `grid_step()` to inspect DEM coverage in a one-`CELL` expanded footprint before selecting the cell's output spacing. This makes the decision symmetric: cells on both sides of a boundary use the finer spacing whenever either cell's immediate neighbourhood contains that higher-resolution source.
- The refinement is deliberately limited to the immediate cell ring. It does not force unrelated parts of a large country package to use LiDAR density, and it does not change terrain samples, filtering, road profiles, Lua runtime, ZIP schema or offline behaviour.
- The existing 25 m, 10 m, 5 m and 2.5 m spacing tiers remain unchanged; only the area receiving a finer tier expands locally to keep neighbouring cell edge lattices compatible.
- Static source review only. No tests, pack build, executable build, benchmark or game launch were run. Exported grid dimensions, memory cost and visual seam quality still require in-game verification.

### 2026-12-26 — Include z12/z13 transitions in adaptive seam refinement

- A follow-up review found that the neighbouring-cell coverage check was gated on package zoom ≥14. That protected z14+ LiDAR transitions but skipped the existing z12/z13 transition (25 m versus 10 m), leaving the same class of edge-lattice mismatch possible in packages whose deepest source was only z13.
- Lowered the gate to package zoom ≥13. `grid_step()` now queries the expanded local footprint for all adaptive tiers; the local coverage result still selects the unchanged 25 m, 10 m, 5 m or 2.5 m spacing.
- No source sampling, filtering, profile solving, Lua runtime, pack schema or offline behaviour changed.
- Static review only. No tests, pack build, executable build, benchmark or game launch were run.
### 2026-12-26 — Avoid materializing every missing intermediate DEM zoom

- Reviewed the package-wide maximum-zoom fallback and found that a missing z17 tile was synthesized recursively through z16, z15, z14 and so on, even when the nearest real source was only z12. This created unnecessary intermediate 256×256 arrays and repeated interpolation work in sparse high-resolution packages.
- Changed `Terrain.upsampled()` to walk up the parent chain until it finds the nearest cached ancestor tile, then map target pixel coordinates directly into that ancestor's lattice and perform one bilinear interpolation. If interpolation crosses a missing tile at the ancestor zoom, the existing sampler fallback handles that neighbour.
- The target zoom, tile addressing, Terrarium values, and final 256×256 output remain unchanged. The optimization avoids generating intermediate zoom images; it does not change source selection or package-wide zoom policy.
- Static reasoning/review only. No tests, numerical comparison, benchmark, pack build, executable build or game launch were run. Exact floating-point equivalence and performance gains remain unverified.

### 2026-12-26 — Cache sparse DEM tile availability lookups

- Reviewed the remaining package-wide high-zoom sampler overhead after direct-to-ancestor interpolation. Terrain.has still walked the filesystem once per zoom level for every tile query, even when the same absent z17/z16 tiles were revisited by adjacent profile-mosaic blocks.
- Added a per-Terrain LRU cache for present and absent tile-availability results, bounded to 8,192 entries per zoom sampler. The cache includes ancestor fallback results, so repeated queries avoid repeated filesystem metadata calls through the parent chain.
- This is safe for the current build lifecycle because DEM acquisition and normalization finish before the terrain sampler is constructed; source tiles are treated as immutable for that sampler's lifetime. The bounded cache limits memory use for large country packages.
- Tile addressing, fallback selection, interpolated heights, source identity, road profiles, Lua runtime, pack schema and offline behaviour are unchanged.
- Static source review only. No tests, benchmark, pack build, executable build or game launch were run; the reduction in filesystem calls and memory overhead remain unmeasured.


### 2026-12-26 — Avoid per-pixel coordinate arrays when assembling profile mosaics

- Reviewed the Python fallback in `fast_profile.Mosaic._grid()`. For every required 256×256 DEM tile it created two full meshgrid coordinate arrays, flattened them, passed them through `Terrain.pixels()` (which recalculated tile indices), then reshaped the returned samples back into the original tile.
- Replaced that round trip with a direct assignment from `Terrain.image(a, b)` into the matching mosaic slice. `Terrain.image()` already returns the exact 256×256 elevation tile, including the existing nearest-ancestor upsampling path for missing high-zoom tiles.
- This removes two 256×256 coordinate arrays and the redundant pixel-index/grouping work per tile. Tile contents, fallback behavior, mosaic layout, interpolation, road/bridge/tunnel profiles and output formats are unchanged.
- Static source review only. No tests, numerical comparison, benchmark, pack build, executable build or game launch were run; performance impact remains unmeasured.

### 2026-12-26 — Reduce regional DEM image decode and cache memory

- Reviewed `Terrain.image()` after the profile-mosaic direct-copy optimization. PNGs were expanded to three float64 RGB channels before Terrarium conversion, while the high-zoom profile mosaic stores its regional source grid as float32.
- Changed z13+ image decoding to read RGB as uint8, pack the three channels into the original 24-bit Terrarium integer, then convert the packed value directly to float32 metres. A 24-bit integer is exactly representable in float32, and division by 256 preserves Terrarium's 1/256 m sample increments exactly; no source-height quantization is introduced.
- Kept z12 decoding as float64. Tile addressing, fallback selection, bilinear interpolation, source data, road profiles, Lua runtime, ZIP schema and offline behaviour are unchanged.
- This halves the cached elevation-array storage for real regional PNG tiles and avoids allocating a float64 RGB image during decode. Upsampled fallback tiles retain their existing interpolation dtype and behavior.
- Static reasoning/review only. No tests, bitwise comparison, benchmark, pack build, executable build or game launch were run; runtime memory and performance effects remain unmeasured.

### 2026-12-26 — Improve spatial reuse in road-profile DEM sampling

- Reordered the per-block DEM tile loads in `Mosaic._grid()` to Y-major. `Mosaic.sample()` visits spatial blocks X-major then Y-major; Y-major tile loading leaves the two overlapping tile rows (up to 20 tiles for the current 10×10 mosaic window) at the end of the 24-entry image LRU, ready for the next Y block. This changes cache locality only, not grid coordinates or sample values.
- Reordered `sample_despiked()` batches by 10 km UTM bins before chunking. OSM segment order can scatter consecutive stations across a large country, causing each 20,000-station chunk to rebuild mosaics for unrelated regions. Spatially grouped batches improve locality; results are written back to original station indices, preserving caller order and per-point calculations.
- Removed the redundant `Terrain.has()` preflight from `Mosaic._grid()`. `Terrain.image()` already loads a real tile or synthesizes it from the nearest available ancestor, and raises `FileNotFoundError` when no source exists. The mosaic now calls it once and leaves the grid slot as NaN on that error. This avoids duplicate filesystem checks and duplicate ancestor walks. `Terrain.image()` now uses `Path.is_file()` so a directory named like a PNG is not mistaken for a valid tile.
- No DEM source selection, interpolation arithmetic, despike threshold/window, road/bridge/tunnel constraints, Lua runtime, ZIP schema or offline behavior changed. The optimizations only alter tile load order, batch order and redundant existence checks.
- Static reasoning/review only. No tests, numerical comparison, benchmark, pack build, executable build or game launch were run. Cache hit-rate and wall-clock effects remain unmeasured.


### 2026-12-26 — Reduce vertical-alignment reference I/O and interpolation overhead

- Reviewed the regional vertical-alignment pass. At z14–z16, multiple regional tiles share the same global z13 reference, but the previous implementation reopened and SHA-256 hashed that same PNG for every child tile.
- Added a 32-entry per-build LRU of decoded global reference heights and their SHA-256 fingerprints. A shared parent reference is now decoded and hashed once while the cache remains bounded (about 8 MiB of float32 height data at full occupancy, excluding Python overhead).
- Replaced the nested Python loops that built the 512×512 correction field with equivalent vectorized NumPy interpolation along X and Y. The same tile-centre offsets, neighbour propagation and zero-fade boundary convention are retained; only evaluation overhead changes.
- No source selection, confidence thresholds, correction limits, provenance rules, output PNG format, runtime, ZIP schema or offline behavior changed.
- Static source review only. No tests, numerical equivalence comparison, benchmark, pack build, executable build or game launch were run. The performance effect and in-game vertical continuity remain unverified.


### 2026-12-26 — Harden optional regional acquisition and prefetch reporting

- Audited the DEM-ahead worker after switching the default provider from AWS Terrarium to Mapterhorn. Its progress count still called the legacy AWS audit, so the displayed count could describe unrelated z12 files while the worker actually fetched Mapterhorn jobs. The count now uses the same provider selection as the real fetch: Mapterhorn's normalized-output-aware audit, or the legacy AWS missing-file count when explicitly selected.
- Found that regional LiDAR acquisition was described as optional/best-effort, but a failed PMTiles mirror or malformed regional archive could still escape the worker pool after retries and abort the entire map build despite the already-acquired global DEM fallback. Regional acquisition now logs expected I/O/archive failures and continues with available elevation. Explicit build cancellation still propagates and stops the build.
- Rechecked the dependent source-index fingerprint: it includes every existing normalized PNG at z12–z17 under the package footprint, using file size and nanosecond mtime. The global ground-filter and regional vertical-alignment stages atomically replace these PNGs, so a subsequent source-index calculation sees their changed mtimes and rebuilds dependent road/bridge/tunnel profiles. No extra version bump is needed for these data changes.
- Static source review only. No tests, network acquisition, pack build, executable build, benchmark or game launch were run. The user's in-game validation remains pending.


### 2026-12-26 — Raise far-terrain geometry and elevation raster resolution

- Traced the complete far-view path: the mapbuilder CLI writes EGF1 elevation nodes and cover pixels, `far.lua` parses the raster and builds nested geometry clipmap levels, and the colour map remains a separate 25 m texel product. The old defaults were 200 m raster spacing and a 200 m level-0 mesh, with four geometry levels out to approximately 102.4 km.
- Changed the mapbuilder far-raster default to 100 m and the runtime geometry base step to 100 m. Added a fifth LOD level while retaining the same 1.6 km outermost step and approximately 102.4 km maximum radius. The new near ring uses 100 m geometry from the DEM horizon to the first coarse-level boundary; subsequent rings use 200, 400, 800 and 1,600 m steps.
- Made class/built/roof mip selection depend on the physical mesh footprint relative to each raster's stored step, rather than assuming mip index always equals LOD index. This is important for compatibility: existing EGF1 packs with 200 m rasters continue to select the correct 200/400/800/1,600 m cover footprints while the runtime uses the new 100 m base mesh. Finer future rasters can also request additional mips.
- The far elevation nodes are now sampled at 100 m from the source cell's own elevation grid. This improves distant hill and ridge silhouettes where the source cell contains finer DEM samples; it does not invent detail in areas whose underlying DEM is only 25–30 m or coarser. The 25 m colour texture step, material palette, buildings, forests, Earth curvature, fog, pack layout and offline runtime remain unchanged.
- Static source review only. No tests, native mapbuilder build, far-raster generation, ZIP build, performance benchmark or game launch were run. Legacy-pack rendering compatibility and the visual/performance impact of the denser near ring require in-game validation.


### 2026-12-26 — Bound far-raster parallelism for the 100 m output grid

- Follow-up memory audit of the new 100 m far raster found that `mapbuilder far` still scheduled up to four regions concurrently. The existing mapbuilder note estimates roughly 1 GB of working memory per region at the former 200 m step; halving raster spacing multiplies per-region node/class/built/roof storage by approximately four. Keeping four workers would therefore raise the aggregate working set from roughly 4 GB toward 16 GB before allocator and texture overhead.
- Made region concurrency depend on both available CPU capacity and the square of the requested step relative to 200 m. The 100 m default is limited to one region at a time; the historical 200 m step retains the previous CPU-based limit of up to four. This keeps the estimated aggregate raster working set near the old budget while preserving parallelism for coarser builds.
- Added explicit validation that the raster step is finite and positive and the colour texel step is finite and non-negative before opening the pack. This prevents invalid zero/NaN values from reaching division and raster allocation paths.
- Static source review only. No tests, native mapbuilder build, pack generation, memory benchmark or game launch were run. Actual peak memory at 100 m and total build time remain unmeasured.


### 2026-12-26 — Reduce far-view LOD raster reduction overhead

- Audited the runtime far-view rebuild path (`far.lua`). The raster mip reducer visits every destination pixel at every coarser class/built/roof mip. It previously iterated the Lua hash table with `pairs(count)` to clear per-pixel class counters, despite each 2×2 source footprint containing at most four distinct classes. It now tracks the classes touched by the current footprint and clears only those entries. Vote counts, class priority tie-breaking, built-share averaging and built-weighted roof averaging are unchanged.
- Removed a duplicate identical `rawAt(x, y)` sample in the LOD seam-rim height pass. Replaced a per-node temporary direction table plus `ipairs` traversal with four direct neighbor samples. The same four positions are sampled in the same order and the same maximum height is selected.
- These changes target Lua allocation and table-iteration overhead during far-raster mip creation and mesh seam preparation; they do not change raster contents, mesh topology, LOD spacing, materials, or pack compatibility.
- Static source review only. No Lua execution, game launch, profiling capture, regression test or visual comparison was run; performance gains are expected from reduced interpreter work but remain unmeasured.


### 2026-12-26 — Far-view terrain sampling and landmark build optimization

A broader pass through `mod/lua/ge/extensions/e2r/far.lua` targeted the repeated work in the two largest CPU-side mesh preparation paths. The changes are grouped around preserving existing raster/mesh semantics while reducing duplicate lookups, sorting, square roots and short-lived Lua tables.

- **Fused elevation sampling:** added a shared `heightGrid()` interpolator and a `rasterHeight()` path that checks the class/no-data pixel and interpolates its elevation from the same transformed coordinates. `rasterHeightAt()` resolves the home/last/neighbor raster once and replaces the old `rasterAt() -> hasData() -> heightOf()` sequence for every terrain node, seam-rim sample and landmark base. The original exclusive class-pixel bounds and behavior when a covered pixel has no valid elevation are preserved; the interpolation and nearest-valid-node edge fallback remain the same.
- **Fused class/LOD sampling:** added `rasterClassAt()` so each quad resolves its source raster, validates the base no-data class and computes its selected mip pixel in one pass. This replaces the old raster search followed by a second `pixelOf()` lookup. The LOD mip index is cached per loaded raster and level, avoiding repeated logarithms for every visible quad. Mip selection, source priority and class aggregation are unchanged.
- **Bounded landmark selection:** replaced collect-all-then-sort-and-truncate with a fixed-size min-heap retaining only the best `LANDMARK_MAX` towers by the existing height/distance score. This changes candidate selection from sorting every visible tower to O(N log K), bounds temporary candidate storage at K, and preserves the same top-ranked set (ties remain equivalent to the prior unspecified sort order).
- **Cheaper landmark rejection and mesh construction:** squared-distance range and sightline checks now reject most candidates before computing square roots. The four rotated tower corners are held in scalar locals rather than allocating a corners array, four point tables, and a per-tower direction table; wall/window/top-face construction uses the same corner order and dimensions.
- **No terrain quality or format changes:** no DEM values, class pixels, LOD spacing, curvature, mesh topology, landmark ranking metric, materials, ZIP schema or runtime dependencies were intentionally changed.
- **Validation status:** static source review only. No Lua interpreter/game execution, regression tests, profiling capture, pack build or visual comparison was run. CPU and allocation improvements are reasoned from the removed work but remain unmeasured; in-game correctness and performance still need the user's test pass.


### 2026-12-26 — Reuse terrain samples across each far-LOD level build

- Audited the full `buildLevel()` hot path after fusing raster lookup and height interpolation. The initial vertex-height pass sampled the DEM once, but the hole-rim pass queried the same node again; skirt construction repeatedly sampled shared quarter-step edge points; and the normal/edge helpers could independently request the same out-of-grid terrain point.
- Added per-level raw-height and bent-height memoization on the exact quarter-step lattice used by this builder: full mesh nodes, half-step seam probes and quarter-step skirt probes. The initial height pass now populates the raw cache, so later seam work reuses the original DEM observation rather than reopening the raster lookup path. Adjacent skirt edges share cached terrain probes, and repeated curvature/drop placement is reused as well.
- Cache lifetime is strictly one `buildLevel()` invocation. It cannot retain stale data across camera moves, raster reloads or later rebuilds. Missing samples are cached explicitly, and the lattice key is integer-indexed relative to the level origin to avoid string allocation and floating-point string-key ambiguity.
- No DEM source selection, interpolation, coverage bounds, near-horizon drop, Earth curvature, normal difference rules, mesh topology, LOD spacing, materials, pack schema or offline behavior were intentionally changed. The memoization only avoids repeating identical coordinate queries within one level build.
- Static source review only. No Lua execution, game launch, regression test, profiling capture, pack build or visual comparison was run. Memory cost and actual frame-time reduction remain unmeasured.


### 2026-12-26 — Remove duplicate far-LOD skirt edge scans

- Continued the same far-level hot-path audit through the hole-rim skirt builder. Both textured and untextured skirt paths computed the lowest terrain along an edge twice, once for each endpoint, even though both calls used the exact same edge and therefore the exact same five terrain probes.
- Rewrote the depth expression using the identity `max(skirt, hp - lo, hq - lo) = max(skirt, max(hp, hq) - lo)`. Each skirt edge now scans its terrain profile once and applies the resulting shared depth to both endpoint vertices. The untextured path also no longer invokes the identical depth helper twice for the same wall.
- This preserves the prior shared-depth behavior, edge sample positions/order, minimum skirt depth, mesh winding and wall endpoints. Combined with the per-level sample cache above, repeated edge profiles also reuse their quarter-step terrain samples across neighboring skirts.
- Static source review only. No Lua execution, game launch, regression test, profiling capture, pack build or visual comparison was run; the reduction in helper/probe work and visual seam behavior remain unmeasured.


### 2026-12-26 — Inline far-LOD neighbor classification in rim and lift passes

- Removed the per-node `touches()` function and its up to eight function calls from the hole-rim pass. The four adjacent quad indices are now calculated once per grid node, with explicit row/column bounds, and the same indices feed the inside/outside tests.
- Replaced the four-iteration Lua loop in the textured-terrain lift pass with four direct neighbor reads. The same four quads are checked for hole-rim protection and their lift contributions are accumulated in the original order.
- These are allocation/call-overhead reductions in two full-grid passes. The rim still activates only where a node touches both a hole quad and a visible non-hole quad; the lift still uses the same four adjacent quads, the same count divisor, and the same rim suppression.
- No terrain samples, raster classes, lift values, normals, topology, LOD spacing, materials or pack/runtime formats were intentionally changed.
- Static source review only. No Lua execution, game launch, regression test, profiling capture, pack build or visual comparison was run. CPU savings and edge-case behavior still require in-game validation.


### 2026-12-26 — Reduce raised-terrain and mesh-band emission overhead

- Removed the per-quad `lower()` closure from the raised forest/town wall pass. Each of the four neighbor states is now evaluated inline with the same out-of-grid, missing-quad, relative-height and forest-class conditions. Existing edge orientation and wall endpoint heights are preserved.
- Reused the current mesh-band record (`activeSet`) during node emission. `mesh()` already resolves or creates the current band; `node()` and `tnode()` now take their vertex-reference maps from that resolved record instead of looking up `bands[band]` again. The active record is refreshed on every mesh request, so changing row bands cannot leave a stale reference.
- These changes target the dense raised-geometry path and repeated per-node mesh bookkeeping. They do not alter neighbor classification, vertex positions, normals, UVs, face winding, material assignment, band boundaries, or mesh topology.
- Static source review only. No Lua execution, game launch, regression test, profiling capture, pack build or visual comparison was run. Actual CPU and allocation savings remain unmeasured.


### 2026-12-26 — Avoid redundant lifted-height arrays and normal calculations

- The textured terrain lift pass now runs only when both textured quads and raised-coverage samples exist. A textured raster alone no longer forces a full-grid lift scan when there are no forest/building lift candidates.
- `HL` now aliases `H` until the first strictly positive computed lift. Only then is a lifted-height array materialized (seeded from the original heights); subsequent lifted samples are written into it. If all candidate lifts are zero, the original height array remains the only height array.
- Textured and untextured nodes now share the same cached normal table when `HL` and `H` are the same array. When actual terrain lift creates a distinct height array, the separate lifted-normal cache remains in use, preserving the correct gradients.
- Height values, lift attenuation near the camera, rim suppression, normal sampling, vertex positions and material/mesh topology are unchanged. The optimization removes work and allocations only in the no-effective-lift case; scenes with actual lift retain separate height and normal data.
- Static source review only. No Lua execution, game launch, regression test, profiling capture, pack build or visual comparison was run. Memory and CPU savings are not measured.


### 2026-12-26 — Measure far mesh upload/copy time separately

- Audited the final `ProceduralMesh:createMesh()` handoff. `spawnHidden()` passes a one-element mesh list whose mesh records contain Lua arrays of POINT, CORNER and UV values. The existing staging path explicitly drops `item.meshes` immediately after `createMesh()` with the comment that the engine has copied the arrays. This is the only in-repository evidence of the ownership contract; there is no local implementation or declaration of the engine API that would justify replacing those arrays with FFI buffers or reusing their storage.
- Kept the engine-facing table layout and synchronous call unchanged. Added separate cumulative, maximum and slowest-six timing for the `createMesh()` call (`meshMs`, `meshMax`, `meshTop`) to `M.status()`. Existing `spawnMs`/`spawnTop` still measure the complete object creation and submission path, so the two measurements can now distinguish engine mesh-copy/build cost from surrounding scene-tree work.
- No buffer pooling, FFI-array substitution, outer-list reuse, mesh merging or band-size changes were made: each would depend on undocumented engine behavior or alter the frame-budgeted submission lifecycle.
- Static source review only. No Lua execution, game launch, regression test or profiling capture was run. The new counters will provide the evidence needed to decide whether a future storage/API change is worth the compatibility risk.
### 2026-12-26 — Append far quad faces in one batch

- Continued the mesh-emission audit through the triangle-index writer. Every quad was emitted as two calls to `tri()`, and each call independently looked up the current face-array length before appending three corner references.
- Replaced the paired calls in ordinary quads, vertical walls and textured terrain skirts with one local face-array lookup and six sequential writes. Removed the now-unused `tri()` helper.
- Preserved the exact corner sequence for every surface: ordinary quad `(a,c,b)` then `(a,d,c)`; wall `(a,b,c)` then `(a,c,d)`; textured skirt `(A,B,C)` then `(A,C,D)`. No vertex, normal, UV, material, index value, winding, topology or face count changes are intended.
- This removes one helper call and one array-length lookup per quad pair, without changing the engine-facing array representation or `createMesh` ownership assumptions.
- Static source review only. No Lua execution, game launch, regression test, profiling capture, pack build or visual comparison was run. Actual CPU savings remain unmeasured.
### 2026-12-26 — Streamline far mesh finalization and submission order

- Audited the far-view mesh preparation and handoff from the level builder to the hidden-object spawn path. The engine-facing mesh arrays must retain their current vertex, normal, UV and face layouts, so this pass does not rewrite or deduplicate geometry buffers.
- Each terrain band now records material meshes in first-use order when they are created. Finalization walks that compact ordered list instead of hashing the material map with `pairs()`. The band list itself is emitted directly in monotonically assigned row-band order, removing the subsequent comparison sort.
- `finish()` retains the existing array path used by landmark parts, while terrain bands use the explicit material order. Empty meshes are still omitted and vertex/face totals are accumulated from the same arrays.
- Material grouping, band boundaries, mesh names, vertex/index order within each material, normals, UVs, winding, triangle counts, object positions, hidden-spawn/reveal lifecycle and the `createMesh({meshes})` API remain unchanged. No engine buffer ownership or copy assumptions were altered.
- Static source review only. No Lua execution, game launch, regression test, profiling capture, pack build or visual comparison was run. The reduction in hash traversal and sorting is expected to be small relative to geometry emission and `createMesh`; actual CPU/frame-time impact remains unmeasured.
### 2026-12-26 — Reduce far wall normal allocations

- Reworked the shared `wall()` emitter to allocate four position vectors but only one normal vector per wall, assigning that same immutable normal value to the four vertex-normal slots. Face corners and vertex indices remain unchanged.
- Added four immutable cardinal normal vectors for axis-aligned wall edges, which dominate the raised terrain grid. Those walls now reuse one of four shared vectors across meshes instead of allocating a normal object per edge. Arbitrary diagonal edges still receive a correctly calculated per-wall normal.
- `windowBand()` now creates its wall normal once and passes it to every glazing row. It also passes the already-computed edge length, avoiding a repeated square root for each window row.
- This affects building/forest side walls, terrain skirts built through `wall()`, and glazing bands. Textured terrain skirts emitted by `twall()` retain their separate UV-aware path. Positions, normal values, UVs, winding, face counts and topology are unchanged; only normal-object reuse and redundant edge-length work change.
- Static source review only. No Lua execution, game launch, regression test, profiling capture, pack build or visual comparison was run. Allocation and CPU savings are not measured.


### 2026-12-26 — Make the NextGen runtime installable through the existing `install.py` workflow

- Audited the current installer rather than introducing a second packaging path. The normal player-checkout fallback already takes the installed `earthng_planet.zip` as its baseline and overlays every file under `mod/`, excluding only generated country/map/far raster data and selected developer-only UI apps. The NextGen `far.lua` runtime is included by that overlay; the 100 m raster data and Python DEM builder are not.
- Strengthened `verify_archive_markers()`: a successful install now requires the exact runtime build ID, grass telemetry marker, far-view 100 m base step, five LOD levels, and the separate `createMesh()` timing telemetry. It also checks that the independently installed build-number HUD source displays the same build ID. This makes an incomplete/stale runtime package fail before it is reported as installed.
- Bumped the runtime build ID and in-game HUD from 0.084 to 0.085, synchronized with `install.py`.
- Documented the one-command source-checkout workflow in the README: close the game, update the checkout, run `python install.py`, then restart BeamNG. The installer keeps the existing planet ZIP as baseline, creates a backup and atomically replaces the installed ZIP.
- Important boundary: this workflow installs the NextGen Lua runtime and UI changes into the existing planet ZIP. It does not rebuild the standalone `EarthNG.exe` or replace its embedded Python DEM builder. New Python acquisition/sampling changes therefore require a separate builder rebuild before they affect newly generated map packs.
- No game launch, full pack build or automated test was run. Installer logic and file inclusion were reviewed statically; the first real installation and in-game smoke test remain for the user.


### 2026-12-26 — Add a reproducible Windows build for the NextGen standalone generator

- Audited the existing standalone-app pipeline. `earthng/prepare_app.py` already builds the Rust Windows shell, appends an embedded CPython 3.13 runtime, installs the pinned `requirements-fast.txt` wheels, and packages the Python builder source, `mod/`, and native Rust tools. Its source snapshot is taken from the committed Git ref through `prepare_release.source_snapshot()`; it does not require the private art/planet developer assets used by `build_mod.py`.
- Confirmed that the runtime source collector follows Python imports and file-launched builder scripts from `app_service.py`/the country pipeline. The NextGen Mapterhorn modules are dynamically imported by `country_fetch.py`, so the standalone runtime build must explicitly verify their presence rather than assume that a successful Rust link means the right Python code was packaged.
- Added `.github/workflows/nextgen-windows-app.yml`. It builds on Windows for pushes to `feature/nextgen-terrain` affecting the builder/runtime, and can also be started manually. It uploads `EarthNG.exe` and `EarthNG.json` as a 14-day Actions artifact.
- The workflow validates the appended runtime trailer and SHA-256, checks that the embedded `BUILD_INFO.json` names the exact workflow commit, and fails if the country builder or any of the key Mapterhorn DEM/PMTiles/classification/ground-filter/vertical-alignment modules are missing from the executable.
- Important workflow boundary: `install.py` still installs the Lua planet ZIP and UI apps; it cannot safely replace an arbitrary standalone EXE because the app may be installed anywhere and a running EXE cannot replace itself. The new workflow produces the correctly rebuilt EXE as a separate artifact. The user must replace the old `EarthNG.exe` with that artifact (or publish it as a versioned player release) before generating new maps. The existing app self-updater only downloads published versioned releases; it does not consume Actions artifacts.
- No Windows build has yet been confirmed in this environment. The first Actions run is the actual packaging check; no game launch or map-generation visual test was performed.


---

## 2026-12-26 — Architecture reset after visual A/B comparison

The user compared the current NextGen build with the previous/reference screenshot. The current build loses in distant scene readability: the reference shows more distant houses and better tree representation, and the old image is visually stronger overall. The current five-level far raster is therefore not an acceptable target.

### Upstream audit completed

Pinned reference:
- Repository: `TecnaGamer/BeamNG.Earth`
- Audited commit: `8c09ea1d64a49fd1f9ee9e0eda95ba7edce76d9b`
- Repository metadata reports MIT. Preserve the MIT copyright/licence notice for copied code. Dataset, imagery, model and texture rights remain separate and must be checked independently.

Confirmed source modules:
- Client Lua: `terrain.lua`, `terrainfiles.lua`, `terrainpatch.lua`, `farfield.lua`, `horizon.lua`, `geotile.lua`, `tileindex.lua`, `farcars.lua`, `plantstream.lua`, `groundcover.lua`.
- Server Python: `heightmap.py`, `farfield.py`, `farpvs.py`, `dem.py`, `dsmground.py`, `hrdem.py`, `genground.py`, plus related tile, texture, stream and cache modules.
- Native Rust/PyO3: `terrainblock.rs`, `farglobal.rs`, `farlocal.rs`, `fartex.rs`, `demtiles.rs` and related `earthfast` modules.

Architecture facts:
- Upstream far terrain is a dynamic quadtree, not a five-level geometry clipmap. Its server documentation describes local levels L0–L9, an 80 km default far radius, and optional line-of-sight horizon selection up to 1,500 km (L10).
- The near physics TerrainBlock and visible far/near mesh are separate systems in mesh mode.
- LOD transitions use grouped swaps, hysteresis, prefetch, visibility/PVS selection and bounded streaming budgets.
- The far landscape appearance includes classified ground, canopy/forest and built-up representations; distant object/vegetation systems must be audited independently from terrain mesh.
- Upstream `server/README.md` explicitly describes a companion server and protocol 4. A literal deployment of the whole upstream stack would violate EarthNG's no-companion-server runtime requirement.

### Integration decision

Port the upstream algorithms, client behaviour, data formats and required native kernels as a coherent system. Move server-side producers into EarthNG's existing offline country/map build and package their outputs locally. The game runtime must load and select local versioned assets; no separate server is required while driving. If a feature cannot be reproduced offline, it remains unported until an explicit equivalent exists.

### Prototype status

- Current `far.lua` (100 m base, five levels, ~100 km) is now classified as a rollback/prototype only, not the desired architecture.
- Mapterhorn adapters, DSM filter and vertical alignment remain candidates for reuse after direct upstream comparison.
- Installer currently excludes `earthng/planet/maps/` and `earthng/planet/far/` when overlaying repository `mod/` onto an installed planet ZIP. This creates a potential runtime/data-version mismatch and must be redesigned with explicit asset manifests and version checks.
- `BUILD 1` is only a prototype build marker, not a completed reference port.

### Next actions

1. Build a full dependency/entry-point map for upstream client, server and native terrain/far/object-LOD modules.
2. Trace EarthNG's current near terrain, far raster, object LOD, map export, pack manifest and installer path end to end.
3. Write a file-level port matrix with upstream revision/path, licence, EarthNG destination, dependency, offline replacement and acceptance check.
4. Replace the old clipmap plan with the reference quadtree/horizon/streaming architecture.
5. Start with a vertical-slice port for Switzerland/Alps: DEM -> near terrain -> far quadtree -> local packaged runtime -> preserved EarthNG roads/buildings/bridges.

No code from the upstream project has been copied into runtime yet. No executable was rebuilt and no BeamNG in-game test was run during this audit. `development` remains untouched.


---

## 2026-12-26 — First quadtree selector slice imported

Added `mod/lua/ge/extensions/e2r/far_quadtree.lua`, adapted from the pinned upstream `server/farfield.py` selection contract:
- 256 m L0 tile lattice; standard levels L0–L9 and optional horizon L10 roots.
- Reference K(L) refinement thresholds and exact near levels L-1/L-2.
- 25% refined-node hysteresis.
- Optional horizon-disc selection and per-node line-of-sight culling using the refraction-adjusted Earth radius.
- Deterministic output tile keys/order and a diagnostic coverage validator.

Added `earthng/test_far_quadtree.py` for single-coverage, near-level, hysteresis, horizon-culling and horizon-radius checks. The tests are authored but have not been run in this environment; no claim of passing tests is made.

Retained the upstream MIT licence at `third_party/beamng-earth/LICENSE`. The selector is a first isolated code slice, not yet wired into `e2r/far.lua`. It does not create meshes, textures, global geotiles, PVS, vegetation/object LOD or local-pack tile assets. The existing clipmap remains the active renderer until the reference-compatible producer and runtime are ready to switch atomically.

Next: port the geometry/error/skirt contract and offline tile builder; then implement a local-pack reader and wire the selector to real assets. Do not raise visibleDistance alone or claim horizon reach until tiles exist to fill it.


---

## 2026-12-26 — First quadtree tile geometry slice

Inspected the pinned upstream `server/farfield.py` geometry contract in detail:
- Local tiles use a fixed grid whose cells follow the alternating TerrainBlock `split45` diagonal pattern.
- Upstream computes a finer reference surface and measures the actual triangulated tile's vertical error against it; skirt depth is tied to this error.
- The upstream production path then passes sampled elevation/reference arrays into the native `far_local_mesh` kernel, which also handles adaptive RTIN simplification, normals, palette UVs, quantisation, sink depth and normal-space error.

Added `mod/lua/ge/extensions/e2r/far_quadtree_mesh.lua` as an isolated EarthNG-side first geometry slice:
- Emits a regular tile mesh in the existing `{verts, normals, uvs, faces, material}` shape consumed by the current far renderer's mesh submission path.
- Uses the upstream alternating split45 triangle layout.
- Samples vertex normals and an optional 2x finer reference surface; computes error against the actual triangulated surface, not the nearest vertex.
- Adds perimeter skirts with depth at least the measured geometric error and a configurable minimum.
- Exposes counts, height range, error and skirt depth for tests/telemetry.

Added `earthng/test_far_quadtree_mesh.py` for flat-mesh counts, skirts, nonlinear reference error, planar normals and invalid sample rejection.

Important boundary: this is not yet a full port of `earthfast.far_local_mesh`. It does not implement RTIN simplification, upstream quantisation/sink logic, palette texture generation, global Mercator tiles, clipped tile pieces or swap-group deltas. It is not connected to the active `far.lua` renderer. That integration stays deferred until the local-pack producer and tile lifecycle can be switched coherently.

Validation: static source review only. This environment has no Lua/LuaJIT runtime or `lupa`, so neither the selector nor mesh tests have been executed. No in-game render, pack build or visual comparison was performed. Stable `development` was not modified.


---

## 2026-12-26 — Adaptive RTIN kernel ported into EarthNG Rust

Audited upstream `native/earthfast/src/lib.rs::rtin_core` and `native/earthfast/src/farlocal.rs::far_local_mesh`. The important adaptive-mesh behaviour is a 4-8 RTIN hierarchy with each candidate triangle checked against every DEM lattice point it contains, then child error propagated to parent nodes to keep refinement crack-free.

Added `rust/crates/kernels/src/far_rtin.rs`:
- Adapted the upstream RTIN tree construction and true-error calculation.
- Returns counter-clockwise grid-index triangles, the piecewise-planar mesh surface evaluated at every input lattice point, and worst vertical deviation.
- Validates square `(2^k + 1)^2` grids, finite heights and non-negative finite error tolerance.
- Exposes a bounded C ABI entry point, `earthng_far_rtin`, for the Python/ctypes map builder.

Registered the module in `rust/crates/kernels/src/lib.rs` and added `Kernels.far_rtin()` to `earthng/native_tool.py`. The wrapper detects older native DLLs without the symbol and fails explicitly rather than silently using a different algorithm.

Added Rust unit tests for planar two-triangle output, adaptive refinement within the requested error, zero-tolerance full-grid refinement and invalid inputs. Updated the Windows unit workflow to install stable Rust and run `cargo test --manifest-path rust/Cargo.toml -p kernels` before Python tests.

Validation boundary: this environment has no Rust toolchain, so the crate and tests have not been compiled or run here. The CI workflow now performs that compilation on pushes. The RTIN function is not yet called by the country far-tile producer; full `far_local_mesh` assembly (normals, palette UV, height quantisation, normal-space error, sink, skirts and tile serialization) remains the next integration stage. No BeamNG in-game test was performed. Stable `development` remains untouched.


### RTIN far-local metric follow-up

Extended the Rust port with the upstream split45 surface sampler, normal-space LOD error metric and skirt-depth rule. These are exposed through bounded C ABI functions and Python `Kernels.far_normal_error()` / `Kernels.far_skirt_depth()` wrappers. Added Rust unit coverage for split45 sampling, steep-surface normal projection, skirt rules and the metric ABI.

The current native kernel now supplies adaptive triangles plus the two LOD metrics needed by the full local mesh assembler. Palette precision/UV generation, DEM quantisation, sink calculation, full vertex/normal assembly and producer integration are still pending. CI runs are queued for the current branch head; they have not reported a result yet.


## 2026-12-26 — Full local far-mesh assembly slice

Compared the Rust implementation against the pinned upstream `server/farfield.py::build_tile`, `native/earthfast/src/farlocal.rs::build` and `native/earthfast/src/farglobal.rs` helpers.

Added `rust/crates/kernels/src/far_mesh.rs`:
- Calls the adaptive RTIN kernel and remaps only referenced source vertices into a compact indexed mesh.
- Builds full-resolution DEM shading normals independently of simplified geometry.
- Reproduces palette UV and planar tile UV generation.
- Emits the four independent perimeter skirt runs used upstream, including their corner ownership and triangle winding.
- Computes vertical and normal-space error against the half-spacing reference grid.
- Supports optional height quantum rounding and optional sink measurement against the TerrainBlock lattice.
- Uses the upstream rounded mean-height origin and skirt-depth rule.

Added the bounded `earthng_far_local_mesh` C ABI and exposed it through `Kernels.far_local_mesh()` in `earthng/native_tool.py`. The Python wrapper returns compact NumPy arrays and mesh metrics, and accepts optional quantum and terrain-sink references.

Added Rust tests for flat and curved tiles, UV/normal array alignment, skirts, error metrics, quantisation, sink calculation and the C ABI. Buffer capacities are bounded before writing.

Remaining differences from the complete upstream path: adaptive vertex-budget retry (`fine_limit`), exact float16 palette-UV rounding, source image/colour-map texture generation, far-global clipped meshes and quadtree pack serialization are not implemented. Most importantly, `earthng-mapbuilder far` still writes the existing EGF1 raster and DDS products; it does not yet call this mesh builder. The active Lua clipmap is unchanged.

Validation: no local Rust compiler is available. GitHub Actions runs for the feature branch are still queued, so compilation and test success are not yet confirmed. No new pack was generated and no in-game render was performed. Stable `development` remains untouched.


## 2026-12-26 — Define versioned local quadtree far-tile serialization

Added `earthng/far_tile_pack.py` and `earthng/test_far_tile_pack.py` on `feature/nextgen-terrain`.

The serializer accepts the native `Kernels.far_local_mesh()` result and writes deterministic `EGFT` v1 binary tiles with a fixed little-endian layout for positions, normals, palette UVs, planar UVs and triangle indices. A versioned JSON manifest records tile coordinates/bounds, spacing, requested and observed error, skirt depth, TerrainBlock sink, geometry counts, payload size and SHA-256. The archive validator checks schema/version, unique tile identity, binary header, exact payload size and hashes.

Important boundary: this is a serialization primitive, not yet the map producer. `build_country._add_far` still creates the existing EGF1 raster products; no NextGen quadtree tile is being emitted into player packs, and no Lua reader exists. The active runtime is unchanged. The new tests are authored but have not been executed in this environment; Rust compilation and GitHub Actions results must be checked separately. Do not switch the renderer until DEM sampling, tile production, pack inclusion, Lua loading and installer version checks are integrated as one vertical slice.


## 2026-12-26 — Add offline DEM-to-quadtree tile producer

Extended `earthng/far_tile_pack.py` with `build_terrain_tile` and `build_and_append_terrain_tiles`. The producer samples the existing `fast_sources.Terrain` interface in projected coordinates, builds raw DEM, smoothed same-resolution, and smoothed half-spacing reference grids, then calls `Kernels.far_local_mesh()`. It serializes the result through the EGFT v1 writer and records projected bounds, spacing, requested/observed LOD errors, skirt depth, TerrainBlock sink, and the mesh's vertical `zOrigin`.

Added synthetic tests for the three sampling grids, spacing/origin propagation, archive round-trip, and rejection of non-finite DEM samples before invoking the native kernel.

Integration boundary remains explicit: `build_country` does not yet choose quadtree tile coverage or call this producer; its existing `_add_far` continues writing legacy EGF1 products. No Lua reader or installer schema gate exists yet, and active rendering remains unchanged. Tests are authored but not executed locally in this environment.


## 2026-12-26 — Add deterministic region coverage tile planning

Added `plan_coverage_tiles` and `plan_geographic_coverage` to `earthng/far_tile_pack.py`. The planner maps local projected coverage rectangles onto the same globally aligned 256 m quadtree lattice used by the Lua selector, deduplicates overlaps, produces deterministic row-major tile specs, derives a conservative per-level error target, and rejects invalid geometry or tile counts above the configured limit. Added tests for negative coordinates, boundary alignment, overlap deduplication, invalid boxes and tile-count caps.

Scope is deliberately bounded: the first country-wide plan is one configurable coarse LOD level (default L4, 4.096 km). Generating all fine levels for an entire country is not a viable static ZIP strategy. The planner is not yet invoked by `build_country`; per-region manifest namespaces, DEM-complete edge handling, producer integration and Lua loading are still required. Active EGF1 generation and runtime rendering remain unchanged. Tests are authored but not executed locally.


## 2026-12-26 — Wire opt-in NextGen far generation into country packs

Connected the region coverage planner and DEM producer to `build_country._region_end`. A country export can now opt in with `nextgen_far_level` (CLI: `--nextgen-far-level 0..9`). The default remains disabled, so existing country builds and EGF1 output are unchanged. The high-level `country_fetch.build_place(..., nextgen_far_level=4)` path forwards the same opt-in into both one-region and streaming whole-country jobs, validating the value before source acquisition.

For each exported region the builder:
- Plans one selected LOD against geographic region coverage, anchored to projected world coordinates (`Frame.cx/cy`) so regions in the same CRS share tile keys.
- Keeps only tiles with a complete DEM coverage halo of 3 × the 25 m despike grid spacing, covering the smoothing taps and despike neighbourhood.
- Samples the existing despiked DEM, builds adaptive native far meshes, and writes namespaced paths under `earthng/countries/<country-id>/far/v1/regions/<region-id>/`, avoiding collisions when multiple country packs are mounted.
- Adds a `farQuadtree` pointer, LOD, tile count and grid anchor to that region's existing manifest.
- Includes tile and sub-manifest bytes in resumable region-part records, so interrupted country exports can replay completed NextGen regions without rebuilding them.

The despiked terrain sampler now supports the same symmetric five-tap smoothing used for the far geometry surface. Tests cover country-builder opt-in output, per-region pack validation, namespaced archives, projected-world anchoring and saved-part replay.

This is still an offline producer/export vertical slice, not an in-game feature: no Lua EGFT reader, runtime quadtree selection hookup, asset manifest gate or installer switch exists yet. The active renderer and default country build remain unchanged. The native kernel is required for opt-in generation. Tests are authored; check the current GitHub Actions run before treating them as passed.


## 2026-12-26 — Add LuaJIT EGFT v1 binary reader

Added `mod/lua/ge/extensions/e2r/far_tile_pack.lua`. It validates the EGFT v1 header, flags, signed quadtree keys, bounded vertex/triangle counts, exact payload length, finite vertex/normal/UV arrays and every triangle index before exposing FFI arrays. It resolves country-scoped manifest/tile paths from the existing region descriptor and provides mounted-file readers for the manifest and individual tiles. Region IDs are validated before they are used in paths.

Added Lupa/LuaJIT tests using synthetic little-endian EGFT bytes: array decoding, negative tile coordinates, invalid versions, trailing data, invalid indices, country-scoped paths and path-traversal rejection. Updated the quadtree selector's status comment.

This is a decoder and file-access primitive only. It is not yet called by `far_quadtree.lua`, does not create `ProceduralMesh` objects, and does not replace the active `far.lua` raster renderer. The next runtime slice must connect manifest indexing, camera-space tile keys (including `gridAnchor`), tile cache/stream budgets, material/UV selection, and atomic mesh swaps before activation.
