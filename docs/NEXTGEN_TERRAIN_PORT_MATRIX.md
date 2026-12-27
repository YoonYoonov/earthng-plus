

## 13. EGFT mesh conversion boundary

Added `mod/lua/ge/extensions/e2r/far_quadtree_runtime.lua`. Its `toMesh(tile, record, opts)` function converts the decoded EGFT arrays into the existing `far.lua:createMesh` input contract, reconstructing projected local XY from manifest bounds and absolute Z from the stored `zOrigin`. It supports explicit palette/planar UV selection and injected point/corner/UV constructors so the eventual owner can reuse the engine-compatible FFI structs from `far.lua`.

This adapter is a pure conversion boundary only. It does not own ZIP access, tile scheduling, material selection, scene-object lifecycle, cache eviction or LOD swaps. The optional sink is applied only when explicitly supplied; its correct runtime policy still needs validation. Tests cover the conversion contract and malformed metadata. The active renderer remains unchanged.


## 14. Manifest-backed streaming planner

Added `mod/lua/ge/extensions/e2r/far_quadtree_stream.lua`. It validates the EGFT manifest records against the country-scoped path contract, indexes records by deterministic `level_x_y` keys, maps the region-local camera position to projected-world coordinates using `farQuadtree.gridAnchor`, and initially invoked the selector constrained to the one LOD level exported for that region. This single-level constraint has now been superseded by the multi-level EGFT hierarchy and min/max LOD selection described in section 19.

`planQueue` returns bounded, distance-prioritized create proposals and bounded stale-cache removal proposals. It excludes already-cached and pending tiles and leaves all engine/cache mutations to the caller after successful object operations. Tests cover manifest validation, coordinate transforms, fixed-LOD selection, missing records and queue budgets. No active renderer switch is made.


## 15. EGFT runtime owner and engine lifecycle boundary

Added `mod/lua/ge/extensions/e2r/far_quadtree_streamer.lua`. The owner combines manifest-backed fixed-LOD selection, bounded tile reads, EGFT decoding, mesh conversion and a bounded object lifecycle. Engine operations are injected through `create`, `setVisible` and `destroy`; the default BeamNG adapter creates hidden `ProceduralMesh` objects in a dedicated `E2R_far_nextgen` group and reveals them only after a successful mesh build. Failed reads/conversions/creation are not cached, and shutdown explicitly releases owned objects.

`far.lua` exposes `meshConstructors()` to reuse its existing engine-compatible FFI structs. The streamer still requires explicit material/UV configuration and is not connected to the active update loop. The existing renderer remains the rollback path until material mapping, sink, coordinate frame, seam behaviour and performance are verified in-game.


`newBeamNG(config)` provides the explicit opt-in bridge to the existing `far.lua` FFI constructors and the default BeamNG `ProceduralMesh` adapter. It does not install update hooks or activate the renderer.


## 16. Live update integration and material gate

The actual frame hand-off is `world.lua`'s existing `M.far.update(..., native.farSource(), ...)` call. `native.farSource()` exposes the active region object, mounted region list and projection conversions; the region descriptor provides the region ID and mounted manifest path used by the EGFT reader. The country builder adds the optional `farQuadtree` pointer to the region data, so the runtime can discover the country-scoped manifest without a companion service.

**Do not activate the streamer until the material contract is implemented.** The Rust producer's `paletteUV` encodes elevation in U and slope in V (including a water special case), so it needs a matching palette lookup material/shader. `planarUV` only repeats a tile-local 0..1 coordinate and carries no satellite/land-cover colour. The current legacy renderer instead samples each region's colour raster and dynamically binds a per-region material with transformed `texUV` coordinates. A flat legacy class material is not a valid substitute.

The first live integration must therefore be gated on a versioned colour/land-cover texture channel and a verified BeamNG material, followed by a default-off A/B switch at the existing world update call. The old renderer must remain visible until NextGen coverage is valid and must be restored on disable, region change or extension unload. Current export is a single selected LOD per region, not yet the full adaptive L0-L9 hierarchy.


## 17. Existing aerial-colour material bridge

The existing pack already ships a region-wide aerial colour DDS beside the EGF1 far raster (`far/<region>.color.dds`, optionally `far/<region>.s2.color.dds`). The legacy renderer creates the corresponding region material and maps projected local XY through `texUV`. Copying that material contract is preferable to creating a second colour product.

Added `far.textureBinding(region)`, which exposes the already-loaded active home-region material and its region-wide UV transform without performing IO or yielding. The EGFT mesh adapter accepts an optional `uvAt(x,y)` callback and uses it to map tile vertices into the existing region DDS. The BeamNG streamer can derive its compact reader descriptor from the native runtime region object and obtain this material/UV binding automatically.

This resolves the colour mapping for the active region only after the legacy far raster has loaded and only when its colour DDS exists. It is not yet a live renderer switch. Remaining gates: default-off A/B integration at the world update call, visibility hand-off without overlap/gaps, lifecycle cleanup, no-colour fallback, and multi-level export/selection. The old renderer remains the default and rollback path.


## 18. First world-loop integration: hidden prewarm only

`world.lua` now owns a default-off preview switch:
`extensions.e2r_world.setNextGenFarPreviewEnabled(true|false)`.
The existing frame update invokes the preview owner only after the legacy far renderer update, so the current region raster/material can be reused. The owner derives the EGFT descriptor from the active native region and constructs the streamer lazily, retrying unavailable assets at two-second intervals.

The first in-game mode is intentionally **hidden prewarm**, not visible terrain replacement:
- The streamer creates real `ProceduralMesh` objects with the active region colour material and global region UVs, but leaves them hidden.
- An 80 km radius and one-mesh-per-frame creation budget limit the initial engine workload.
- Region changes shut down the old owner before constructing a new one.
- Disabling the switch, mission end and extension unload destroy the preview objects.
- The legacy far renderer remains fully enabled and visible.

The streamer also exposes `setVisible(bool)` for later controlled A/B work; the world integration must not call it with `true` until multi-level coverage, holes/seams and overlap have been validated. Runtime telemetry is in `extensions.e2r_world.nextGenFarPreviewStats`. CI and BeamNG execution are still required; no passing result or visible NextGen render is claimed.


## 19. Multi-level EGFT export and selection

`--nextgen-far-level N` now means export from finest far level N through L9. The offline builder plans each level against the same global projected tile lattice, samples only tiles with a complete DEM/smoothing halo, and writes all available levels into the same region-scoped EGFT manifest. The manifest declares sorted `levels`, `minLevel`, and `maxLevel`; the region descriptor carries the same fields and keeps `level` as the finest-level compatibility value.

The Lua index validates tile keys against the declared level set and selects over `minLevel..maxLevel`, allowing the existing quadtree selector to choose a finer LOD near the camera and coarser LOD farther away. Legacy single-level manifests are still accepted. Levels without complete DEM coverage are omitted rather than represented by empty or fabricated tiles. A large country may need a coarser finest-level setting to stay within the 10,000-tile per-level planning cap.

This is the first offline multi-level hierarchy, not yet proof of seamless visible transitions. The hidden BeamNG prewarm remains default-off; visible switching still waits on coverage, seam, and performance validation.


## 20. Coverage-aware parent fallback

The quadtree selector now checks the availability of all four immediate children before refining a parent. The manifest-backed stream index provides the lookup. If even one child is missing, a complete parent remains selected, preventing a partial four-child replacement from exposing a coverage hole. A Lua regression test covers a complete L6 parent with only three L5 children.

This is a coverage guard, not a complete crack-free transition system. Vertical edge agreement, skirt visibility/material behaviour, cross-region seams and live visible hand-off remain separate validation gates.


## 21. Offline seam validation

earthng/far_tile_pack.py now validates same-level and mixed-LOD shared elevation profiles before writing an EGFT pack. Profiles are taken from the native full-resolution RTIN surface grid, indexed by exact projected-world edge coordinates, and compared over their shared interval at the union of source sample positions. Missing neighbours are valid at partial region boundaries; an actual shared edge with a height discrepancy beyond the configured/error-budget tolerance aborts pack generation before ZIP writes. Tests cover equal neighbours, partial coarse/fine edge overlap and a rejected vertical step.

This detects source/profile discontinuities but does not yet force identical edge vertex topology in rendered meshes. T-junction handling and in-engine skirt/material behaviour remain outstanding.

## 22. Constrained RTIN perimeter topology

`rust/crates/kernels/src/far_mesh.rs` now post-processes RTIN faces to split any perimeter edge that skips one or more source-grid boundary samples. Every tile perimeter is therefore emitted as a continuous chain of adjacent source-lattice vertices, and skirts use that same chain. The C ABI and `earthng/native_tool.py` output capacity calculations include the extra boundary triangles. A Rust regression test checks full boundary-sample retention and explicit consecutive perimeter edges.

This constrains same-lattice tile boundaries and reduces same-level T-junction risk. It is not a mixed-LOD stitch: coarse/fine neighbours still require a transition mesh, edge snapping or another explicit topology contract. No CI or in-game result is claimed yet.

## 23. Mixed-LOD seam fallback contract

`earthng/far_tile_pack.py` now validates that both tiles sharing an edge have a finite positive skirt depth and that the shallower skirt exceeds the measured boundary height mismatch by at least 5 cm. The new regression test covers a mixed-LOD edge where the surface mismatch is within the allowed profile tolerance but the skirts are too shallow. This formalizes the current skirt-based crack fallback; it does not claim that mixed-LOD boundary topology has been stitched into a single conforming mesh.


## 24. Bounded-memory offline far export

`build_and_append_terrain_tiles` now has a validation pass and a serialization pass. The first pass retains only each tile's source surface grid and seam metadata, not its complete RTIN vertex/normal/UV/index buffers. After the full set passes seam validation, the second pass rebuilds and serializes one tile at a time. `append_tiles` writes each encoded member immediately and no longer holds a duplicate list of all payloads in addition to the manifest records.

This deliberately trades a second DEM/native-kernel pass for lower peak geometry memory. Tests cover two builds per tile and verify that a seam failure leaves the ZIP untouched. The country-part recorder was subsequently converted to disk-backed per-part spools (section 25); only the currently encoded member remains transiently resident. CI and BeamNG validation are pending.


## 25. Disk-backed resumable part payloads

`earthng/build_country.py` now uses `_PartRecorder` for the country builder's resumable region parts. Large block blobs and encoded EGFT members are written to per-part `.data` spool files; the pickle stores paths, archive member names and the block CRC/size metadata only. `_replay_part` reads one payload at a time and preserves the existing ZIP write path. Legacy list-based part records remain supported. Missing spool members invalidate the saved part, and successful country archive completion removes the parts tree (including spools).

The far tile writer now accepts any append-capable recorder rather than requiring a list. A regression test checks byte-identical replay for block and far members, verifies that no payload bytes are held in the serialized part metadata, and checks missing-spool invalidation. The current member is still resident while it is being encoded/written; this removes whole-region payload retention, not all transient memory.


## 26. Mixed-LOD transition topology: initial implementation and remaining gate

The first offline coarse-edge stitcher is now implemented in `earthng/far_tile_stitch.py` and called between DEM tile rebuild and EGFT serialization. It inserts finer-neighbour boundary samples into coarse perimeter chains, snaps common knots to canonical heights, splits incident faces with preserved winding, rebuilds skirts and compacts vertex arrays. A follow-up handles partial edge overlaps by retaining the coarse vertices bracketing the fine interval. Another follow-up rejects conflicting elevations where different finer-neighbour edge groups meet at the same coarse corner.

This is an initial implementation, not a production crack-free guarantee. Remaining gates include successful corner-adjacency fixtures, deterministic serialized payload comparison, boundary normal continuity, EGFT size/count limits under worst-case refinement, full CI, and visual/performance testing in BeamNG. Keep the hidden preview and legacy visible renderer unchanged until these gates pass.


## 27. Mixed-LOD boundary stitcher (initial implementation)

Added `earthng/far_tile_stitch.py`, called by the second pass of the offline EGFT producer. For each coarse tile it discovers finer neighbours sharing an edge interval, maps their source-lattice edge samples into local mesh coordinates, snaps common coarse knots to canonical fine-edge elevations, inserts fine-only edge vertices, interpolates normals and both UV channels, splits incident triangles while preserving winding, rebuilds the coarse tile skirts, and compacts away obsolete/orphaned vertices. The EGFT v1 binary schema and Lua reader are unchanged.

Initial tests cover a 2:1 edge with an inserted midpoint, canonical elevation snapping, positive surface winding/index bounds, all four edge orientations, multiple fine neighbours along one coarse edge, conflicting canonical heights, deterministic output/attribute alignment, non-adjacent/same-level no-op, and negative world coordinates.

Status is **initial implementation, CI/BeamNG validation pending**. The first-pass compact seam records retain surface grids plus z-origin/skirt metadata; full mesh geometry is still rebuilt and serialized one tile at a time. Remaining acceptance tests: all four edge orientations, multiple fine neighbours per coarse edge, partial overlaps, corner adjacency, conflicting neighbour heights, deterministic bytes, and visual/performance checks. Keep the preview hidden until all gates pass.



## 28. Runtime coverage readiness gate

The EGFT streamer reports a strict readiness state for the current camera selection. It requires every selected tile to be present in the manifest and successfully created, with no pending/queued creates and no stale cached meshes left from the previous selection. Stale meshes are counted separately from selected cached meshes, so camera movement or LOD changes cannot be reported ready while old geometry is still resident. World telemetry reports `coverage ready (still hidden)` when the gate is satisfied. This is not a visible hand-off: per-parent/child atomic reveal, material/normal validation, successful CI and BeamNG performance/visual acceptance remain mandatory before the legacy far renderer can be disabled.


## 29. EGFT mesh placement and local coordinate precision

The global quadtree tile lattice uses `farQuadtree.gridAnchor` only to map the active region-local camera position to globally stable tile keys. `plan_geographic_coverage` translates planned tile origins back into region-local coordinates before tile generation, so EGFT record bounds and the active `far.lua` colour UV callback already share the BeamNG landing frame. Do not subtract the grid anchor again in the mesh adapter.

The adapter stores vertices in tile-local XY and positions each ProceduralMesh at the tile's region-local `bounds[0:2]`. The UV callback receives the region-local tile origin plus the tile-local vertex offset. This keeps float vertex values small without changing the region frame. Tests cover local vertex coordinates, object placement, and colour UV sampling. CI and in-game validation remain required.


## 30. NextGen offline export command

The regular country build CLI exposes `--nextgen-far-level N` (N in 0..9). It forwards the finest requested level through named-place builds and planned route/box section builds; the selection-build receipt includes this setting so EGF1-only installed sections cannot be reused as though they contained EGFT terrain. Generation still requires available DEM coverage and the native far-local-mesh kernel. `install.py` does not fabricate or regenerate those source datasets when only the installed planet baseline is available.


## 31. Installer packaging verification

`install.py` now treats the NextGen Lua runtime as a required set: selector, EGFT reader, mesh adapter, stream planner and streamer must all be present in the planet ZIP, and `world.lua` must contain the preview integration hooks. This prevents a partially overlaid archive from passing verification while lacking a runtime dependency. A test covers complete and incomplete archives.


## 32. Readiness-gated visible hand-off

The world extension now exposes an explicit opt-in hand-off. It requires a running hidden prewarm and a non-empty current selection for which all tiles are present, built, and current, with no pending work or stale cache entries. It reveals NextGen, resets the legacy far renderer, and applies the shared visibility/fog envelope. Rollback hides NextGen, restores the normal environment settings, and re-enables legacy far generation. Region changes and preview shutdown trigger rollback. Empty selection and partial visibility failures cannot be reported as a successful hand-off. Default runtime behaviour remains unchanged. BeamNG visual, performance and rollback testing is still mandatory before beta.


## 33. Make-before-break LOD swaps

During active NextGen streaming, new tile objects remain hidden until the full current selection is cached. The streamer then applies the desired visibility set, rolls back partial visibility changes on failure, and only afterwards retires stale tiles within the removal budget. If coverage is incomplete or a reveal fails, the previous visible terrain remains. Deferred removals are included in readiness. Regression coverage exercises multi-frame replacement during camera movement and empty/missing coverage.


## 34. Visibility-consistent readiness and safe EGFT indices

The streamer readiness contract includes successful visibility application and verifies that tracked visibility matches the desired set for every cached tile. The EGFT encoder validates triangle indices before uint32 conversion, rejecting negative, fractional, non-finite and out-of-range values. Regression tests cover both safeguards.


## 35. Recoverable visibility state

Visibility failures and failed rollback attempts mark cached tile visibility as uncertain. The readiness gate rejects uncertain state, and later reconciliation retries engine calls even if the last tracked boolean matches the target. A regression test covers recovery after a failed reveal.

## 36. Sparse regional pack selection

The runtime index now records every quadtree ancestor containing an EGFT tile. If a coarse parent is absent but has indexed descendants, the selector descends through those sparse children and ignores quadrants with no tile descendants (outside this regional pack). If a parent exists, it is still retained unless all four immediate children exist, preserving the no-hole parent fallback. This prevents a small regional pack from being treated as 108 missing asset requests merely because the selector's nominal radius extends beyond the pack.

Regression coverage includes a missing L6 parent with three L5 children and a large selection radius. This is regional coverage handling, not a substitute for exporting additional DEM/EGFT tiles beyond the pack boundary. Keep visible hand-off gated.


## 32. Mandatory source-copy policy and current divergence

The project follows the source-first rule in NEXTGEN_TERRAIN_PLAN.md section 0.8. The pinned upstream revision is the implementation source of truth. For every required upstream module, the ledger must record original path, destination, upstream commit/blob, dependency closure, exact adaptation, and verification status. Compatible files are copied whole; adapters stay at EarthNG API boundaries. A locally authored equivalent does not count as a port.

### Confirmed runtime divergence found during gameplay review

mod/lua/ge/extensions/e2r/far_quadtree_streamer.lua previously called discardUnselectedWorkerReads() on every camera update. That function cancelled in-flight jobs and forgot completed staged files whenever a tile fell outside the current selection/prefetch set. This discarded useful work when the camera turned away and forced repeated reads/preparation when it returned.

The per-frame cancellation call has been removed. In-flight worker jobs now finish, and completed staged files remain available until consumed or the region/streamer is shut down. Decoded geometry remains subject to the separate byte-bounded LRU. A regression test verifies that changing the selected camera tile does not cancel the previous tile's worker job.

This is a targeted correctness fix, not a claim that the full upstream streaming/cache implementation has been ported. Disk-backed staged-file retention still needs an explicit bounded cache policy and stress testing. The current 10 Hz preview and low worker submission budget are safety settings, not final throughput targets.


## 36. Pinned upstream client Lua source installation

| Upstream source group | EarthNG destination | Classification | Status |
|---|---|---|---|
| `farfield.lua`, `terrain.lua`, `terrainpatch.lua`, `terrainfiles.lua`, `geotile.lua`, `tileindex.lua`, `horizon.lua`, `farcars.lua`, `plantstream.lua`, `groundcover.lua` | `mod/lua/ge/extensions/beamngEarth/` | COPY AS-IS, dormant | 10/10 installed; blob-identical to pristine vendor snapshot |
| `geodesy.lua`, `crossover.lua`, `lattice.lua`, `satmat.lua`, `governor.lua`, `stopwatch.lua`, `collisionfoci.lua`, `texdbg.lua` | `mod/lua/ge/extensions/beamngEarth/` | COPY AS-IS, dormant | 8/8 direct dependencies installed; blob-identical to pristine vendor snapshot |
| Upstream protocol-4 socket/session and `.cdae` tile transport | No gameplay destination | EXCLUDED from gameplay runtime | Offline ZIP/EGFT is the only supported runtime data source |
| Upstream native far/terrain Rust modules | `vendor/beamng-earth/native/earthfast/` pristine reference | COPY AS-IS reference; integration pending | Dependency closure identified; not yet compiled in EarthNG |

The 18 Lua runtime files are intentionally not loaded. `farfield.lua` is not compatible with EGFT by simply changing its require path: its tile transport, shape/material lifecycle and server protocol require an explicit EarthNG adapter. See `docs/NEXTGEN_TERRAIN_UPSTREAM_PORT_STATUS.md`.


## 37. Upstream offline terrain producer source

| Upstream source | Destination | Classification | Status |
|---|---|---|---|
| `server/farfield.py`, `server/farpvs.py`, `server/genground.py`, `server/heightmap.py`, `server/dem.py`, `server/dsmground.py`, `server/hrdem.py` | `vendor/beamng-earth/server/` | OFFLINE PRODUCER ADAPTATION | 7 source files preserved verbatim; dependency closure and EarthNG pack-builder adapter pending |

These modules are source references for offline ZIP pack generation only. Their upstream imports include provider/cache/imagery/DAE helpers and cannot be executed as a standalone subset. They must not be launched as a companion service during gameplay.


## 38. Expanded upstream source dependency closure

| Source group | Snapshot | Classification | Status |
|---|---|---|---|
| Farfield Python producer and its DEM/imagery/heightmap/DAE/cache/staging/geodesy dependencies | `vendor/beamng-earth/server/` (40 Python modules) | OFFLINE PRODUCER ADAPTATION | Broad dependency closure preserved verbatim; further import closure and EarthNG I/O adapter pending |
| Farfield native selector/state/mesh/geotile/texture/DEM dependencies | `vendor/beamng-earth/native/earthfast/` (26 Rust files) | COPY AS-IS reference | Source dependencies preserved; no integration into EarthNG kernels or successful build claimed |

Upstream `farfield.build_tile` calls `earthfast.far_local_mesh`; horizon and global selection use additional upstream native functions. EarthNG's current native library is not API-compatible. Do not activate upstream producer modules until a dedicated compatibility FFI is implemented and tested.


## 39. Native far-field host selection closure and ABI contract

| Upstream source | Destination | Classification | Status |
|---|---|---|---|
| `native/earthfast/src/lib.rs` | `vendor/beamng-earth/native/earthfast/src/lib.rs` | COPY AS-IS reference | Pristine root, includes PyO3 registrations and `rtin_core`; vendored |
| Entire `native/earthfast/src/host/` subtree | `vendor/beamng-earth/native/earthfast/src/host/` | COPY AS-IS reference | 29/29 files SHA-verified; includes farselect/farstate/swap groups and dependencies |
| `farlocal.rs::far_local_mesh` | Upstream native ABI to EGFT `Built` adapter | COPY + COMPATIBILITY SHIM | Exact upstream 13-argument API and 11-item result documented; adapter not yet implemented |
| `host/farselect.rs` + `farsel.rs` + `host/farstate.rs` | Upstream selection/state bridge | COPY + COMPATIBILITY SHIM | Complete host subtree vendored; offline state adapter not yet implemented |

**ABI guard:** upstream `far_local_mesh(elev, full, reference, origin, size, spacing, eps, fine_limit, precision, terrain, terrain_spacing, margin, quantum)` returns positions, normals, palette UV, planar UV, triangles, full surface grid, z origin, vertical error, sink, skirt depth and normal error. EarthNG's current custom `earthng_far_local_mesh` does not implement this signature. Do not treat it as a drop-in replacement or discard upstream options.


## 40. Isolated native far-terrain source closure

| Source / integration | Destination | Classification | Status |
|---|---|---|---|
| `clearance.rs` | `vendor/beamng-earth/native/earthfast/src/clearance.rs` | COPY AS-IS | Exact upstream source copied; host farselect dependency |
| `dm.rs`, `par.rs`, `geotiles.rs`, `levels.rs`, `farglobal.rs`, `farlocal.rs`, `farsel.rs`, `farpvs.rs` | Existing pristine vendor paths | COPY AS-IS | Path-included by isolated farfield crate |
| `host/` subtree (29 files) | Existing pristine vendor paths | COPY AS-IS | Full subtree path-included; includes stateful `far_select` bridge |
| Root `release`, `view_distance`, `rtin_core`, `py_hypot`, `frexp_exp`, `ldexp1` | `earthfast-farfield/root_helpers.rs` | EXTRACTED UPSTREAM HELPERS | Function bodies copied verbatim from pristine `lib.rs`; only visibility/module placement changed |
| Minimal native crate manifest and module root | `earthfast-farfield/Cargo.toml`, `lib.rs` | COMPATIBILITY BRIDGE | Wires original modules and registers farfield APIs; not yet compiled |
| WGS84 ENU native functions and fast-module version contract | Pending | COPY + COMPATIBILITY SHIM | Required before upstream Python producer can import/use this crate; not implemented yet |

The isolated crate deliberately avoids linking unrelated upstream `roadsys`, `radio`, GPU and image pipelines. This is a dependency boundary, not a rewrite of the far-terrain algorithms. The pristine full upstream crate root and original sibling manifests remain available for comparison. No build/test success is implied.


## 41. WGS84 ENU closure and capability-gated producer boundary

| Upstream source/API | Destination | Classification | Status |
|---|---|---|---|
| WGS84 ENU point formulas, frame validation, vectorized forward/inverse kernels | `earthfast-farfield/root_helpers.rs` | EXTRACTED UPSTREAM HELPERS | Exact function bodies retained; registered four Python functions |
| `view_distances` | `earthfast-farfield/root_helpers.rs` | EXTRACTED UPSTREAM HELPER | Exact upstream vector kernel; registered |
| `geotiles::geo_tile_info`, `farpvs::far_pvs_tex_px` | Isolated crate root | COPY AS-IS / REGISTRATION | Registered after call-surface audit |
| Upstream farfield native capability checks | `earthng/beamng_earth_farfield_compat.py` | COMPATIBILITY SHIM | Checks named APIs; does not impersonate full upstream VERSION 703 |
| Native build verification | `.github/workflows/nextgen-farfield-native.yml` | TEST INFRASTRUCTURE | Linux + Windows jobs triggered; result pending |

The compatibility shim is intended to be installed after importing the original `fast` module and before importing pristine `farfield.py`. It changes only named farfield capability checks. This prevents a partial native module from being accepted as the complete upstream extension.


## 42. Native compiler compatibility and no-server host boundary

| Source / integration | Destination | Classification | Status |
|---|---|---|---|
| Original `host/farselect.rs`, `farstate.rs`, `msgs.rs`, `pyjson.rs`, `restore.rs`, `restore_tiles.rs` | `earthfast-farfield/host_farfield.rs` path modules | COPY AS-IS | Only farfield host state and swap groups are wired |
| Original `host/mod.rs` Host listener / accept loop / server registration | Not wired into isolated crate | EXCLUDED WITH TECHNICAL REASON | No companion server; no network listener registration |
| Optional host `Wire` optimization branch | Non-constructible sentinel in `host_farfield.rs` | COMPATIBILITY SHIM | Cannot match a live transport; Python writer fallback remains |
| Original `farlocal.rs` | `native/earthfast/src/farlocal.rs` pristine; build copy `farlocal_compat.rs` | COPY + COMPILER COMPATIBILITY PATCH | One iterator expression only; original source SHA preserved |

The first compiler run also showed why the full host root must not be blindly linked: unrelated CDAE, GPU, recording/staging, far-restore, and zstd/libc dependencies were pulled in. The narrowed module closure avoids those unrelated systems while retaining the original farfield selection/state logic.


## 43. Native CI verification checkpoint

| Check | Ubuntu | Windows |
|---|---|---|
| `cargo check` isolated farfield crate | PASS | PASS |
| `cargo build --release` | PASS | In progress at checkpoint |
| Capability adapter unit tests | PASS | Pending in second run |
| Native import/export smoke test | Pending in second run | Pending in second run |
| Pristine-vs-build-copy one-line audit | Included in smoke test | Included in smoke test |

The Ubuntu native crate is now compile- and link-verified. Cross-platform verification remains incomplete until Windows release build and both smoke-test jobs finish.
