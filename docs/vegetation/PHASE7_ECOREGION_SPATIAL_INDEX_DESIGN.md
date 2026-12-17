# Phase 7 — Offline ecoregion spatial index design

Date: 2026-12-17  
Branch: `feature/earthng-1.3-radar`  
Status: design and benchmark plan; no runtime integration authorized.

## 1. Decision to solve

The official RESOLVE 2017 source extraction contains 847 GeoJSON features (846 terrestrial ecoregions plus the Rock and Ice sentinel), approximately 15.15 million vertices and about 555 MB of GeoJSON. The source validator found 281 geometries flagged as topologically invalid. These are source diagnostics, not downloader failures. The original source must remain immutable and attributable under CC BY 4.0.

The game needs a local lookup from longitude/latitude to an ecoregion identifier. It must:
- work with the network disconnected;
- avoid HTTP, RESOLVE, OSM or API access at runtime;
- avoid loading/parsing the 555 MB source file in the game;
- return an explicit unresolved result for ocean, missing coverage, ambiguous boundaries or invalid data;
- preserve enough boundary fidelity for the existing coordinate/climate sampling scale;
- have bounded memory, lookup time and packaged size;
- preserve provenance, source version, license and checksums.

An ecoregion ID is geographic context only. It must not directly select a species, habitat or mesh.

## 2. Input evidence and unresolved risks

- Raw source: official RESOLVE 2017 FeatureServer GeoJSON, original geometry retained.
- Source metrics from the successful extraction: 847 features, 15,149,590 vertices, approximately 555 MB.
- 281 source features fail Shapely topology validity. Their validity reasons and the 12 anchor-point results still need to be reviewed from the completed source audit artifact.
- The 12 anchor coordinates and expected ECO_ID values are defined in `earthng/vegetation_ecoregion_audit.py`; the source audit uses the same coordinate literals.
- Antimeridian-crossing rings, multipart islands, holes, polar geometry, source winding and boundary overlaps need explicit handling.
- No source geometry may be silently repaired and written back. Any repair is a derived diagnostic/build representation and must be recorded.

## 3. Candidate representations

### A. Simplified vector polygons with a coarse spatial bucket index

Store each ecoregion geometry once in a compact binary or line-oriented build format. Build a coarse global bucket grid (for example 5° or 10° cells) whose entries reference only the polygon IDs whose bounding boxes intersect the bucket. At runtime:
1. Convert lon/lat to a bucket key.
2. Retrieve its short candidate-ID list.
3. Run point-in-polygon against only those candidate geometries.
4. Return one ECO_ID only when exactly one unambiguous polygon covers the point; otherwise return a reason-coded unresolved result.

Advantages:
- Exact point-in-polygon semantics against the derived vector geometry.
- Compact candidate lists; geometry is not duplicated into every bucket.
- Resolution can be adjusted by simplification tolerance.
- Good fit for an isolated Lua lookup module.

Risks:
- Runtime point-in-polygon and binary decoding must be implemented carefully in Lua.
- Simplification may move boundaries; topology repair and antimeridian handling must be validated.
- A global polygon can still contain many vertices, so candidate count alone does not guarantee low lookup time.
- Binary format must be versioned and validated against truncation/corruption.

### B. Tiled raster ECO_ID grid

Precompute a global raster where each cell stores an ECO_ID or a reserved unresolved value. Runtime lookup becomes a simple cell read.

Advantages:
- Predictable constant-time lookup.
- Simple runtime code and compact integer encoding.
- No polygon parser or point-in-polygon implementation in Lua.

Risks:
- Boundary precision is quantized by cell size.
- Fine global resolution can produce a large data package and memory footprint.
- A raster cell may conceal narrow ecoregions, islands, coastal boundaries and small habitat mosaics.
- Need a clear rule for cell-center assignment, partial coverage and ambiguous cells.

### C. Hierarchical raster / vector hybrid

Use a coarse global raster or bucket grid to identify likely ECO_ID candidates, then perform exact point-in-polygon against compact local vector fragments only near boundaries or in high-complexity regions.

Advantages:
- Fast common-case lookup and better boundary precision.
- Potentially avoids carrying every original vertex into the runtime package.

Risks:
- More complex builder and runtime format.
- Requires measurable evidence that the hybrid is materially smaller/faster than the vector bucket design.
- Boundary fallback must be deterministic and offline.

## 4. Recommended benchmark sequence

Do not choose a representation by intuition. Benchmark all viable candidates against the same source snapshot and anchor set.

### Step 1 — Source audit gate

Before building a runtime dataset:
- inspect invalidity reason distribution from `audit_ecoregion_source.py`;
- classify invalid features by reason and geography;
- compare raw-valid and diagnostic-repaired point coverage at all 12 anchors;
- record expected ECO_ID, raw match, repaired-only match, overlap/ambiguity and distance-to-boundary where measurable;
- verify antimeridian and polar handling;
- keep source GeoJSON byte-identical.

A repaired-only anchor match is not automatically acceptable. It must be documented as a source topology issue and must not silently become a runtime assignment.

### Step 2 — Vector simplification experiments

Generate separate derived candidates at angular tolerances equivalent to approximately:
- 100 m;
- 250 m;
- 500 m;
- 1,000 m.

The conversion from metres to angular tolerance must account for latitude; a single degrees-to-metres constant is not valid globally. Use a geodesic-aware or projected/local metric approach, or explicitly document the approximation and its error bounds.

For each candidate, record:
- output bytes and compression ratio;
- feature and ring counts;
- vertex count and reduction ratio;
- invalid/empty geometry count after derivation;
- maximum and percentile boundary displacement;
- anchor ECO_ID agreement;
- candidate counts per bucket at 5°, 2°, 1° and 0.5° bucket sizes;
- median, p95 and worst-case candidate count;
- estimated runtime memory after decoding.

Preserve holes and multipart components. Do not dissolve distinct ECO_IDs. Do not assume topology-preserving simplification alone resolves all source defects.

### Step 3 — Raster experiments

Benchmark at several cell sizes, initially 1 km, 2 km and 5 km nominal spacing. Use an equal-area or geodesically appropriate global grid; a constant angular cell does not represent a constant ground distance.

Record:
- dimensions and encoded bytes at 16-bit and any justified smaller integer representation;
- unresolved/ocean cell proportion;
- anchor agreement;
- boundary disagreement against vector reference on a stratified sample;
- narrow-region and island preservation;
- build time and runtime random-access cost.

No lossy cell assignment may be described as exact point-in-polygon. If a cell overlaps multiple ecoregions or is too close to a boundary, mark it ambiguous and use a vector fallback or unresolved status.

### Step 4 — Hybrid comparison

Only benchmark the hybrid if the raster or vector candidates show a measurable weakness. Record the added complexity and whether it improves package size, lookup latency or boundary accuracy enough to justify it.

## 5. Runtime contract

The eventual runtime provider should expose a narrow contract, conceptually:

- `lookup(lon, lat) -> {status='resolved', ecoregionId, sourceVersion, method}`
- `lookup(lon, lat) -> {status='unresolved', reason='outside_coverage'|'ambiguous_boundary'|'invalid_cell'|'dataset_unavailable'}`

Rules:
- No fallback from missing polygon coverage to longitude, continent, climate class, city anchors or nearest reference point.
- No implicit selection of a community or habitat from ECO_ID alone.
- No network code or URL in runtime modules.
- Validate dataset magic, schema version, byte length and checksum before accepting it.
- Cache only bounded lookup results; never grow an unbounded per-coordinate cache.
- Keep the provider isolated from `generator.lua` until the offline dataset and tests are accepted.
- Do not add captured locals to the large `generator.lua` `build()` function; LuaJIT upvalue headroom is limited.

## 6. Required correctness and performance tests

Build-time tests:
- source feature count and expected terrestrial ID coverage;
- deterministic output for identical source/config;
- checksum and metadata manifest;
- antimeridian, holes, multipolygons, islands, invalid source geometry and Rock and Ice sentinel;
- raw-source immutability;
- simplification displacement thresholds;
- no duplicate or missing ECO_ID references in bucket tables.

Runtime/provider tests:
- all 12 Phase 4 anchors;
- points just inside/outside sampled boundaries;
- ocean and no-coverage points;
- ambiguous shared boundaries;
- malformed/truncated dataset;
- source-version mismatch;
- repeated lookup determinism;
- bounded cache behavior;
- lookup latency and peak memory on representative dense and sparse regions.

Offline in-game test:
1. Install the generated local dataset.
2. Disable network access before starting BeamNG.
3. Start the game and load a location.
4. Verify the provider initializes without network access.
5. Verify representative land and ocean lookups.
6. Verify existing vegetation generation remains unchanged while the provider is still isolated.
7. Confirm no request, DNS lookup or network dependency is required.

## 7. Acceptance gates

Do not proceed to runtime integration until all are true:
- the source audit artifact is available and its 12 anchors are reviewed;
- invalid geometry reasons and repair-only cases are documented;
- at least one representation meets the agreed size, memory, latency and boundary-error budgets;
- builder output is deterministic, checksummed and licensed/attributed;
- offline provider tests pass;
- current CI is green;
- a separate integration proposal names exact files, activation gates, fallback behavior and rollback steps.

No change to `generator.lua`, current diagnostic vegetation mix, species assignments or spawn weights is part of this design task.


### Lua index directory and candidate-list integrity

The Lua coarse-index reader requires the feature metadata array to be dense and in exact zero-based source-index order (`features[n].i == n - 1`). Per-tile and global candidate arrays must be dense, unique, strictly increasing nonnegative integer feature indices within the feature count. Sparse arrays, extra non-array keys, duplicates and reordered candidates fail closed instead of being silently truncated by `ipairs` or normalized into an accidental result.


The Lua reader now additionally requires tile keys to be canonical nonnegative decimal `x,y` coordinates (no leading zeros or alternate spellings), and rejects any tile/global candidate list that contains an `ECO_ID=0` sentinel row. Candidate lists must be dense, strictly increasing and duplicate-free. The exact-geometry reader independently enforces the same sorted-unique contract and reports an unresolved artifact mismatch if a candidate has no EGR1 record.
