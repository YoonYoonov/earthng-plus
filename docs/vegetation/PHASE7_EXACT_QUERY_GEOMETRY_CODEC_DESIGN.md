# Phase 7 — exact RESOLVE point-query geometry codec design

Date: 2026-12-17

## Status

Offline artifact writer/reader implementations and standalone LuaJIT prototypes now exist: the EGR1 geometry builder/reader, source-bound coarse-index builder/reader, resolver facade, streaming SHA-256, local-file loader and optional unpacked-artifact installer. **No EGR1/index artifacts or GEOS corpus have been generated in this implementation phase.** The loader is not invoked by the game and is not connected to the habitat provider or `generator.lua`. Exactness, Lua/GEOS parity, SHA-256 runtime behavior, VFS real-path resolution, file-handle behavior, performance and in-game memory remain unverified.

## Inputs and constraints

- Source: official RESOLVE 2017 GeoJSON, 847 features, 846 terrestrial ecoregions plus Rock and Ice sentinel, 15,149,590 vertices, 555,137,604 bytes, EPSG:4326.
- Source SHA256: `05911d6b9108354c5a25a8153bbacd77a3d852b16597148ebc5ba6580e62bbc3`.
- 281 invalid geometries total: 211 nested shells and 70 ring self-intersections. The non-terrestrial Rock and Ice sentinel (ECO_ID 0) is excluded from vegetation assignment; its invalid geometry is not repaired.
- The other 280 invalid terrestrial features were streamed through GEOS `make_valid` for diagnostics only. Outputs were formally valid, but coverage deltas and component counts are too large to approve blanket normalization: 47,474 polygon components, maximum 5,311 in one feature, 11 features over 1,000 components, 79 features with planar area delta below -1 degree² and 12 below -10 degree².
- Runtime is offline. No OSM/RESOLVE/API/network calls, no 555 MB GeoJSON parsing, and no runtime geometry repair.
- Ecoregion lookup occurs once per tile/build context, never per plant or vertex.
- Runtime must remain LuaJIT/BeamNG compatible; do not assume Lua 5.3 `string.pack`, `string.unpack`, a zlib binding, or third-party geometry libraries are present.
- The versioned coarse tile index is only a candidate filter. It is not a point-in-polygon result; exact assignment requires the EGR1 reader and an accepted geometry record.

## Candidate runtime architecture

Separate three data layers:

1. **Immutable source manifest** — source URL, license/attribution, source SHA256, feature IDs, ECO_ID/name and original validity diagnostics. Never rewritten by the build.
2. **Coarse candidate index** — the current builder emits a configurable geographic tile-to-feature candidate index (default 5°). It narrows the candidate set but cannot assign an ECO_ID.
3. **Exact geometry payload** — a versioned derived artifact containing only accepted terrestrial geometries and enough metadata to perform exact point-in-polygon tests. It records source SHA256, builder version, geometry engine/version, coordinate quantization, topology policy and per-feature diagnostics.

The runtime resolver must return one of: exact ECO_ID, no match, or ambiguous. It must not choose the first candidate when multiple polygons cover a point. ECO_ID 0 / Rock and Ice is never a vegetation result. If the geometry payload is missing, invalid, incompatible, or a feature's topology policy is unresolved, the resolver fails closed and leaves existing vegetation behavior unchanged.

## Geometry representation prototype

Prototype an integer-coordinate binary payload rather than shipping verbose GeoJSON or materializing 15 million coordinate pairs as Lua tables.

- The first prototype used signed integer microdegrees (1e-6 degree), but this was too coarse: a 1e-7-degree source edge could collapse. The codec prototype has therefore been revised to picodegree scaling (1e-12 degree) using integer deltas represented as varints. Absolute WGS84 coordinates and the largest possible longitude delta remain below 2^53, so they are exactly representable in LuaJIT's double-number model. Quantization error is bounded by 0.5e-12 degree per axis; this is a design estimate, not yet validated against the full source. Feature bounding boxes remain IEEE-754 doubles.
- Preserve polygon/ring hierarchy: feature → polygon → rings → coordinate sequence. Ring role (outer vs hole) remains explicit; do not flatten away holes or islands. Only finite 2D longitude/latitude coordinates are accepted, and the encoded ordinates are rounded to picodegrees.
- Encode coordinate deltas with a deterministic signed-integer encoding. The EGR1 fixed header contains magic, format version, record count and source fingerprint; coordinate scale and record layout are defined by the versioned codec.
- Keep a feature directory with byte offsets/lengths and quantized bounding boxes. The EGR1 header is 42 bytes (magic, version, terrestrial record count and source SHA-256); the coordinate scale and record layout are defined by the versioned codec, not stored as additional header fields. The coarse tile index points to source feature indices; the runtime reads only candidate payloads through a random-access source.
- Do not require runtime decompression unless the exact BeamNG Lua runtime exposes and verifies a compatible decoder. Compression can be benchmarked as an optional build/download layer, not a runtime dependency.
- Use bounded decoded-feature caching. The Lua reader now has configurable hard-capped LRU entry, point and record-byte limits; these are defensive ceilings, not performance measurements. Never cache the full geometry collection as nested Lua tables.
- The current loader prototype resolves a local real path and uses binary `io.open`/seek/read; if that API is unavailable or unsuitable in the game VM, one-file-per-region or one-file-per-shard packaging remains a contingency to evaluate.

This remains an unverified prototype format. The default codec API rejects collapsed edges/rings, but the artifact builder opts into an audit-preserving encoding mode so a representable ring that collapses during quantization can remain in EGR1 with an explicit non-queryable decision. The builder decodes each record and validates the actual quantized geometry with Shapely/GEOS; source-invalid, quantization-invalid and antimeridian-crossing records are retained for audit but excluded from exact queries. Picodegree precision does not prove that no source edge or topology changes. Full-source artifact generation, Lua/GEOS parity, peak Lua heap, cold/warm latency and deterministic repeat builds remain unverified.

## Exact point-in-polygon semantics

- The Lua prototype uses ray-crossing/even-odd containment with explicit outer-ring and hole handling. It has not yet been validated against independent GEOS results across the generated corpus.
- Boundary-near points are not assigned by arbitrary candidate order. The resolver reports `ambiguous` when any accepted geometry boundary is within `1e-12` degrees; the exact tolerance and shared-border behavior still require GEOS corpus validation.
- Preserve holes, islands, multipart features and disjoint components.
- Handle antimeridian-crossing rings explicitly. The current policy records source and decoded-EGR1 antimeridian flags independently and retains affected records as non-queryable. No splitting or unwrapping is implemented; the coarse index keeps a conservative global candidate path, but the exact reader does not assign those features.
- Do not simplify geometry in the first exactness prototype. Simplification can only be evaluated later as a separately measured approximation with an error bound and anchor/boundary regression suite.
- A feature with large component counts or unresolved topology must not be discarded silently. It either passes exact-query tests or remains unavailable for assignment.

## Build pipeline and memory

The 555 MB source expands to roughly 3 GB RSS when loaded as a complete Python JSON object in the earlier benchmark. The audit demonstrated that individual GeoJSON features can be decoded and processed sequentially. The exact-geometry builder must therefore:

- stream the FeatureCollection one feature at a time;
- emit each feature's derived geometry and diagnostics incrementally to temporary outputs;
- use atomic finalization and a manifest checksum;
- avoid holding all GEOS geometries in memory;
- run in a controlled offline build environment; do not require the game runtime to download or parse the source GeoJSON;
- preserve source artifacts unchanged and retain the generated artifact with source/version provenance.

A failed feature build must not leave a partially valid artifact that runtime could load.

## Required tests before runtime integration

1. Reproduce the 12 known anchor ECO_ID matches and verify exactly one result per anchor.
2. Compare randomized points against GEOS/Shapely on the same accepted geometry artifact.
3. Add points on outer boundaries, hole boundaries, island boundaries, shared borders and just to either side of each boundary.
4. Add antimeridian, polar, tiny-island, multipart and disjoint-component cases.
5. Verify the sentinel is excluded and no point resolves to ECO_ID 0.
6. Verify all features have valid offsets, lengths, ring closure, coordinate ranges and checksums; reject truncation/corruption/version mismatch.
7. Test deterministic output across repeated builds.
8. Benchmark worst-case candidate features, including the 1.18-million-vertex source feature and repaired features with more than 1,000 components.
9. Measure LuaJIT decode time, exact lookup median/p95, cache hit/miss, peak memory and world startup/tile generation in-game.

## Performance and release gates

- Target: no more than 2% warm tile median/p95 regression and no material time-to-usable-world regression. This is a target, not a measured result.
- Feature default remains off until exactness, runtime performance, memory and in-game validation pass.
- Do not connect this provider to `vegetation_context.lua` until the standalone codec and resolver pass their independent tests.
- Do not edit `generator.lua` until the user-approved integration gate is explicitly reopened.

## Immediate next implementation step

Next, perform the first targeted BeamNG smoke check of the optional unpacked package, VFS real-path resolution, binary seek/read, and SHA-256 against a known digest. Then validate the Lua readers against the Python/GEOS reference using anchor, boundary, corruption and randomized fixtures. Keep generator integration disabled until exactness, memory, latency and in-game gates pass.


## Streaming artifact builder implementation (2026-12-17)

The build-time prototype now has a concrete artifact-writing path:

```bash
python earthng/build_ecoregions.py --output out/ecoregions/resolve_2017.geojson
python earthng/build_ecoregion_geometry.py out/ecoregions/resolve_2017.geojson --output-dir out/ecoregions/geometry
python earthng/build_ecoregion_index.py out/ecoregions/resolve_2017.geojson --output out/ecoregions/index.json --tile-degrees 1
```

The first command is an authoring-time source fetch. It must not be called by the game. The latter two commands consume the preserved source offline.

### Geometry artifact

- `build_ecoregion_geometry.py --output-dir` streams the FeatureCollection one feature at a time and writes `resolve_2017.geometry.bin` plus a JSON manifest.
- Binary header: `EGR1`, big-endian uint16 format version, big-endian uint32 terrestrial record count, and the 32-byte SHA-256 digest of the exact source GeoJSON (42 bytes total).
- The integer-delta feature codec retains polygon/ring ordering without simplification or topology repair. Stored 2D coordinates are quantized to picodegrees; the exact transformation is declared in source provenance.
- Each manifest record stores original FeatureCollection index, ECO_ID, source metadata, byte offset/length, quantized bounds, source validity, quantized validity, source and encoded antimeridian flags, rejection reasons and `topologyAccepted`. Acceptance requires valid source topology, valid non-empty quantized topology, and no antimeridian crossing in either representation. This is a build-time GEOS gate, not certification of Lua/runtime query correctness.
- ECO_ID 0 / Rock and Ice is excluded from the geometry records.
- Source-invalid, quantization-invalid and antimeridian-crossing terrestrial records are preserved in the binary and manifest for audit, but marked `topologyAccepted: false`. The exact resolver must never run point-in-polygon against these records. This intentionally creates no guessed coverage for unsupported topology.
- The builder records Shapely version, coordinate scale, source hash, artifact hash, attribution and license. It re-hashes the source after streaming and aborts if the input changed during the build.
- Temporary files are used and final artifacts are replaced only after the stream and manifest have been completed. Runtime must require both files and verify their hashes/header before use.

### Coarse candidate index

`build_ecoregion_index.py` now accepts a feature iterable as well as the existing in-memory FeatureCollection API. Its CLI uses the shared streaming GeoJSON reader, retaining only feature metadata and the bounded candidate buckets rather than materializing the full 555 MB source as a multi-gigabyte Python object. ECO_ID 0 remains in the feature metadata for source-index alignment but is never added to vegetation candidate buckets.

### Remaining gates

This is a build-artifact and Lua-reader prototype, not a production ecological provider. EGR1 decoding, point-in-polygon, hole handling, boundary ambiguity, candidate filtering, random-access loading and streaming SHA-256 have implementation code, but no artifact or corpus has been generated in this implementation phase and no Lua/GEOS parity has been demonstrated. Source-invalid, quantization-invalid and antimeridian-crossing records remain unavailable rather than receiving guessed coverage. Anchor/boundary regression, decoder parity, actual BeamNG VFS/file/hash behavior, memory/latency and offline game validation remain outstanding.

No tests, benchmarks, source downloads, CI workflows or BeamNG runs were executed for this implementation.


## Standalone LuaJIT reader prototype (2026-12-17)

Added `mod/lua/ge/extensions/e2r/ecoregion_geometry.lua`. It accepts an already-loaded binary string, the decoded JSON manifest table, and a caller-provided SHA-256 function:

```lua
local geometry = require('ge/extensions/e2r/ecoregion_geometry')
local reader, err = geometry.new(binaryBytes, manifestTable, sha256Function)
if not reader then
  -- Keep the existing vegetation path unchanged.
  return nil, err
end

-- candidatesAt() is the coarse index lookup for this tile/point.
local result = reader:resolve(longitude, latitude, candidatesAt(longitude, latitude))
```

The SHA-256 callback is mandatory. The module checks the complete artifact digest against `manifest.geometryFileSha256`, file size, EGR1 magic/version, source fingerprint in the binary header, directory count, per-record identity, offsets, payload lengths and record bounds before trusting a candidate record. This keeps cryptographic hashing outside the module until a supported BeamNG hashing API or a vetted pure-Lua implementation is selected.

The reader decodes only candidate feature payloads. It validates varints, zig-zag deltas, exact-integer bounds, WGS84 coordinate ranges, ring closure and trailing bytes. Point-in-polygon evaluates polygon components and holes; a point within the `1e-12` degree boundary tolerance is reported as ambiguous. This behavior is implemented but not yet shown to match GEOS across the full corpus. Results are:
- `resolved` with ECO_ID and source feature index for exactly one interior match;
- `no_match` when no accepted candidate contains the point;
- `ambiguous` for a boundary point or multiple matching features;
- `unresolved` for corrupt/missing/incompatible data or unsupported geometry semantics.

Only manifest rows explicitly marked `topologyAccepted: true` are considered. A candidate list is mandatory; the reader will not silently scan every polygon. Antimeridian-crossing rings are retained for audit but marked non-queryable by the builder, so the exact reader skips them. The coarse index's global fallback remains conservative without allowing an unsupported feature to block unrelated queries. The Lua reader validates the full manifest directory, topology decisions and reason fields before accepting the source.

### Deliberate limitations and integration gates

- The core geometry module does not parse JSON or build the coarse index. A separate local asset-loader prototype reads bounded JSON manifests, verifies the index, opens the geometry artifact with random access, and supplies a streaming SHA-256 callback. Its BeamNG VFS and file-I/O behavior is still unverified.
- It does not implement antimeridian unwrapping, polar spherical topology or a formally robust exact-predicate kernel. It has a bounded decoded-feature LRU cache. The boundary epsilon and floating-point ray-crossing implementation remain provisional; no GEOS-equivalence claim is made.
- The 1e-12-degree integer codec and floating point ray crossing still require independent GEOS parity checks, especially near boundaries and tiny features.
- The EGR1 reader and local asset loader are not connected to the habitat context provider or generator. File loading and hashing adapters exist as code, but their behavior and startup budget have not been established in BeamNG.
- No tests, benchmarks, artifact builds, CI workflows or BeamNG runs were executed.

- Constructor validation also rejects non-finite/out-of-range directory numbers, invalid ECO_ID/feature-index widths, inverted bounds, and directory entries outside the binary payload.


## Lua coarse-index reader and resolver facade (2026-12-17)

Added two small runtime-independent modules:

- `mod/lua/ge/extensions/e2r/ecoregion_index.lua` validates dense source-ordered feature rows, WGS84 bounds, grid dimensions, canonical tile keys, and dense sorted-unique candidate references while excluding ECO_ID 0. It copies validated rows and candidate arrays into private reader state. `candidatesAt(longitude, latitude)` reproduces the Python builder's tile convention, clamps the +180/+90 outer edges into the final tile, merges global fallback features and returns sorted zero-based source feature indices.
- `mod/lua/ge/extensions/e2r/ecoregion_resolver.lua` composes the coarse index with the EGR1 exact reader. It only sends the bounded tile candidate set to exact geometry and cross-checks the returned ECO_ID against the corresponding coarse feature row before returning a resolved result.

Caller shape after the application has loaded and verified the files and parsed the index/manifest:

```lua
local indexReader = require('ge/extensions/e2r/ecoregion_index')
local geometryReader = require('ge/extensions/e2r/ecoregion_geometry')
local resolverModule = require('ge/extensions/e2r/ecoregion_resolver')

local index = assert(indexReader.new(indexTable, rawIndexJson, indexManifestTable, sha256Function))
local geometry = assert(geometryReader.new(binaryBytes, manifestTable, sha256Function))
local resolver = assert(resolverModule.new(index, geometry))
local result = resolver:resolve(longitude, latitude)
```

The modules deliberately do not load files, parse JSON or provide SHA-256. Their inputs must be loaded from a trusted local artifact package by a future adapter. Candidate index feature IDs are zero-based source feature indices; the geometry manifest uses the same IDs. A malformed index or mismatched exact result fails closed.

### Remaining gates

The Lua index/geometry composition, asset loader and streaming hash have not been executed in BeamNG. They still need parity checks against Python `candidates_at`, GEOS point-in-polygon comparisons, boundary and antimeridian fixtures, malformed-artifact fixtures, memory/latency measurements and an in-game check of VFS path resolution, binary file seek/read and SHA-256. No generator integration or spawn behavior change was made. No tests, benchmarks, artifact builds, corpus generation, CI workflows or BeamNG runs were executed in this implementation phase.


### Source-snapshot binding for the coarse index

The index builder now writes `index.json` plus `index.json.manifest.json`. The index embeds the SHA-256 of the exact source GeoJSON; its sidecar records the index byte length/hash, source hash, tile size and feature count. Candidate coverage expands quantized feature bounds by the exact reader epsilon before tile assignment. The CLI hashes the source before and after the streaming pass and aborts if the input changed during indexing.

The Lua index reader now requires the original JSON bytes, parsed sidecar manifest and SHA-256 callback. It verifies the raw index digest and confirms the embedded source digest matches the sidecar. The exact geometry reader exposes the source digest it already verified; the resolver facade refuses to compose the two readers unless both artifacts identify the same source snapshot. This prevents a stale coarse index from silently filtering candidates for a different geometry build.

Updated index-reader call:

```lua
local index = assert(indexReader.new(indexTable, rawIndexJson, indexManifestTable, sha256Function))
```

All artifacts still need to be loaded and parsed by a caller. The two sidecar files are integrity metadata, not signatures: source authenticity and trusted packaging remain external responsibilities.


### Build command output

The index command now emits both the requested index JSON and a sibling `<output>.manifest.json`. The latter binds the raw index bytes to their SHA-256, byte length, tile size, feature count and source GeoJSON SHA-256. The index embeds the same source digest. The Lua reader requires both artifacts and the original JSON bytes, and the resolver facade verifies that the coarse index and EGR1 geometry were built from the same source snapshot.


### Random-access geometry source contract

The EGR1 reader now accepts either the earlier in-memory byte string or a random-access source object:

```lua
local geometrySource = {
  size = fileSizeBytes,
  readAt = function(self, zeroBasedOffset, byteCount)
    -- Return exactly byteCount bytes from the local artifact, or nil on failure.
  end,
}
local function sha256(source)
  -- Stream the complete source through a vetted hash implementation.
  -- Return the lowercase 64-character hexadecimal digest.
end

local geometry = assert(geometryReader.new(geometrySource, geometryManifest, sha256))
```

For a source object, the SHA-256 callback receives that object and must hash the complete file incrementally; it must not materialize the full geometry artifact in a Lua string. Exact queries then call `readAt` only for the candidate feature records. The adapter must guarantee stable file contents between integrity verification and later reads (for example, immutable packaged assets or a held read-only file handle). If the artifact can change after hashing, this interface alone cannot prevent a time-of-check/time-of-use mismatch.

This is the preferred integration shape because the geometry artifact can be very large. It avoids requiring the full binary payload to occupy one LuaJIT string. A local loader and incremental SHA-256 implementation now exist, but actual BeamNG seek/read and hashing behavior remains to be verified in-game.


### Coordinate-bounded decoded-geometry LRU cache

The EGR1 reader now keeps a small LRU of successfully decoded, topology-accepted candidate geometries. The default limits are 64 features and 250,000 coordinate entries; hard configuration ceilings are 128 features and 500,000 coordinates. Both limits can be reduced or disabled by passing a fourth constructor argument:

```lua
local geometry = assert(geometryReader.new(source, manifest, sha256Function, {
  maxEntries = 32,
  maxPoints = 100000,
}))
local stats = geometry:cacheStats()
geometry:clearCache()
```

The cache is weighted by decoded coordinate count, not just feature count. A single geometry larger than the configured coordinate budget is evaluated for the current query but is not retained. LRU eviction removes the least recently used cached feature until both budgets are satisfied. Only successful decodes are cached; malformed records and antimeridian-unsupported geometries fail closed and are not retained. The cache is per-reader and can be cleared explicitly. The validated directory, manifest and random-access source remain private to reader methods.

This bounds retained decoded geometry, not peak memory during one large feature decode. A very large candidate feature can still allocate a substantial temporary Lua table; shard/stream decoding or a lower-level point-in-polygon implementation may be needed if measured LuaJIT memory is unacceptable. The default limits are conservative engineering caps, not benchmark-derived optimal values.


## BeamNG local artifact loader prototype (2026-12-17)

Added:

- `mod/lua/ge/extensions/e2r/sha256.lua`: incremental SHA-256 using the LuaJIT `bit` operations. It hashes string chunks and emits lowercase 64-character hexadecimal digests. If the required bit operations are unavailable, it returns an explicit error rather than accepting an unverifiable artifact.
- `mod/lua/ge/extensions/e2r/ecoregion_asset_loader.lua`: resolves VFS paths through `FS:fileExists` and `FS:getFileRealPath`, opens the resulting local files in binary mode, reads the small JSON index/manifests, and holds a seekable geometry file handle. It hashes the geometry incrementally in 1 MiB chunks, then supplies random-access reads to the EGR1 reader.

The JSON decoder is injected as an argument rather than assuming a specific global JSON function. Example call:

```lua
local loader = require('ge/extensions/e2r/ecoregion_asset_loader')
local bundle, err = loader.open({
  index = '/earthng_plus_ecoregions/ecoregions/index.json',
  indexManifest = '/earthng_plus_ecoregions/ecoregions/index.json.manifest.json',
  geometry = '/earthng_plus_ecoregions/ecoregions/resolve_2017.geometry.bin',
  geometryManifest = '/earthng_plus_ecoregions/ecoregions/resolve_2017.geometry.json',
}, jsonDecode, {maxEntries = 32, maxPoints = 100000})

if bundle then
  local result = bundle.resolver:resolve(longitude, latitude)
  bundle:close()
end
```

The example paths are illustrative and must be replaced with actual installed artifact paths. The installer now optionally copies the four generated artifacts from `out/ecoregions/` into a separate unpacked mod at `mods/unpacked/earthng_plus_ecoregions/`. This keeps the large binary outside `earthng_planet.zip` and gives the loader stable VFS paths under `/earthng_plus_ecoregions/ecoregions/`. The package is installed only when all four files exist; if none exist, the installer skips it, and a partial set is treated as an installation error. The loader still requires those VFS paths to resolve to ordinary local filesystem paths; VFS archive/ZIP extraction semantics are not assumed. It retains one private read-only-by-convention file handle for random access; the bundle exposes only an idempotent `close()` lifecycle method, not the handle itself. The package must remain immutable while loaded: changing bytes after SHA-256 verification would invalidate the integrity guarantee.

### BeamNG API evidence and limits

BeamNG's Lua Console/VFS documentation lists `FS:fileExists`, `FS:getFileRealPath`, `FS:fileSize`, and the VFS hash methods. The docs distinguish `FS:hashFileSHA1` from the generic `FS:hashFile` but do not specify the latter's digest algorithm, so this implementation does not mislabel it as SHA-256. BeamNG's v0.23 release notes deprecated the older `openFile()` API; the loader therefore resolves a real path and uses binary `io.open`/seek/read instead of depending on that deprecated call.

Official references:
- https://docs.beamng.com/modding/programming/console/
- https://www.beamng.com/game/news/patch/beamng-drive-v0-23/

This adapter is still unexecuted in BeamNG. In particular, real-path resolution for the user's installed mod layout, availability/behavior of `io.open` in the game engine VM, seek/read behavior on the packaged artifact, and LuaJIT SHA-256 output all require a targeted in-game smoke check before enabling the provider. The module fails closed if any prerequisite is unavailable. No generator or vegetation behavior has been changed.


## Quantized-bound consistency and decode memory gates (2026-12-17)

A precision mismatch was identified during code review: the coarse index and EGR1 directory previously used source-coordinate bounds while the codec stores coordinates rounded to the nearest (10^{-12}) degree. A quantized extreme can differ from its source extreme by up to half a quantization unit, so a source bbox could reject a point that lies on or inside the encoded geometry.

The build-time codec now exposes `quantized_geometry_bounds()`, which derives min/max directly from the same integer coordinates produced by the codec. Both the EGR1 record directory and the coarse tile index use those exact decoded-coordinate bounds. Tile coverage, coarse bbox filtering and exact-reader bbox filtering therefore share one geometry extent. This is a format-consistency correction; previously generated artifacts must be rebuilt before use.

The Lua exact reader also now enforces per-feature allocation gates before allocating coordinate tables:
- maximum decoded points per feature: 2,000,000 by default, with a hard configurable ceiling of 2,000,000;
- maximum record bytes read into one temporary string: 128 MiB by default, configurable up to 256 MiB;
- exceeding either limit returns an explicit unresolved error instead of attempting an unbounded allocation.

These limits bound the size of one decode attempt more directly than the LRU retention budget. They do not prove acceptable runtime memory or latency. The large-feature cap must be checked against the actual RESOLVE artifact before runtime use; any feature exceeding the cap remains unresolved until a deliberate streaming decoder or approved budget change is implemented.


The quantized-bound convention is now an explicit artifact compatibility field: `boundsEncoding: earthng-picodegree-v1` in the geometry manifest and index sidecar, plus `bounds_encoding` in the index payload. Lua readers reject artifacts without the marker. This intentionally prevents an older source-bounds index from being paired with a newer quantized-bounds geometry artifact merely because both reference the same source GeoJSON hash. The EGR1 record header bounds must now exactly equal the manifest bounds, rather than passing a loose 1e-9-degree tolerance. Rebuild all four artifacts together after this change.


The resolver facade now performs one final cross-artifact check on a successful match: the feature's four coarse-index bounds must exactly equal the bounds in the EGR1 directory, in addition to the existing ECO_ID check. A mismatch returns `unresolved` rather than exposing a result from artifacts that happen to share a source hash but disagree about feature metadata.


## GEOS query oracle and Lua parity runner (2026-12-17)

Added a two-part offline/in-game comparison path:

- `earthng/ecoregion_query_oracle.py` reads the built EGR1 binary and manifest, verifies the artifact digest and record identities/bounds, decodes the stored (already quantized) geometries, and uses Shapely/GEOS to produce a deterministic JSON corpus.
- The corpus includes per-part interior points (therefore separate MultiPolygon islands), sampled exterior vertices and edge midpoints, points on hole interiors and boundaries, two points offset to opposite sides of sampled edges, and deterministic random points both globally and inside feature bounds.
- Every case includes the actual coarse-index candidate list, the GEOS expected resolver status, and a full-dataset GEOS result. The exporter separately reports any geometry hit omitted by the coarse candidate index. Boundary hits and overlaps are classified as `ambiguous`, matching the resolver contract.
- The oracle models current deliberate fail-closed behavior for antimeridian features and the Lua per-record byte/decoded-point budgets. These are expected `unresolved` results, not false GEOS parity failures.
- `mod/lua/ge/extensions/e2r/ecoregion_query_oracle.lua` consumes the decoded corpus table and calls the real Lua resolver in bounded batches (default 250, hard maximum 1,000 queries per step), returning cumulative counts and a bounded mismatch sample. This avoids one unbounded synchronous loop on the game thread. It does not load files or execute automatically.

Example corpus generation (after building the four artifacts together):

```bash
python earthng/ecoregion_query_oracle.py \
  --index out/ecoregions/index.json \
  --index-manifest out/ecoregions/index.json.manifest.json \
  --geometry out/ecoregions/geometry/resolve_2017.geometry.bin \
  --geometry-manifest out/ecoregions/geometry/resolve_2017.geometry.json \
  --output out/ecoregions/geometry/geos_query_corpus.json
```

Example Lua comparison after the game-side loader and JSON decoder have loaded the same artifact bundle and corpus:

```lua
local oracle = require('ge/extensions/e2r/ecoregion_query_oracle')
local runner, err = oracle.new(bundle.resolver, corpusTable)
if not runner then
  log('E', 'EarthNG', tostring(err))
else
  local report
  repeat
    report, err = runner:step(250) -- at most 250 queries in one game-thread step
    if not report then break end
  until report.complete

  if not report then
    log('E', 'EarthNG', tostring(err))
  elseif not report.ok then
    log('E', 'EarthNG', string.format(
      'RESOLVE GEOS parity failed: %d/%d; candidate misses: %d; anchor mismatches: %d',
      report.failed, report.total, report.candidateMisses, report.anchorMismatches))
  else
    log('I', 'EarthNG', string.format(
      'RESOLVE GEOS parity passed: %d cases', report.passed))
  end
end
```

The generated corpus must use the exact same source SHA-256 and `earthng-picodegree-v1` artifacts as the Lua bundle. Do not compare a corpus generated from one artifact build with a different installed build. The exporter intentionally evaluates the complete feature set; a partial feature subset would not be a valid global resolver oracle.

This creates the comparison machinery but does not claim parity. No corpus has been generated, no tests or Python commands have been run, and the Lua runner has not been executed in BeamNG. The next validation gate is to generate the corpus from the selected RESOLVE source, then run the Lua comparator against the exact same installed artifact snapshot and inspect every mismatch before enabling any generator integration.


The corpus also includes the 12 established Phase 4 anchor coordinates with their expected ECO_IDs (Sacramento 385, Santiago 596, Reno 430, Las Vegas 433, Seattle/Vancouver 364, Spokane 361, Cape Town 90, Perth 206, Riyadh 809, Denpasar 230, Manaus 473). Corpus generation reports an anchor mismatch if GEOS does not resolve the expected ECO_ID. The Lua runner independently checks those anchor IDs against its actual result.

The resolver now exposes its verified source SHA-256 and bounds-encoding identifier. The Lua parity runner refuses to compare a corpus unless both match the loaded resolver, preventing accidental comparison across different artifact builds.


### Boundary tolerance contract

The Lua point-on-segment predicate now measures perpendicular Euclidean distance to each segment and classifies distances at or below (10^{-12}) degrees as boundary, while retaining the same (10^{-12})-degree coordinate bounding-box expansion. The GEOS corpus oracle applies the same declared tolerance using distance to the decoded geometry boundary. It samples both sides of exterior and hole edges at (0.5\times10^{-12}), (2\times10^{-12}), and (10^{-9}) degrees, in addition to exact vertices and edge midpoints. The sub-epsilon samples should be ambiguous; the larger offsets should follow the actual polygon interior/exterior relation. This is a deliberately defined tolerance contract, not exact-arithmetic equivalence to GEOS at arbitrary floating-point inputs.

 
### Antimeridian topology gate

The offline geometry builder now records antimeridianCrossing per feature and sets topologyAccepted=false for any source-valid or invalid feature with a ring edge whose longitude delta exceeds 180 degrees. Such records remain in EGR1 and the manifest for audit, but the Lua exact reader skips them before decoding. This is important because the coarse index conservatively places very wide-bounds features in its global candidate list; treating those records as queryable would otherwise make an unsupported antimeridian candidate force unrelated world queries to unresolved.

The geometry manifest now requires topologyPolicy=source-valid-non-antimeridian-v1. The Lua reader and GEOS oracle reject artifacts without this marker, so previously built artifacts must be regenerated together. The manifest statistics distinguish invalid source geometries, antimeridian-crossing geometries, and the total rejected topology count; invalid and antimeridian counts may overlap, while accepted/rejected totals do not double-count.


The GEOS corpus exporter hashes the binary in 1 MiB chunks and seeks to individual EGR1 records instead of loading the complete binary artifact as one bytes object. It still retains the decoded Shapely geometries for the full feature set while evaluating the corpus, so run it in a controlled build environment with sufficient memory; it is not intended as an in-game or low-memory client operation.

### Oracle input-integrity hardening

The GEOS corpus exporter now validates the EGR1 header independently of the artifact hash: magic, format version, record count, and embedded source SHA-256 must agree with the geometry manifest. It also rejects malformed directory rows, duplicate feature indices, missing topology decisions, antimeridian-flag disagreement, and any record marked topology-accepted despite containing an antimeridian edge.

The Lua incremental runner validates the corpus shape before starting: declared case count and dense case array must agree; each query coordinate must be finite and within WGS84; candidate lists must be dense, unique, and contain nonnegative integer feature indices; expected result records must match the supported status schema; anchor ECO_IDs must be valid positive uint16 values. This prevents malformed corpus data from producing runtime exceptions or being counted as meaningful comparisons.

These are structural and artifact-consistency guards only. They do not establish GEOS parity. No corpus generation, tests, CI, benchmarks, artifact builds, or BeamNG execution were performed.
### Finite-segment boundary distance

The Lua boundary predicate now computes the closest point on the finite segment by projecting the query point onto the segment and clamping the projection to its endpoints. It then compares squared Euclidean distance with the declared epsilon. This avoids treating the infinite supporting line as the boundary near segment extensions and matches the geometric operation used by GEOS line-distance evaluation more directly. Degenerate zero-length segments use point distance. The change is implementation-only; parity still requires running the generated corpus against the actual Lua reader.
### EGR1 directory continuity and coarse-index semantic parity

The GEOS exporter now requires the EGR1 manifest directory to describe the binary as one contiguous sequence beginning immediately after the 42-byte file header. Every record offset must equal the end of the preceding record, and the final record must end exactly at EOF. This rejects overlapping records, gaps, reordered directory entries, and unreferenced trailing bytes instead of silently accepting a partially described artifact.

Coarse-index auditing now compares the complete candidate-limited expected resolver outcome with the full-dataset GEOS outcome for every corpus query, in addition to comparing actual geometry hits. This catches omissions that hide fail-closed conditions even when the omitted geometry does not itself contain the query (for example, an oversized record whose bbox covers the point). Any such semantic divergence is reported as a candidate miss. No corpus was generated and no parity result is claimed.
### Post-quantization topology gate

The GEOS exporter now independently validates topology after decoding the actual quantized EGR1 coordinates. A record marked topology-accepted must have sourceValid=true, must not cross the antimeridian, and the decoded quantized Shapely geometry itself must remain valid. The manifest antimeridian flag is required and must exactly match the decoded geometry. This catches a subtle class of errors where a source-valid polygon can become invalid after picodegree rounding (for example, collapsed or newly intersecting edges). Such an artifact is rejected before query-corpus generation; the builder must then withhold or otherwise deliberately handle the affected feature. No artifact was built or inspected against real RESOLVE data in this change.
### Quarantining geometries invalidated by coordinate quantization

The artifact builder now has an explicit `allow_quantized_degeneracy` encoding path used only for offline artifact construction/audit. It preserves ring coordinate sequences even when picodegree rounding collapses an edge, reduces a ring below three distinct vertices, or collapses its signed area. The default codec API remains strict; ordinary callers still reject those degeneracies unless they opt into the audit-preserving mode.

After encoding, the builder decodes the exact EGR1 record and validates that quantized geometry with Shapely/GEOS. It records `quantizedTopologyValid` and `quantizedTopologyReason` for every feature. A feature is accepted only when the source geometry is valid, the quantized geometry is non-empty and valid, and no ring crosses the antimeridian. Otherwise the binary record and manifest row are retained for audit but the feature is not queryable. Statistics distinguish all quantized-invalid records from true quantization regressions (source-valid geometry that becomes invalid after quantization).

The topology-policy marker is now `source-and-quantized-valid-non-antimeridian-v1`; old geometry artifacts must be rebuilt as a matched set with the coarse index. The Lua EGR1 reader validates the new per-record topology flags and rejects inconsistent manifest decisions. The GEOS corpus exporter independently rechecks the decoded geometry validity and metadata before producing cases.

Structurally unrepresentable source data (for example, unsupported geometry types, missing polygon rings, or unclosed source rings) still fails the artifact build instead of being silently dropped. This change only quarantines geometries that can be represented in EGR1 but must not be used for spatial queries. No artifact build, corpus generation, tests, CI, benchmarks or BeamNG run was performed.

Empty geometries produced by quantization receive the explicit reason `quantization_collapsed_to_empty_geometry`; they are not reported as `Valid Geometry` merely because GEOS treats an empty geometry as topologically valid in isolation.

### Boundary tolerance across exterior and interior rings

The Lua relation check now evaluates every ring boundary (the exterior and every hole) for every polygon component before applying containment semantics. This matches the GEOS oracle's `geometry.boundary.distance(point) <= epsilon` contract: hole boundaries are part of the geometry boundary even when a query point lies just outside the exterior ring. Only after all rings have been checked for boundary proximity does the resolver classify a point as inside an exterior and outside all of that component's holes.

This also preserves the intended MultiPolygon behavior: each polygon component is evaluated independently, hole interiors are excluded from their containing component, and a separate component located within a hole can still contribute an interior match. Any exterior or hole boundary within the tolerance remains ambiguous. The correction is a code-review finding; no Lua/GEOS corpus was executed.

The Lua EGR1 reader and GEOS oracle now enforce the same directory sequence contract: records begin immediately after the 42-byte header, each next offset equals the previous record end, feature indices are strictly increasing in source order, and the final record ends exactly at EOF. This prevents gaps, overlaps, reordered directory rows, and unreferenced trailing bytes from being accepted by one path but rejected by the other.

### Source-versus-encoded antimeridian flags

The artifact builder now records `sourceAntimeridianCrossing` from the original source geometry separately from `antimeridianCrossing`, which is recomputed from the exact decoded EGR1 geometry. Both flags must be false for a feature to be queryable. This distinction matters at the 180-degree threshold: picodegree rounding can change whether an individual edge's longitude delta compares above 180 degrees. The GEOS oracle verifies the encoded flag against the decoded record and uses both flags when checking the topology decision; the Lua reader requires both flags and applies the same acceptance rule. The combined antimeridian statistic counts each affected feature once.

### Coarse tile coverage at the boundary tolerance

The coarse index expands each quantized feature bounding box by the same `1e-12` degree epsilon used by the Lua exact reader and GEOS oracle before assigning candidate tiles. This is necessary because the exact reader accepts points just outside the stored bbox when they remain within the declared epsilon; without tile expansion, a point on the adjacent tile side could be accepted by the exact predicate but omitted from that tile's candidate list. The expansion is clipped by the existing WGS84 tile-axis boundary handling and does not change the stored exact feature bounds.


Both streaming builders now reject malformed ECO_ID values instead of coercing them through `int()` and silently truncating fractions. The source property must be a non-boolean numeric finite integer in the uint16 range; zero remains the sentinel excluded from geometry records and candidate buckets. This keeps coarse-index feature metadata and EGR1 record identities grounded in the same source identifier semantics.


The Lua EGR1 reader also requires the manifest record array and every four-value bounds array to be dense numeric arrays with no extra keys. It does not rely on Lua's undefined `#` result for sparse tables. The coarse-index reader applies the same dense-array check to feature rows, feature bounds and candidate lists; tile keys are canonical nonnegative `x,y` grid coordinates.


### Cross-artifact identity audit before GEOS corpus generation

The GEOS oracle now validates the coarse index schema and its sidecar (including dense ordered feature rows, WGS84 bounds, canonical tile keys, sorted unique in-range candidate lists, and exclusion of ECO_ID 0 from all candidate buckets). After loading EGR1, it cross-checks every coarse feature row against the exact geometry directory: every non-sentinel feature must have exactly one geometry record with the same ECO_ID and the same quantized four-value bounds, while the sentinel must have no geometry record. Matching source SHA-256 values alone is not treated as proof that the two derived files form a consistent pair. This validation is implemented but has not been run against generated artifacts or the full query corpus.


### Coordinate transformation provenance

The EGR1 coordinate codec rounds source longitude/latitude coordinates to integer picodegrees (1e-12 degrees) before delta/varint encoding. The artifact manifest therefore records `geometryModified: true` and names that coordinate transformation explicitly, while also stating `geometrySimplified: false` and `geometryRepaired: false`. Source geometry is not byte-for-byte preserved: original topology is neither repaired nor simplified, but the encoded coordinate values are quantized and then independently checked for topology validity.


The geometry reader and GEOS oracle now require the provenance block to state that coordinates were rounded to `1e-12` degrees, with `geometryModified=true`, `geometrySimplified=false`, and `geometryRepaired=false` under EPSG:4326. Old manifests with ambiguous or contradictory transformation metadata are rejected. This records the actual coordinate transformation without implying that topology was repaired or simplified.


### Reader and handle ownership

The coarse-index reader copies validated feature rows/bounds and tile/global candidate arrays into private closure state; `feature()` returns a detached row and bounds copy. The EGR1 reader keeps its validated manifest, directory and random-access source private to its methods. The asset bundle does not expose the mutable file handle; its idempotent `close()` method clears the geometry cache and closes the captured handle exactly once. These ownership rules prevent ordinary callers from mutating validated directories or prematurely closing the underlying file through a returned reference.

The encoder accepts only finite numeric 2D longitude/latitude positions. It rejects booleans, numeric strings, non-finite values and positions with extra dimensions instead of coercing or silently dropping data. The transformation provenance explicitly says `2D longitude/latitude coordinates rounded to 1e-12 degrees for deterministic integer encoding`.


The resolver facade validates the exact-reader result status against the explicit set (`resolved`, `no_match`, `ambiguous`, `unresolved`). A resolved result must contain an integer ECO_ID and source feature index within their binary ranges; its coarse-index row and exact-geometry bbox must both be finite WGS84 bounds and must match exactly. Unknown statuses or malformed result fields fail closed as `unresolved`.


The resolver facade captures the coarse index's `candidatesAt`/`feature` methods and the exact geometry reader's `resolve`/`featureBounds` methods at construction. It requires all four methods and a lowercase 64-character source SHA-256 matching across both readers. Subsequent resolver calls use only the captured functions, not mutable method fields on the caller-owned reader tables.

The asset bundle also captures its geometry-cache clear and file-close methods privately. `bundle:close()` remains idempotent and does not perform dynamic method lookup on the publicly exposed geometry reader table.
