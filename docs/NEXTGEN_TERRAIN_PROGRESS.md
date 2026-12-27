

## 2026-12-26 — Add EGFT-to-ProceduralMesh conversion adapter

Added `mod/lua/ge/extensions/e2r/far_quadtree_runtime.lua` and `earthng/test_far_quadtree_runtime.py`.

The adapter converts validated EGFT FFI arrays into the mesh record shape already consumed by `far.lua:createMesh`: per-vertex position/normal/UV arrays and zero-based corner references for each triangle. It reconstructs local region XY from the manifest tile bounds and absolute elevation from `zOrigin`, with an explicit optional sink offset. Palette and planar UV channels are selectable, and material/FFI constructors can be injected by the future runtime owner.

The adapter intentionally does not create scene objects, select materials implicitly, read ZIP members, or switch the renderer. The correct material mapping and sink policy must be established against the existing far material setup and in-game visual tests before activation. Tests cover coordinate/elevation reconstruction, UV selection, face indexing and invalid metadata rejection.

GitHub Actions run `51987321168` (Tests) and `51987321129` (NextGen Windows app) were queued at the time of this update. No test result or in-game render is claimed. Stable `development` remains unchanged.


## 2026-12-26 — Add manifest-backed fixed-LOD streaming planner

Added `mod/lua/ge/extensions/e2r/far_quadtree_stream.lua` and `earthng/test_far_quadtree_stream.py`. The module validates a region's EGFT manifest against its country-scoped tile namespace, builds a deterministic key index, maps region-local camera coordinates into the shared projected-world lattice using `gridAnchor`, and selects only the single LOD level actually exported for that region. Missing manifest entries are counted and skipped rather than requested from disk.

The module also produces bounded create/remove queue proposals, prioritizes nearer missing tiles, and excludes cached or already-pending creations. It does not mutate engine objects or cache state: callers must commit those changes only after object lifecycle operations succeed. This is a safe planning boundary, not yet the active renderer.

The integration audit also found and fixed a country namespace mismatch in the region's `farQuadtree.manifest` pointer: it now names `earthng/countries/{country}/far/v1/regions/{region}/manifest.json`, matching the actual archive members and Lua reader path. Tests cover coordinate mapping, single-level selection, namespace validation, queue budgets and pending/cache handling. GitHub Actions has been triggered by the feature-branch commits; results are not yet claimed. Stable `development` remains unchanged.


## 2026-12-26 — Add bounded EGFT runtime owner and engine lifecycle boundary

Added `mod/lua/ge/extensions/e2r/far_quadtree_streamer.lua` and `earthng/test_far_quadtree_streamer.py`. The experimental owner reads the region's EGFT manifest, validates its index, selects available fixed-LOD tiles around the projected camera position, performs bounded tile reads and mesh conversion, and owns object create/show/remove/shutdown operations through an injected engine adapter. The BeamNG adapter creates hidden `ProceduralMesh` objects, adds them to a dedicated `E2R_far_nextgen` group, builds the mesh, positions it, and reveals it only after successful creation. Failures are isolated and do not enter the cache; stale objects are removed under a separate budget.

The active `far.lua` renderer remains unchanged in behaviour. It now exposes `meshConstructors()` so a future opt-in owner can reuse the same engine FFI point/corner/UV types rather than passing Lua tables into `ProceduralMesh`. The streamer requires an explicit material and UV mode; material/UV selection and sink policy have not yet been validated in-game, so this code is not wired into the live update loop. Tests use an injected fake engine and synthetic EGFT arrays to cover bounded creation, failure isolation and shutdown.


The streamer also exposes `newBeamNG(config)` as an explicit opt-in constructor. It reuses `far.lua`'s exported FFI constructors and installs the BeamNG `ProceduralMesh` adapter, but deliberately does not register frame hooks or replace the active renderer. This keeps activation under a later, separately tested integration change.


## 2026-12-26 — Audit the live renderer hand-off and material contract

Inspected the actual live call site in `world.lua` (the `M.far.update(...)` call in the frame update), the `native.farSource()` descriptor contract, the current `far.lua` material/mesh constructors, the EGFT streamer, and the Rust far-mesh UV generation.

The existing world update already provides a clean experimental integration point: it has the projected player pose, the active native region, and the region descriptor through `native.farSource()`. The descriptor's manifest path and region ID are sufficient to derive the country-scoped EGFT manifest/tile paths, while the region data carries the optional `farQuadtree` metadata emitted by the offline builder. This means no new companion service or independent discovery system is needed.

The audit found a blocking visual contract that must be solved before enabling a runtime toggle:

- EGFT `paletteUV` is not a conventional colour-map UV. Its U coordinate encodes elevation (with a water special case) and V encodes slope. It requires a matching palette/terrain material or shader lookup. No matching NextGen palette material/lookup asset is currently wired into the mod.
- EGFT `planarUV` spans 0..1 over each tile. By itself it is only useful with a tileable detail material; it does not carry the existing region's satellite/base colour map.
- The active legacy far renderer obtains its appearance from region raster colour textures and dynamically created per-region materials, with UVs transformed through `texUV`. Reusing one legacy class material for all EGFT tiles would therefore produce a flat-colour terrain and discard the map's land-cover appearance.
- The country builder initially exported one selected quadtree level per region. This has now been superseded by the multi-level EGFT export described below; the hierarchy still requires coverage and in-game transition validation.
- The live renderer also owns atmosphere distance/fog, collision/horizon coordination and rollback cleanup. A safe A/B switch must preserve the old renderer until the new terrain has enough valid coverage, and must restore all owned scene/atmosphere state on disable, region change and extension unload.

Decision: do not wire a visually incorrect material or activate the new owner merely to claim an integration milestone. The next implementation slice is a real far-colour/material bridge: either bake/reuse the existing region colour raster as a tile-compatible texture channel, or produce a versioned per-tile colour/land-cover atlas with matching UVs and a verified BeamNG material. Then add the opt-in A/B hand-off at the existing world update call, with the legacy renderer remaining the default and rollback path.

The feature branch HEAD at this audit was `822216bd6394249e6b5d23252a434d8f6230b493`. Latest GitHub Actions runs were still queued; no CI success or in-game NextGen render is claimed. Stable `development` was not modified.


## 2026-12-26 — Reuse the existing region far-colour map for EGFT meshes

The material audit found that the current pack already contains the correct aerial colour product beside the legacy EGF1 far raster: `far/<region>.color.dds`, optionally replaced by `far/<region>.s2.color.dds` when the real-colour product is installed. Rather than inventing a second colour pipeline or shipping another texture copy, the EGFT runtime can reuse the active legacy far renderer's loaded region material.

Added `far.textureBinding(region)`. It exposes the already-loaded home-region material and a closure over the exact existing `texUV` transform. It deliberately performs no disk IO and does not yield from the world update thread. The binding is available only for the active home region after its legacy far raster and colour material have loaded.

Extended `far_quadtree_runtime.toMesh` with an optional checked `uvAt(x, y)` transform. The EGFT tile's projected XY is mapped into the region-wide colour DDS coordinates, rather than incorrectly using its tile-local 0..1 UVs. `far_quadtree_streamer.newBeamNG` can now accept the full native runtime region object, derive the compact EGFT descriptor from `region.descriptor` and `region.data.farQuadtree`, and acquire the matching legacy material/UV binding. Tests cover UV transformation, transform failures, automatic material binding and the native region descriptor adaptation.

This removes the previous colour-map blocker for the active region when its legacy far colour texture is present. It does not yet switch the renderer: the next integration must wait for `far.textureBinding` to become available, create the streamer from the actual `native.farSource().region`, coordinate legacy/NextGen visibility without z-fighting or holes, and clean up on toggle-off, region change and extension unload. Regions without a far colour DDS still need a defined fallback. The exporter also remains single-LOD per region.

No CI result or in-game render is claimed; GitHub Actions was still queued at the last check. Stable `development` remains unchanged.


## 2026-12-26 — First live-world EGFT integration (hidden prewarm)

Added a default-off integration point to the existing `world.lua` frame update. Enable it from the in-game Lua console with `extensions.e2r_world.setNextGenFarPreviewEnabled(true)`; disable it with `extensions.e2r_world.setNextGenFarPreviewEnabled(false)`.

When enabled, the code waits for the active legacy far renderer to load the region's colour DDS/material, derives the EGFT descriptor from the active native region, loads the local EGFT manifest, and incrementally creates up to one real `ProceduralMesh` per frame within an 80 km radius. Newly created objects remain hidden. This deliberately tests the actual BeamNG mesh constructors, material assignment, region-wide UV transform, mounted ZIP reader and object lifecycle without overlapping/z-fighting the production far terrain.

The streamer now supports explicit visibility control for cached meshes. The world integration shuts down and recreates its owner on region changes, retries missing/unready pack assets at a bounded two-second interval, and destroys its objects when the preview is disabled, the extension unloads or the mission ends. The old far renderer remains enabled and untouched throughout. The integration status is available in `extensions.e2r_world.nextGenFarPreviewStats`.

This is a live engine prewarm, not yet a visible terrain replacement or a beta. The remaining gates are: run the hidden prewarm in BeamNG against a region with an EGFT pack, inspect engine errors and mesh counters, then implement multi-level export and a tested coverage-aware visible hand-off. Do not set streamer visibility true from the world integration yet.


## 2026-12-26 — Multi-level offline EGFT hierarchy

The country exporter now interprets `--nextgen-far-level` as the finest exported far LOD and builds every coarser level through L9. Each level is planned on the same projected-world 256 m quadtree lattice, then independently filtered for complete DEM coverage including the existing 75 m smoothing/despike halo. Levels with no fully covered tiles are omitted; the export fails only if no level contains any complete tile. The EGFT manifest records its sorted level list and min/max range, while the region descriptor carries the same range and retains the legacy `level` field as the finest-level compatibility value.

The Lua stream index now validates every tile against the declared level set and invokes the quadtree selector over the exported min/max range. This allows the selector to choose fine available tiles near the camera and progressively coarser parents at distance, instead of pinning every region to one LOD. Existing one-level EGFT manifests remain readable through the legacy `level` fallback.

The finest level is configurable because L0-L4 coverage can be too expensive for large countries; L5 is an 8.2 km tile and is a more realistic first far-field export for large regions. The current selector/runtime is still prewarm-only, and coverage holes, cross-region edge ownership, per-level DEM errors and full in-game transition behaviour remain to be validated. CI and BeamNG results are not claimed.


## 2026-12-26 — Coverage-aware quadtree refinement

The runtime selector now accepts an availability callback. Before splitting a parent node, it verifies that all four immediate child tiles exist in the region EGFT index. If any child is absent, it keeps the complete parent tile instead of selecting a partial child set and leaving a hole. The streaming planner supplies this callback from the validated tile index, so the guard applies to real pack-backed selection rather than only diagnostics.

A regression test builds one complete L6 parent with only three of its four L5 children and verifies that selection falls back to the parent. This prevents a known class of coverage holes at partial DEM/export boundaries. It does not yet prove vertical edge equality or hide T-junctions at mixed-LOD boundaries; those still rely on the exported mesh skirts and require engine-side visual validation. CI and BeamNG execution remain pending.


## 2026-12-26 — Offline same- and mixed-LOD seam validation

Added validate_tile_seams to earthng/far_tile_pack.py. Before the country producer writes any EGFT payloads, it now checks every positive-length shared edge among generated tiles. It extracts the native mesh's full-resolution surface boundary profiles, indexes opposing edges by exact projected-world boundary coordinate, and compares profiles at the union of both sample positions using linear interpolation. This handles same-level neighbours and coarse/fine edge segments, including one coarse edge adjacent to multiple fine tiles. The default allowed difference is tied to one quarter of the two tile approximation budgets, with a 5 cm floor; callers/tests can request a strict explicit tolerance.

Added tests for matching same-level edges, a mixed-LOD partial-edge comparison and rejection of an actual height step. Validation runs after all DEM/native tile builds but before append_tiles writes any archive member. It is an offline geometry gate, not proof of crack-free rendering: it does not yet constrain RTIN boundary vertices or eliminate T-junctions, and exported skirts remain the runtime gap fallback. CI and BeamNG checks are pending.

## 2026-12-26 — Constrained RTIN tile boundaries

The local RTIN mesh builder now expands any triangle edge that lies along a tile perimeter and skips source-lattice boundary samples. It subdivides that triangle edge into consecutive boundary segments, preserving triangle winding, until every perimeter sample is an explicit surface vertex. The skirt builder then follows this complete perimeter chain. This removes independently simplified long boundary edges as a source of T-junctions between adjacent tiles that share the same source sampling lattice, while retaining adaptive RTIN simplification in the tile interior.

The native C ABI and Python wrapper triangle capacities were increased to account for the additional constrained boundary triangles. A Rust regression test checks that all boundary lattice samples exist in the mesh and every consecutive perimeter segment is represented by a surface triangle. This does not yet solve mixed-resolution LOD stitching: a coarse tile and a fine tile still have different perimeter lattices, so a transition/stitch strategy is required there. CI and BeamNG checks remain pending.

## 2026-12-26 — Mixed-LOD seam skirt safety gate

The offline seam validator now also requires each compared tile to declare a finite positive skirt depth. After checking the shared surface profiles against the LOD error budget, it verifies that the shallower of the two skirts extends at least 5 cm beyond the measured edge mismatch. A regression test rejects a mixed-LOD pair whose surface difference is within its configured profile tolerance but whose skirts are too shallow to cover that difference.

This is a defensive crack-mitigation contract, not a true coarse/fine transition mesh. Mixed-LOD boundaries still have different perimeter sampling densities; the current strategy keeps both boundaries explicit and verifies that the serialized skirts can cover the measured height mismatch. A dedicated transition strip or edge-snapping implementation remains a separate future improvement, followed by visual validation in BeamNG.


## 2026-12-26 — Bounded-memory far geometry export

The EGFT country producer now uses two passes. The validation pass builds one native tile at a time and retains only its full-resolution surface grid plus seam metadata; full positions, normals, UVs and triangle buffers are released before the next tile is built. After all same- and mixed-LOD edges pass validation, the serialization pass rebuilds and encodes one tile at a time. `append_tiles` now writes each encoded member immediately instead of retaining a second in-memory list of every binary payload.

This trades additional DEM sampling/native mesh work for a lower geometry-related peak RAM footprint. New tests assert that each tile is built exactly twice and that a seam failure occurs before any ZIP member is written. The resumable part recorder now spools large archive payloads to disk; see the disk-backed country-parts entry below. CI and BeamNG checks are pending, so no measured RAM reduction or successful run is claimed.


## 2026-12-26 — Disk-backed resumable country parts

The country builder's resumable part recorder now writes large binary members to a per-part disk spool instead of retaining block blobs and EGFT tile payloads in the pickle-backed in-memory member list. The part file stores only member metadata and spool paths; replay streams one saved member at a time into the final temporary ZIP. Existing in-memory part records remain readable for backwards compatibility. A missing spool file invalidates the cached part so the region is rebuilt rather than replayed partially.

The spool directory is kept beside the resumable part and is removed with the parts directory only after the complete country archive is committed. A regression test verifies that block and far-tile payloads are absent from the saved metadata and replay byte-for-byte, and that a missing payload invalidates the cache. This bounds the resumable recorder's payload memory, though the final archive writer and individual tile encoder still hold the current member in memory. CI remains queued; no successful test run is claimed.


## 2026-12-26 — Mixed-LOD transition topology design

The current mixed-LOD contract remains deliberately classified as **skirts-only fallback**. Matching/interpolated edge profiles and sufficient skirt depth prevent known height-step failures, but they do not make a coarse/fine mesh pair topologically conforming. Do not enable visible NextGen hand-off on the strength of the seam validator alone.

The next implementation is an offline coarse-edge constraint pass, not a larger skirt:
1. Build the complete set of adjacent tile edge overlaps from projected-world bounds, with deterministic ownership for corners and partial coarse-edge intervals.
2. For each coarse edge, collect every fine-neighbour boundary sample coordinate in the overlap and evaluate the shared source DEM at those world coordinates. The coarse and fine sides must use the same canonical edge heights, not independently interpolated approximations.
3. Insert those coordinates into the coarse mesh perimeter chain. Split the triangle incident to each affected perimeter segment into a winding-preserving fan, interpolating per-vertex normals and UVs from the coarse surface while assigning the canonical edge position/height.
4. Rebuild that edge's skirt from the expanded chain so skirt faces share the exact same top vertices and cover only the remaining vertical fallback.
5. Serialize the stitched geometry in the existing EGFT v1 payload only if the existing index/count limits remain valid; otherwise fail the pack rather than silently dropping constraints.

The acceptance gate must include a 2:1 coarse/fine fixture with curved shared elevation, multiple fine tiles along one coarse edge, partial edge overlap, negative projected coordinates, all four edge orientations, and corner adjacency. Tests must assert identical world-space edge vertex coordinates and heights on both sides, no T-junction along the shared interval, valid triangle winding/indices, and deterministic byte-for-byte output. The current seam/skirt checks remain in place as an independent source-profile safety gate.

No transition topology is implemented by this design note. Runtime preview remains hidden and the legacy renderer remains visible until implementation, CI, and BeamNG visual/performance checks pass.


## 2026-12-26 — First mixed-LOD boundary stitcher

Implemented the first offline geometry pass in `earthng/far_tile_stitch.py` and integrated it into the second pass of `build_and_append_terrain_tiles`.

- The first pass retains each tile's compact sampled surface grid, skirt depth, and z-origin for seam validation and neighbour lookup.
- During the second pass, each full mesh is rebuilt individually. A coarse tile finds finer neighbours sharing a positive-length edge interval in projected-world bounds.
- Fine-neighbour boundary samples are converted into the coarse tile's local XY coordinates. Existing coarse boundary vertices are snapped to the fine neighbour's canonical absolute DEM elevations; fine-only samples are inserted with interpolated normals, palette UVs and planar UVs.
- Every incident coarse boundary triangle is split into a winding-preserving fan over the expanded edge chain. Obsolete skirt vertices are removed by a deterministic index-compaction pass after the new perimeter skirts are built.
- Old skirts are removed and regenerated from the expanded complete perimeter. The EGFT v1 payload and Lua reader remain unchanged.
- Conflicting canonical heights from two fine neighbours are rejected rather than silently choosing one.

Tests added in `earthng/test_far_tile_stitch.py` for a 2:1 coarse/fine shared edge, inserted fine sample, snapping existing coarse knots, winding/index validity, all four edge orientations, multiple fine neighbours along one coarse edge, conflicting canonical heights, deterministic output/attribute alignment, unchanged same-level neighbours, and negative projected coordinates.

Known limits / required follow-up:
- This is the first implementation slice, not yet a fully validated production stitcher. The new tests and integration have not been executed in this session; CI must pass before relying on it.
- Add explicit fixtures for all four edge orientations, multiple fine neighbours along one coarse edge, partial overlaps, corner adjacency, and deterministic serialized output.
- Verify skirt regeneration and UV/normal continuity in BeamNG, then profile build-time and pack size.
- Mixed-LOD preview remains hidden; legacy far renderer remains visible. Do not enable visible hand-off yet.


## 2026-12-26 — Mixed-LOD cache invalidation

Added `far_tile_stitch` to the country builder's `_PART_CODE` fingerprint. Before this fix, a cached region part could be reused after the stitcher changed because the stitcher module itself was not included in the cache key. That could silently ship pre-stitch EGFT tiles even though the source code had been updated. A regression assertion now verifies the stitcher is a build dependency. Existing part payloads remain safe: their cache key changes and the affected region is rebuilt. This does not alter `development` or the stable runtime.


## 2026-12-26 — Partial mixed-LOD edge overlap

A source review found that the first stitcher implementation filtered coarse boundary vertices to the fine-neighbour overlap itself. For a partial overlap whose interval falls between two coarse lattice knots, that can leave only one coarse vertex and incorrectly reject an otherwise valid 2:1 transition. The stitcher now retains the coarse vertices bracketing the overlap, while still inserting only fine-neighbour samples inside the shared interval. Added a regression fixture with a fine tile covering only the middle half of a coarse edge; it checks the canonical endpoints and midpoint are present and all triangle indices remain valid.

The same review found that far_tile_stitch.py was missing from the country builder's _PART_CODE cache fingerprint. It is now included, with a regression assertion, so cached region packs cannot silently reuse pre-stitch geometry after the stitcher changes. These are source-level fixes only; CI and in-game validation are still pending.


## 2026-12-26 — Selected-coverage readiness gate

The EGFT streamer now reports a strict `ready` state for the current camera selection. Readiness is true only when every tile selected by the coverage-aware quadtree has a successfully created mesh, no selected tile is missing from the manifest, no creation remains queued, and no operation remains pending. It counts cached selected keys explicitly; the total object cache is not used because it can contain stale tiles left behind after camera movement.

This is a prerequisite signal for a future renderer hand-off, not an automatic switch. The hidden prewarm remains opt-in and the legacy far renderer remains visible. Tests cover multi-frame bounded prewarm before readiness and reject readiness when a selected root tile is absent. CI and BeamNG runtime verification are pending.


## 2026-12-26 — Mixed-LOD corner consistency and readiness telemetry

The stitcher now validates corner elevations across different edge groups before snapping either edge. This closes an order-dependent case where two finer neighbours could meet at one coarse corner, disagree in height, and otherwise overwrite the same coarse vertex in whichever order the groups happened to be processed. Added a regression test with a right-side and bottom-side fine neighbour that report different elevations at the shared coarse corner; the build must reject it.

The runtime streamer now reports `ready=true` only when every currently selected tile has a successfully created mesh, no selected tile is missing from the manifest, and there are no queued or pending creates. It explicitly counts selected cached keys rather than total cache size, since the latter may include stale tiles after camera movement. The world preview telemetry reports `coverage ready (still hidden)` when this gate is met. This does not trigger a renderer hand-off; the preview remains hidden until the remaining geometry, CI, and in-game acceptance gates pass.


## 2026-12-26 — Readiness also waits for stale mesh retirement

Tightened the coverage-ready gate: it now also requires all stale cached meshes from the previous camera selection to have been removed successfully. This matters when the camera moves across LOD boundaries; a total cache count or a fully populated new selection is insufficient while old parent/child geometry remains resident. Added a regression test that moves the camera, blocks removals with a zero removal budget, confirms readiness stays false while stale meshes remain, then allows cleanup and confirms readiness becomes true. This remains a telemetry gate only, not a visible renderer hand-off.


## 2026-12-26 — EGFT mesh placement and coordinate precision

Tracing the exporter clarified the coordinate contract: `plan_geographic_coverage` adds the region frame origin only while choosing globally aligned quadtree tile keys, then subtracts that origin from each planned tile origin before `build_terrain_tile` writes `record.bounds`. Therefore EGFT record bounds and the active far texture UV callback are already in the landing region's local frame. The `gridAnchor` belongs to quadtree selection only and must not be subtracted again during mesh placement.

The runtime adapter now keeps decoded vertex XY tile-local and places the ProceduralMesh at `record.bounds[1:3]` in the region-local frame. The region colour UV callback receives the region-local tile origin plus each tile-local vertex coordinate. This avoids sending large per-vertex coordinates to BeamNG's float mesh constructors while preserving the exporter/runtime frame contract. Tests assert tile-local vertex coordinates, region-local object origin, and the colour UV transform. CI and BeamNG validation are pending; visible hand-off remains disabled.


## 2026-12-26 — NextGen export exposed in the country build CLI

Added `--nextgen-far-level 0..9` to `earthng/country_fetch.py build`. The named-place build path forwards the option through `build_place` into the offline country exporter; planned route/box builds forward it through `selection_build` to every selected region. The selection receipt identity now includes the requested finest NextGen LOD, preventing an installed EGF1-only section from being reused as if it contained an EGFT pack. The option is rejected for non-build commands. Added a regression test that verifies selected-region builds pass the requested level through to the country builder.

This makes EGFT generation invocable when the required source DEM coverage and native far-mesh kernel are available. It does not generate data automatically during `install.py`; that installer still overlays runtime files onto the installed planet baseline when private developer assets are absent.


## 2026-12-26 — Installer validates NextGen runtime packaging

The planet installer now verifies that the ZIP contains the quadtree selector, EGFT Lua reader, mesh adapter, stream planner and streamer, and that `world.lua` includes the NextGen preview integration hooks. A planet archive with the legacy far renderer and HUD markers but a missing NextGen runtime module now fails verification before installation. Added a test for both a complete runtime module set and a deliberately incomplete archive.


## 2026-12-26 — Readiness-gated visible hand-off and rollback

Added an explicit `extensions.e2r_world.setNextGenFarHandoffEnabled(true)` path. It refuses to switch unless hidden prewarm is active and the current camera selection has a non-empty, complete set of successfully created EGFT meshes, with no pending creation/removal or stale cached objects. The hand-off reveals the prepared NextGen meshes, resets the legacy far renderer, then applies the shared far visibility/fog envelope for the 80 km NextGen radius. The legacy renderer is suspended only after the new meshes are revealed. Disabling the hand-off hides NextGen first, restores the normal visibility envelope and lets the legacy renderer rebuild. Region changes and preview shutdown automatically roll back to the legacy renderer before discarding the old streamer. Empty tile selections are explicitly not considered ready. Added streamer regression tests for empty coverage and visibility failures.

This is an opt-in engineering hand-off, not a public beta: actual material appearance, large-area coverage, frame-time impact and rollback behaviour still require BeamNG in-game validation. The default remains legacy-visible with NextGen hidden.


## 2026-12-26 — Make-before-break visible LOD replacement

The streamer no longer reveals each newly created tile immediately. Every new ProceduralMesh remains hidden until the entire desired selection for the current camera is resident. It then changes visibility for the complete desired set and stale set in one update, and only afterwards deletes stale objects within the configured removal budget. If any visibility operation fails, already changed objects are rolled back and stale objects are retained. While replacement coverage is incomplete, the old visible set remains intact. This applies both during the initial visible hand-off and while driving after NextGen is active. The readiness predicate also includes deferred and budget-limited stale removals. Tests cover a camera move that requires multiple new tiles, empty selections, visibility failures and stale cleanup.


## 2026-12-26 — Visibility-consistent readiness and EGFT index validation

Tightened the hand-off readiness gate: a complete tile selection is not enough if any ProceduralMesh visibility operation failed. The streamer now checks that every cached tile's actual tracked visibility matches the current desired set and requires the visibility transaction to succeed before reporting ready. Added a regression test for a failed reveal during the update loop, in addition to the direct setVisible failure test.

Fixed an EGFT encoder validation bug: negative signed triangle indices were previously converted to uint32 before the negative check, allowing NumPy to wrap them into huge positive indices. Triangle indices are now validated in their original numeric representation for finite, integral, non-negative values and uint32 range before conversion. Added negative, fractional and overflow regression tests.

CI is still queued; these changes are not yet reported as passing.


## 2026-12-26 — Recoverable visibility state

The streamer now marks a tile's visibility state as uncertain if an engine visibility call fails, including when rollback itself fails. Readiness remains false while any cached tile has an uncertain visibility state. Subsequent visibility reconciliation retries the engine call even if the last tracked boolean already matches the requested value, allowing recovery instead of trusting stale bookkeeping. Added a regression assertion that a failed reveal can be reconciled by a later successful hide.


## 2026-12-26 — First real EGFT pack build procedure

Added `docs/NEXTGEN_TERRAIN_FIRST_PACK.md` with the exact Windows developer prerequisites and commands to build the native Rust DLL/mapbuilder, prepare Python 3.13, choose one small extract section, generate L5–L9 EGFT tiles, and verify region/EGFT manifests. It explicitly distinguishes runtime installation from DEM/EGFT generation and keeps the first test scoped to one section rather than risking a whole-country build. No real regional pack has yet been generated from this environment; the procedure requires the developer checkout's local source/DEM cache and Windows native toolchain.


## 2026-12-26 — Fail-fast native kernel preflight

`country_fetch.py build --nextgen-far-level N` now loads and checks `earthng_native.dll` / `earthng_far_local_mesh` before `tile_source`, PBF acquisition/cutting, or DEM fetching. Missing native capability fails immediately with the exact Cargo build command. Added a regression test that patches the kernel as absent and asserts source acquisition is never entered. This avoids starting an expensive country build that cannot possibly produce EGFT.



## 2026-12-26 — Mixed-LOD seam preflight correction

The first Dublin EGFT export planned 11 complete L5 tiles and 2 complete L6 tiles, then stopped because the pre-stitch seam validator compared the coarse L6 DEM edge against a finer L5 edge using linear interpolation and reported a 2.942 m difference. That comparison was premature: mixed-LOD edges are specifically reconciled by the offline boundary stitcher, which inserts finer edge samples and snaps the coarse edge to the finer neighbour's canonical elevations.

Changed the preflight seam validator to check equal-LOD neighbours only. Mixed-LOD validation now happens inside `stitch_tile` against the actual resulting boundary vertices, with a strict 0.1 mm elevation match to every canonical fine sample. Equal-LOD seam checks, conflicting fine-neighbour/corner checks, and skirt rebuilding remain in place. Added a regression test proving mixed-LOD preflight is skipped while equal-LOD discontinuities still fail.

Commits: `ab6550206352b86f7807b0fe9bbe93de7bb12ea2`, `7a18bdfe70632681a1a7e99eccc9052d7805c351`, `64c18578a58156219bd4440cac77aac02b4a9703`.

GitHub Actions runs `52006407573` (Tests) and `52006407550` (NextGen Windows app) were created for the final commit and are pending. Do not treat the fix as CI-verified until those runs finish. BeamNG visual seam validation is also still required.


### 2026-12-26 — Canonical DEM heights on same-LOD tile boundaries

- Dublin's repeated L5(83,723)/L5(82,723) preflight failure isolated a same-LOD edge mismatch (2.942 m), not a mixed-LOD comparison.
- Root cause in the far mesh path: RTIN simplified each tile independently, then boundary constraints inserted explicit perimeter lattice vertices while their heights still came from each tile's independently interpolated RTIN surface.
- The far-local mesh builder now restores every constrained perimeter lattice height from the canonical input geometry grid before computing reference error, normals and vertex positions. Interior RTIN simplification remains unchanged.
- Added a Rust regression test building adjacent tiles with identical shared source-edge heights but deliberately different interiors; both output boundary profiles must match the source edge exactly.
- This should eliminate LOD-induced same-level perimeter drift. It does not prove that the cached DEM sampler itself returns identical values for the same world coordinate; that remains covered by the next real Dublin build.
- CI and the Dublin export are pending. Stable `development` remains untouched.

## 2026-12-27 — In-game runtime mismatch after Dublin pack installation

A fresh BeamNG log from an actual map load confirms that the active renderer is still the legacy far renderer: it reports `active=true`, `state=ready`, five levels and 47,554 triangles. The loaded `extensions.e2r_world` table does not expose `setNextGenFarPreviewEnabled`, `updateNextGenFarPreview`, `nextGenFarPreviewStats` or the hand-off API. The streamer module is also unavailable to that running game instance. This is not evidence that the EGFT ZIP is corrupt; it shows that the running planet runtime does not match the current feature-branch source.

The repository's current `mod/lua/ge/extensions/e2r/world.lua` does contain the preview API and calls the EGFT streamer. `mod/lua/ge/extensions/e2r/far_quadtree_streamer.lua` and its reader/mesh-adapter dependencies are present. The supported installation path is the root `install.py`: it overlays the checkout's `mod/` tree onto the installed `earthng_planet.zip`, verifies the NextGen API markers and all five required runtime modules in both the built and installed ZIP, backs up the previous planet archive, and asks for a game restart. Building the country EGFT pack or the native DLL alone does not update this planet runtime.

Next validation action on the developer machine: from the experimental checkout root, run `py -3.13 install.py`, restart BeamNG, and re-run the read-only API diagnostic. Do not hand off visibility yet. Once the API is present, enable hidden preview and inspect `nextGenFarPreviewStats`; the first Dublin pack only contains 11 L5 and 2 L6 tiles, so incomplete coverage outside that small export is expected. Stable `development` remains untouched.

The same map log also reports `Old forest file format detected` followed by `no forest files loaded`. This is a separate vegetation-pack/runtime compatibility issue and must be traced independently; it is not evidence that the EGFT terrain streamer failed. Repeated companion-server connect/disconnect messages also remain present and are a separate offline-mode cleanup item.

## 2026-12-27: NextGen far module identity mismatch

- In-game diagnostics confirmed that `require('ge/extensions/e2r/far')` and `require('ge.extensions.e2r.far')` return distinct Lua module tables (`same=false`).
- The slash-path module owns the initialized legacy far renderer state: `textureBinding(activeRegion)` returns a valid material binding.
- The dotted-path module has independent local state: the same call returns nil. This exactly explains the NextGen constructor error `the active far region is not initialized`, while the world module still holds the valid active region.
- Fixed `far_quadtree_streamer.lua` to require the canonical slash-path module used by `world.lua`: `require('ge/extensions/e2r/far')`.
- Code commit: `7ccffe06fe3efd66f1083e329474f5a48adccf4c`.
- Runtime verification is pending: update the installed mod from `feature/nextgen-terrain`, restart BeamNG, enable hidden preview, and confirm the streamer advances beyond `waiting for EGFT assets`. No handoff is enabled by this fix.
- Stable `development` branch remains untouched.

## 2026-12-27 — Sparse regional EGFT coverage selection

The first Dublin preview showed 8 created tiles and 108 "missing" candidates. Those were not 108 failed downloads: the selector expanded its 80 km square over areas outside the small regional ZIP, and it could not descend through an absent coarse parent even when some finer child tiles existed.

The quadtree selector now distinguishes an absent parent with indexed descendants from a node outside the regional pack. It descends through sparse edge coverage when the parent is absent, selects only actual indexed tiles, and omits branches with no tile descendants. When a parent tile exists, the previous complete-four-child refinement rule remains unchanged, so partial child sets cannot punch holes in a valid parent surface. The stream index precomputes ancestor coverage from manifest tile keys.

Added a regression fixture with three L5 children, no L6 parent, and a wide camera radius. It requires all three regional tiles to be selected and outside-pack quadrants to be ignored without reporting false missing assets.

This fixes regional selection/readiness accounting; it does not create terrain data outside the exported region. Wider-area and global far coverage still requires additional offline EGFT packs and DEM coverage. The visible hand-off remains disabled until regional visual coverage, seams, performance and rollback are validated.


## 2026-12-27 — NextGen physics isolation and recovery plan

The first visible Dublin handoff exposed two independent gaps: the 13-tile regional pack cannot replace the legacy 80 km horizon, and NextGen far meshes were not explicitly excluded from static collision.

- `collision.lua` documents that BeamNG's static collision rebuild includes every visible `ProceduralMesh` in the scene unless its collision type is disabled before mesh creation.
- The NextGen BeamNG engine adapter created visible far `ProceduralMesh` objects without setting `collisionType=None`. Those far triangles could therefore be picked up by `be:reloadCollision`, despite being intended as visual-only terrain. This is a credible code-level cause of the reported invisible impacts and violent vehicle reactions.
- Fixed `far_quadtree_streamer.lua` to set `collisionType=None` before `createMesh`. Added a regression test that asserts the collision field is applied before geometry creation.
- Added `docs/NEXTGEN_TERRAIN_RECOVERY_PLAN.md` defining the full completion sequence: physics isolation; honest distinction between selected-asset readiness, regional coverage and horizon readiness; separate far DEM footprint; continuous coarse LOD pyramid; bounded asynchronous streaming and RAM cache; far building/forest representations; near/far curvature and seam integration; release gates.
- The Dublin pack remains a prototype with 11 L5 and 2 L6 tiles. Its selected tiles being resident does not mean the 80 km horizon is covered. The legacy renderer must not be retired on the basis of the current regional `ready` flag alone.
- Stable `development` remains untouched. The code and documentation changes are on `feature/nextgen-terrain`. Native/BeamNG runtime verification and CI are pending.


## 2026-12-27 — Separate regional tile readiness from horizon coverage

A runtime handoff test showed `ready=true` with only 11 selected Dublin EGFT tiles. The selector intentionally omits branches outside the sparse regional pack, so this status only means the selected in-pack assets are resident. It does not mean the configured 80 km horizon is covered. The old handoff gate incorrectly treated the former as the latter, reset the legacy renderer, and applied an 80 km visibility envelope to the sparse NextGen mesh set. This directly explains the reported empty space beyond the loaded tile cluster.

Fixes on `feature/nextgen-terrain`:
- `far_quadtree_streamer.lua` now reports `assetsReady` separately from `horizonReady` and `horizonRadius`.
- Horizon readiness requires an explicit `farQuadtree.horizonComplete=true` certificate and a declared `horizonRadius` at least as large as the runtime selection radius. The exporter does not issue this certificate yet, so current packs correctly remain non-handoffable.
- `world.lua` refuses to reset/suspend the legacy renderer unless that certificate passes for the full 80 km envelope.
- The preview state now says `regional EGFT tiles ready (horizon incomplete; legacy retained)` rather than implying full coverage.
- Added tests for absent, sufficient, and undersized horizon certificates.
- Regression tests also assert visual-only ProceduralMesh collision is disabled before geometry creation.

This is a safety gate, not the finished terrain solution. Next work is to build a far DEM footprint independent of OSM/content coverage, export its coarse LOD pyramid, validate continuous tile coverage and transitions, then issue the horizon certificate only after those offline checks pass.


## 2026-12-27 — Independent far DEM acquisition and terrain-only LOD footprint

Implemented the first exporter stage that separates far terrain from OSM content bounds:
- `far_tile_pack.expand_dem_index()` adds a synthetic DEM-only coverage entry to a copy of the source index. It expands global z12 acquisition by 80 km plus a 150 km margin for whole snapped L9 tile overhang, and separately limits regional LiDAR acquisition to the horizon plus 20 km. Both buffers account for Web Mercator scale at latitude. The original OSM index is not mutated.
- `country_fetch._build_rest()` fetches global z12 DEM and available Mapterhorn regional detail against that expanded DEM-only index whenever NextGen far export is requested.
- `far_tile_pack.expand_geographic_coverage()` expands the region's content bounds in its projected frame by the 80 km runtime horizon.
- `fast_sources.Terrain.covers()` verifies every required global z12 fallback tile (including the bilinear tile halo) is actually present. It does not confuse OSM coverage with terrain coverage.
- `build_country._region_end()` plans each requested LOD through L9 over the expanded footprint, exports only tiles with complete DEM source coverage, and writes `horizonComplete` only if every planned tile at every requested level is covered.
- Added `earthng/test_nextgen_far_coverage.py` for expansion, non-mutating DEM index, and missing-source coverage checks.

Important limits: the new code has not yet been run on a real Dublin pack; GitHub Actions verification is pending. A full horizon can still be uncertified if any global source tile is missing. The first expanded pack must be audited for tile counts, archive size, LOD parent/child coverage, seams and performance before any in-game handoff. Stable `development` remains untouched.

## 2026-12-27 — Runtime streaming telemetry and polar coverage guard

- Added per-stage EGFT streamer timings: archive read/decode, mesh conversion, engine object creation, visibility changes, removals, and whole update. Stats include last, cumulative, max and call counts plus active budgets.
- Added Lua lifecycle assertions for the telemetry fields. This is measurement groundwork; no unsafe increase to synchronous create budget or worker load was made.
- The far DEM planner now rejects a requested footprint beyond the global Mercator elevation source limit instead of clipping it and issuing a false complete-coverage certificate.


## 2026-12-27 — Background EGFT worker pipeline

- Initially added `farRead` for chunked archive staging, then advanced the active streamer to `farPrepare`: worker VMs now read, decode, validate and numerically prepare EGFT tiles into EGM1.
- The legacy `farRead` branch remains for compatibility. The active streamer accepts `farPrepared` results; without a worker pool, the original synchronous EGFT read/parse path remains available.
- Worker VMs never create scene objects or touch visibility/collision state. GE Lua owns the final BeamNG value construction and ProceduralMesh lifecycle.
- Worker jobs are submitted nearest-first and do not fall back to synchronous ZIP IO when the configured pool is busy.
- Protocol and streamer tests cover staged worker output and delayed GE mesh creation. CI/runtime results are pending.

## 2026-12-27 — Bounded decoded-tile RAM cache

- Added a byte-accounted LRU for decoded EGFT FFI arrays. The default cap is 128 MiB and can be overridden by the streamer configuration.
- When a far mesh leaves the scene, its decoded tile may remain in the LRU. Returning to that tile can skip the worker archive read and EGFT parse.
- Cache accounting distinguishes raw EGFT (both UV arrays) from prepared EGM1 (one transformed UV array), plus positions, normals and triangle indices. Oversized entries are not retained; oldest entries are evicted until the configured byte limit is met.
- Engine creation failures retain otherwise-valid decoded payloads for retry. Streamer shutdown releases the decoded cache.
- Added a deterministic test for byte-bound enforcement, eviction, and cache retrieval. CI and in-game memory/performance impact remain unverified.

## 2026-12-27 — Worker-side EGFT decode and mesh preparation

- Added the worker-safe EGM1 preparation module. A worker reads the source EGFT tile, validates/decodes its arrays, applies tile z-origin and sink, selects the requested UV source, and applies the active region colour-map affine UV transform.
- Prepared output is a compact binary payload with tile identity, transformed positions, normals, one UV set, and triangle indices. The worker yields periodically during vertex/index preparation and writes the result in bounded chunks.
- GE Lua reads and validates EGM1, then performs only the engine-specific value construction and ProceduralMesh creation. Scene objects, visibility and collision state remain GE-only.
- The streamer now submits `farPrepare` jobs and accepts only `farPrepared` results. The legacy `farRead` worker branch remains for compatibility; the no-worker synchronous fallback remains unchanged.
- Added installer validation for the new runtime module and tests for EGM1 transforms, worker staging and streamer integration. CI and in-game profiling are pending; no FPS improvement is claimed yet.


## Bounded EGM1 staging and parsing

- EGM1 encoding now emits bounded 60 KiB pieces directly from the final FFI arrays. It no longer concatenates positions, normals, UVs and indices into a second full-size Lua string before writing.
- The GE streamer parses staged EGM1 files incrementally: it reads the fixed header, allocates final FFI arrays, then copies bounded file chunks directly into those arrays. It no longer calls `read('*a')` or creates a full intermediate payload string.
- File parsing rejects truncated arrays, trailing bytes, mismatched tile identity, invalid counts, non-finite geometry and out-of-range indices.
- Added LuaJIT tests for bounded-piece encoding, direct file-backed parsing, geometry round-trip and truncated/trailing payload rejection.
- Runtime memory and frame-time improvements remain unmeasured in BeamNG. The FFI arrays and final BeamNG mesh structures still coexist during scene-object creation, so this removes a redundant full-payload string but does not eliminate all geometry duplication.


## Camera-motion-aware far tile preparation priority

- The streamer tracks consecutive region-local camera positions and estimates bounded ground-plane velocity.
- A short prediction horizon (default 1.25 s, hard-capped at 2 s) is used to prioritize worker preparation among tiles already selected by the current coverage selector.
- Teleport-sized camera jumps and implausible speeds clear the prediction rather than creating a misleading forward vector.
- This is deliberately a scheduling hint only: it does not expand selected coverage, count speculative tiles as ready, or reveal meshes outside the current selection.
- Added a regression test for forward prediction, the bounded horizon and teleport reset.
- True out-of-envelope speculative prefetch remains a separate future stage; runtime performance has not yet been measured.


## Bounded speculative prefetch ahead of camera

- The streamer now runs the same manifest-backed quadtree selector around the short predicted camera position, using a separate small prefetch radius (default 12 km).
- Only tiles present in the validated regional index are eligible. No network requests or companion server are introduced.
- Current selected/visible tile reads are submitted first. Speculative reads are a lower-priority tail, capped independently (default one submission per update) and still bounded by the total worker submission budget.
- Speculative jobs only read and prepare EGFT payloads into the worker staging area. They do not create scene objects, enter the visible cache, or alter the selected tile set.
- Staged speculative payloads are retained only while their tiles remain in the current selection or the current predicted prefetch window; stale jobs/files are cancelled or discarded.
- Readiness and handoff gates count pending work only for tiles selected at the current camera position. Background speculative jobs cannot delay a valid current selection, and cannot make an incomplete selection ready.
- Added a regression test asserting that a speculative job can be pending while the current selected tile remains ready, with no scene mesh creation.
- This is bounded prefetch within the pack's exported footprint. It cannot fill holes or fetch tiles absent from the regional archive; the Dublin pack must still be rebuilt with the terrain-only DEM expansion before it can provide meaningful forward coverage.
- CI and in-game profiling are pending; no loading-time or FPS improvement is claimed yet.


### Adjacent-leaf LOD balancing
- The runtime quadtree selector now performs a post-selection 2:1 neighbour-balance pass.
- When edge-adjacent selected leaves differ by more than one level, the coarser leaf is replaced by its four children only if every child exists in the manifest-backed tile index. The replacement preserves the coarse leaf's exact footprint.
- If any child is absent, the original coarse leaf remains unchanged; no partial split or coverage hole is introduced. Unresolved balance is counted in the selector diagnostic result.
- Added tests for successful balancing and unavailable-child preservation.
- This reduces extreme adjacent LOD jumps but is not a crack-free transition topology: even a 2:1 edge can still contain T-junctions. Explicit edge stitching/transition triangles remain required before visible handoff.
- CI and in-game profiling are pending; stable `development` remains untouched.


### Mixed-LOD boundary topology stitching
- The offline EGFT builder runs a bounded-memory second pass and applies `earthng/far_tile_stitch.py` to each tile against the retained seam profiles.
- A coarser tile adopts every finer-neighbour edge sample over the shared interval, snaps shared coarse knots to the same canonical DEM heights, inserts missing boundary vertices, and splits the incident surface triangles into a winding-preserving fan. The perimeter skirts are rebuilt from the expanded boundary chain.
- The EGFT payload schema is unchanged; no expensive topology work is moved into the BeamNG Lua runtime.
- Regression coverage includes partial edge overlap, multiple fine neighbours, all four edge orientations, conflicting source heights/corners, deterministic attributes, and a direct assertion that the stitched coarse boundary contains only the expected consecutive edge segments (no long edge crossing a fine sample).
- This is an edge-constrained fan stitch, not a generic arbitrary polygon remesher. The 2:1 selector balance and manifest-backed availability checks remain important prerequisites. Same-level edge consistency and four-way corner behaviour still require pack-level validation.
- CI is pending; no claim of runtime crack-free rendering or performance improvement until the updated pack is built and inspected in BeamNG. Stable `development` remains untouched.


### Far-field content preservation audit
- Source inspection found that the legacy `far.lua` already generates far forest canopy, built-up roofs/walls, and distant landmark silhouettes from EGF1 raster data.
- The current handoff calls `M.far.reset()`, which deletes the shared legacy far scene group and clears its raster state. Because those content meshes share per-band objects with legacy ground, the reset removes them too.
- EGFT v1 currently contains terrain geometry only. It does not replace the legacy canopy/roof/wall/landmark layer.
- The next integration step is to split legacy far output into independently owned terrain and content meshes, keep EGF1 raster loading active in a content-only mode, and make the transition reversible. The detailed design and acceptance tests are recorded in `NEXTGEN_TERRAIN_RECOVERY_PLAN.md`.
- No code or runtime behaviour changed in this audit. NextGen handoff remains gated and must not be treated as a complete world-content replacement. Stable `development` remains untouched.


### Legacy far-content retention during NextGen terrain handoff
- Added `far.lua` content-only generation: existing EGF1-derived forest canopy, built-up roofs/walls and landmark code remain available, while legacy ground material quads and terrain skirts are suppressed.
- Added reversible `setContentOnly` mode. Existing combined legacy batches are hidden and retired through the existing bounded deletion queue; the next update rebuilds the content-only batches from the retained raster state.
- NextGen handoff no longer calls `far.reset()` to discard the entire legacy renderer. It keeps the EGF1 content path alive while EGFT owns the terrain surface; rollback hides NextGen and restores full legacy terrain generation.
- Added LuaJIT regression coverage for content-only canopy generation and the reversible object-retirement switch.
- Tests/CI and in-game validation are pending. This does not yet prove all distant town/forest silhouettes are correct, and the Dublin pack still lacks the certified horizon coverage required for handoff. Stable `development` remains untouched.


### Textured far-content preservation follow-up
- A follow-up source audit found that EGF1 rasters with a colour-map material represent forest/building lift as a smooth displacement (LQ) rather than the explicit raised-cell path used by untextured rasters.
- Since content-only mode suppresses the textured ground mesh, that displacement alone would disappear and no canopy/roof/wall geometry would be emitted. far.lua now also exposes the existing lift as raised content geometry only while content-only mode is active; normal legacy rendering is unchanged.
- Added a regression fixture with a synthetic textured EGF1 raster containing both forest and built-up cells. It asserts canopy, canopy-side, roof and wall meshes are emitted and the legacy colour-map ground mesh is not.
- The current implementation still retires combined legacy objects before rebuilt content-only batches are revealed, so a temporary content gap is possible. Content does not yet have an independent scene ownership group, and landmark continuity still needs a dedicated test and in-game verification. This is not yet a make-before-break content handoff.
- CI for the latest commits is queued; no test result is claimed yet. Stable development remains untouched.


### Independent far terrain/content scene ownership (2026-12-27)
- `far.lua` now partitions each completed far band by material: ground and legacy terrain skirts remain in `E2R_far`; forest canopy, canopy sides, town roofs/walls, and landmark meshes are submitted to a separate `E2R_far_content` SimGroup.
- The staged batch keeps the existing one-object-per-frame creation budget. Content and terrain are independent objects, not merely two material lists inside one ProceduralMesh.
- During a switch to content-only mode, existing content objects remain visible while legacy terrain objects are hidden and queued for bounded deletion. The replacement content batches are built and revealed before the previous content objects are retired. This removes the previously documented content-gap window for batches already owned by the new split renderer.
- Rollback remains reversible: full legacy terrain batches are built, revealed, and then replace retained content-only objects. Reset explicitly deletes both ownership groups.
- Regression coverage now checks terrain/content batch partitioning, content-first retention during the switch, and actual SimGroup ownership for spawned ProceduralMesh objects. Landmark parts are included in the content group.
- CI and BeamNG validation are pending. Existing saves/sessions must be restarted with the updated Lua module so the scene is initially built with split ownership. Collision policy for the new content group still needs in-game verification. Stable development remains untouched.


### Make-before-break rollback gate
- The previous rollback hid NextGen immediately after requesting legacy content-only mode to be disabled. That could leave a temporary hole while the full legacy terrain bands were still rebuilding.
- Rollback is now staged: request full legacy mode while NextGen remains visible; keep the NextGen streamer alive and visible; wait until the legacy renderer reports all configured levels present and no active build/staging job; only then hide NextGen and restore the previous visibility/fog envelope.
- Disabling preview during handoff no longer shuts down the streamer immediately. The world update continues the rollback check even after preview is disabled, then shuts down the streamer after the legacy terrain is ready.
- Region changes use the same gate before retiring the old NextGen streamer, avoiding an unconditional hide during the legacy rebuild.
- This source-level gate still needs runtime verification, especially when legacy EGF1 data is missing or a region change occurs mid-build. It intentionally prefers keeping the last visible terrain over forcing a potentially empty rollback.

- The rollback readiness check also requires non-zero terrain face counts at every configured legacy LOD, not merely level-plan entries. `far.status()` now exposes per-level face counts so an empty placeholder level cannot satisfy the gate.


### Deferred content-mode rollback (2026-12-27)

The rollback controller no longer resets the legacy far renderer when a content-only build/staging batch is active. It keeps NextGen visible, records a pending content-mode restore, and retries `setContentOnly(false)` from the normal update loop after the in-flight legacy batch becomes idle. Only then does the controller wait for populated legacy terrain faces at every configured LOD before hiding NextGen. This avoids discarding in-flight content, prematurely clearing the shared fog/visible-distance envelope, and forcing an unnecessary raster reload during rollback. Runtime verification and CI remain pending.


## Preserve far-content continuity during rollback (2026-12-27)

A follow-up lifecycle check found that `far.setContentOnly(false)` hid and queued the currently visible content-only objects before the full legacy terrain/content replacement batch had been built. The NextGen terrain stayed visible, so this did not expose a ground hole, but distant forest/town/landmark silhouettes could disappear during rollback. The content ownership filter now retains existing `_content_` objects in both directions. The normal batch reveal publishes the replacement set first, then hides and queues the previous content set. The regression test now verifies that rollback leaves old content visible and does not enqueue it for deletion before replacement. CI is pending; BeamNG runtime continuity remains unverified.


## Adaptive GE-thread mesh creation budget (2026-12-27)

The EGFT streamer already measures read, mesh conversion, scene creation, visibility, removal, and whole-update time. Its fixed default of one scene object per frame could nevertheless leave capacity unused when a tile is cheap to create. The create queue now starts conservatively at one object, then derives the next frame's object count from an exponential moving average of measured engine-create time. The configured default target is 4 ms with a hard cap of four objects per frame; an explicit `createBudget` setting remains the hard cap, so existing constrained test/runtime configurations retain their limits. Expensive tiles continue to be created one at a time. Mesh creation remains on the GE thread because scene objects must be created there; archive reads and EGM1 preparation remain in workers. Added a deterministic regression test for conservative startup and increasing the count after cheap measured creates. CI and in-game frame pacing are pending.


## Distant building silhouette proxies (2026-12-27)

The legacy EGF1 landmark path now uses a distance-based detail tier. Towers within 20 km retain their window-band geometry; beyond 20 km they keep the existing low-poly box walls and roof but omit window rows, which do not contribute readable detail at that range. The builder reports the number of distant proxy landmarks in `far.status().landmarkProxies`. A regression test verifies that a 40 km landmark produces a visible box/roof proxy with zero glass faces, while the existing near-landmark glass tests remain in place. This is a first building-silhouette optimization, not yet a full proxy system for ordinary low-rise buildings or distant forests. CI and in-game visual/performance checks are pending.


## Coarse far-forest silhouette tier (2026-12-27)

The legacy EGF1 far renderer now retains forest canopy geometry through L4, the coarsest 1.6 km mesh level. L0-L3 keep the existing 16 m canopy treatment; L4 uses a deliberately low 6 m canopy proxy so kilometre-scale forest cells preserve a readable raised silhouette without becoming 16 m vertical slabs. Town/building raising remains capped at L3 and is not expanded to kilometre-wide cells. The textured-raster content-only path uses the same coarse forest lift.

Added a LuaJIT regression fixture with a 1.6 km EGF1 raster. It verifies that L4 emits canopy and canopy-side meshes, uses the 6 m proxy tier, and does not accidentally emit town roofs. CI and BeamNG visual/performance validation are pending; no FPS or forest-distance improvement is claimed until tested in-game. Stable `development` remains untouched.


## Coarse low-rise building silhouette proxies (2026-12-27)

L4 no longer has to choose between a flat town-colour pixel and a kilometre-wide roof slab. When the EGF1 built-up share indicates development, the coarsest 1.6 km level now emits one bounded low-rise cluster proxy for that cell. Its footprint scales with built-up share and is capped at 160 m; its height is capped at 24 m. The proxy uses the existing far roof/wall materials and is emitted in content-only mode even when the raster uses a satellite colour texture. Detailed town raising remains unchanged at L0-L3.

Added a LuaJIT regression using a textured 1.6 km raster with one built-up cell. It verifies roof/wall proxy output, absence of the legacy ground texture in content-only mode, and a footprint no larger than 160 m rather than the full 1.6 km cell. CI and in-game appearance/performance checks are pending. Stable `development` remains untouched.


## 2026-12-27: Upstream source installed into dormant runtime namespace

- Preserved pristine BeamNG.Earth source at pinned revision `8c09ea1d64a49fd1f9ee9e0eda95ba7edce76d9`.
- Installed 18 original client Lua files under `mod/lua/ge/extensions/beamngEarth/` without edits. All 18 active-path blob hashes were checked against the pristine vendor copies and match.
- These modules are dormant: no EarthNG extension requires them yet. This is deliberate because upstream farfield consumes protocol-4 `.cdae`/TSStatic/material lifecycle, while EarthNG uses local ZIP/EGFT. No companion server is introduced.
- Added `docs/NEXTGEN_TERRAIN_UPSTREAM_PORT_STATUS.md` describing the exact compatibility boundary and native dependency findings.
- Native core sources remain pristine references. Full upstream `earthfast` is a 355-source-file PyO3 crate with sibling `roadsys`/`radio` crates and GPU/codec dependencies. Its far modules depend on shared geometry, imagery and terrain helpers; they cannot be dropped into EarthNG `kernels` as isolated files.
- No test/CI or in-game pass is claimed for this source-copy phase. Visible hand-off remains gated off.


## 2026-12-27: Far-field producer dependency closure expanded

- Added upstream Python producer dependencies under `vendor/beamng-earth/server/`: DEM, imagery, DAE/CDAE, fast/native facade, dmath/dnp, heightmap, geodesy, mapcells, season, staging, revisit/revisitpack, cache, netfetch, regional imagery, tilepack/aerial packs, DEM provider helpers, profiling and related support. Total pristine vendor snapshot: 40 Python modules.
- Added upstream native dependencies under `vendor/beamng-earth/native/earthfast/`: selector/state machine, global/local far mesh, PVS, horizon/geotile frames, levels, far content/restore/stand-in, DEM/terrain helpers, texture/imagery and shared kernels. Total pristine native source snapshot: 26 Rust files.
- Verified all 85 vendored source files (Lua, Python and Rust) against the pinned upstream Git tree by Git blob SHA: 85/85 exact matches, zero mismatches.
- Critical compatibility finding: upstream `farfield.build_tile` calls `earthfast.far_local_mesh`; upstream far selection/horizon/global tile paths call additional upstream native APIs. EarthNG's existing `earthng_native.dll` is not an API-compatible drop-in. The upstream Python dependency layer therefore remains vendor-only and dormant until its native ABI and offline EGFT writer boundary are implemented.
- No gameplay companion server is introduced. No CI or BeamNG in-game pass is claimed. Visible handoff remains gated off.


## 2026-12-27: Native far-field host closure and ABI audit

- Vendored the full upstream native `lib.rs` root (436 KB) byte-for-byte, preserving the PyO3 registration table and the original `rtin_core` implementation.
- Vendored the complete upstream `native/earthfast/src/host/` subtree: 29 Rust files including nested trackers and credits. Verified 29/29 Git blob SHA matches against pinned upstream.
- Confirmed the upstream selection API used by `farfield.select` is `earthfast.far_select` from `host/farselect.rs`, not a direct call to `farsel::far_select_nodes`. The wrapper coordinates the farstate/swap-group lifecycle.
- Confirmed upstream `far_local_mesh` signature and return contract differs from EarthNG's current `earthng_far_local_mesh`: upstream includes `eps`, optional `fine_limit`, `precision`, `quantum` and returns an 11-item tuple including full grid, sink, skirt depth and normal error. Do not silently adapt by mapping `eps` to EarthNG `max_error`.
- Integration boundary is now explicitly documented: expose original upstream Python/Rust ABI, then adapt only the final `Built` record to EGFT. The offline build may use host state but must not start the companion network listener.
- No native build, CI run or in-game verification is claimed in this phase.


### Source inventory verification after host closure

The previous 85-file verification was the pre-host snapshot. After adding the pristine native crate root and the complete host subtree, the current verified vendor inventory is **112 upstream source files**: 18 Lua, 40 Python, and 53 Rust files, plus the separately authored vendor README and upstream MIT LICENSE. All 112 source blobs match the pinned upstream tree exactly (112/112, zero mismatches). The complete host subtree accounts for 29/29 exact Rust files. Current feature HEAD: `ee2310346d315a68618998bfed15c155341d8285`. The stable `development` branch remains unchanged at `6577959173a2e2fa505afacb09ce9ed3f855cc75`.


## 2026-12-27: isolated native far-terrain crate wiring

- Added `vendor/beamng-earth/native/earthfast/clearance.rs` as an exact upstream source file, required by `host/farselect.rs`.
- Preserved upstream Cargo manifests for the sibling `roadsys` and `radio` crates to document the original full-crate dependency boundary.
- Added `vendor/beamng-earth/native/earthfast-farfield/Cargo.toml` with the minimal dependencies for the farfield module closure, and `lib.rs` path-including the original far-local, far-global, quadtree selection, PVS, geotile, level, deterministic-math and complete host modules.
- Added `root_helpers.rs` containing exact source excerpts for the original `release`, `view_distance`, `rtin_core`, and `py_hypot` helpers (including `frexp_exp` and `ldexp1`). The pristine full upstream `lib.rs` remains untouched alongside these excerpts.
- Registered the upstream Python-facing mesh, selection, horizon, host-state and PVS entry points in the isolated module. This is source wiring only; compilation has not been run.
- Remaining hard dependency before producer use: exact WGS84 ENU conversion helper closure (`geodetic_to_enu`, `enu_to_geodetic`) plus the upstream fast-module version/capability contract. Until these are ported and the crate compiles, do not load this partial module as a drop-in `earthfast` replacement.


### Native farfield source wiring verification

- Current vendor subtree contains 120 files. Of these, 116 files whose paths correspond to pinned upstream files are exact Git-blob matches; the four non-matches are the maintained vendor README and the three intentionally authored isolated-crate files (`Cargo.toml`, `lib.rs`, `root_helpers.rs`). Zero copied upstream files mismatch.
- The upstream `native/earthfast/src/` snapshot now contains 54 Rust files including the newly copied `clearance.rs`; 29/29 host subtree files remain present.
- Isolated native crate source wiring has no GitHub Actions run and has not been compiled. Do not mark the native port build-verified.
- Stable `development` branch remains at `6577959173a2e2fa505afacb09ce9ed3f855cc75`.


## 2026-12-27: WGS84 ENU closure and farfield-only capability adapter

- Copied the exact upstream WGS84 ENU frame helpers and vector kernels from `lib.rs` into `root_helpers.rs`, preserving formulas, Heikkinen inverse conversion, array-length checks, and operation order. Registered all four original Python entry points.
- Added exact upstream vectorized `view_distances`; registered `geotiles::geo_tile_info` and the second PVS texture-query function after auditing the actual `farfield.py` call surface.
- Audited every `fast.*` call made by upstream `farfield.py`. Added a capability-based compatibility shim rather than setting a fake global `VERSION`: only the farfield-specific named checks are satisfied by the isolated module, and all unrelated version checks still delegate to original `fast.require`.
- Added unit tests for the adapter's success, missing API, and strict passthrough cases.
- Added Linux + Windows GitHub Actions workflow for `cargo check`, release build, and Python adapter tests. First run is pending; compilation is not yet verified.


## 2026-12-27: narrowing native host closure after first compiler feedback

- First CI run confirmed the manifest path issue; fixed `[lib].path = "lib.rs"`.
- The next compile showed that wiring all of upstream `host/mod.rs` pulled unrelated modules (CDAE, GPU, compressed recording/staging, far-restore) and dependencies. Replaced that broad registration with a dedicated host-state module including only the original `farselect`, `farstate`, `msgs`, `pyjson`, `restore`, and `restore_tiles` modules. No Host listener or network server is registered.
- The host far-state source still contains its optional `conn_send` helper. A non-constructible `Wire` sentinel satisfies its type-level branch; it cannot match an actual runtime connection, so the existing Python writer fallback is used. This keeps the original far selection and swap-group algorithms without enabling a companion server.
- The compiler identified one iterator type issue in upstream `farlocal.rs`. Preserved the pristine original file unchanged and added a build-only copy differing at one line: borrowed iteration with explicit dereference before f32 conversion. No algorithm or numerical order change.
- The corrected closure is queued for another Linux/Windows CI pass.


## 2026-12-27: first isolated native CI results

- Ubuntu: `cargo check` passed, release `cargo build` passed, and capability adapter unit tests passed.
- Windows: `cargo check` passed; release build was still in progress at the time of this log update.
- Added `earthng/test_farfield_native_smoke.py`: it imports the built extension, verifies the expected upstream farfield symbols, confirms the partial extension does not expose a fake `VERSION`, and verifies the compiler-compatibility copy differs from pristine upstream `farlocal.rs` at exactly one documented line.
- Workflow now includes this native import/export smoke test on both operating systems. Second run is pending/in progress.
