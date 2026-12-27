# NextGen Terrain: recovery and completion plan

Status: active implementation plan for `feature/nextgen-terrain`. This document supersedes any assumption that the first 13-tile Dublin EGFT pack is a playable replacement for the legacy far renderer.

## Product target

Replace the legacy far-landscape subsystem with a BeamNG.Earth-quality terrain pipeline while retaining EarthNG Plus content and runtime:

- Keep EarthNG roads, road markings, buildings, bridges, tunnels, infrastructure, materials, vegetation assets, and the existing Lua/native runtime.
- Improve elevation fidelity, terrain geometry, horizon visibility, far-field LOD, and terrain texturing using audited BeamNG.Earth algorithms and compatible source data.
- Ship offline-built, versioned terrain assets in ordinary EarthNG ZIP mods. No companion server is required while driving.
- Keep the near physical TerrainBlock and its collision authoritative. Far terrain is visual-only.

## What the Dublin test actually proved

The first regional pack contains 13 EGFT tiles (11 L5 and 2 L6). The runtime successfully read and created the selected meshes, and the handoff code accepted the current selection. That proves the binary reader, native mesh conversion, object creation, and basic visibility path can run in BeamNG.

It does **not** prove:
- continuous terrain coverage beyond the small Dublin export;
- a complete 80 km far-field footprint or a real horizon;
- robust transitions between the near TerrainBlock and EGFT meshes;
- safe collision isolation;
- correct vegetation/building silhouettes or final visual quality;
- acceptable streaming time, frame pacing, or memory use.

The current exporter only writes a tile when its full square plus sampling halo is covered by the region DEM store. On the small Dublin extract, that leaves 11 L5 and 2 L6 tiles; no usable L7-L9 tiles fit. The runtime's 80 km selection radius is therefore much larger than the actual data footprint. A regional selection can be internally ready while the surrounding world is still outside the pack. Readiness must never be confused with horizon completeness.

## Work sequence

### 1. Physics isolation — critical first fix

NextGen far tiles are visual-only and must never enter BeamNG static collision.

- Set `collisionType = None` on each NextGen `ProceduralMesh` before `createMesh`. BeamNG's existing `collision.lua` documents that visible ProceduralMesh objects are otherwise included in `be:reloadCollision` regardless of scene group or material.
- Keep near TerrainBlock, road collision, building collision proxies, and existing collision ownership unchanged.
- Add a regression test that verifies the collision field is set before mesh creation.
- Verify in BeamNG that NextGen mesh creation/reveal does not add far triangles to collision rebuilds, does not trigger extra far collision work, and produces no invisible impacts or vehicle impulses.

Acceptance: no NextGen far mesh contributes to static collision; near driving collision remains unchanged.

### 2. Honest coverage model and safe renderer handoff

Separate these states in code and telemetry:

- `assetsReady`: all EGFT records selected for the current camera position are decoded and resident.
- `regionCovered`: the selected surface covers the declared regional footprint without holes.
- `horizonReady`: the data covers the configured far-field/horizon envelope, including required coarse LODs and boundary transitions.
- `handoffSafe`: all geometry, material, visibility, seam, and near/far transition gates pass.

The existing `ready` field currently describes only the selected in-pack tiles. It must not authorize retiring the legacy horizon by itself.

- Derive a validated coverage footprint from EGFT tile bounds and the parent/descendant index.
- Carry explicit region coverage bounds/masks in the manifest; do not treat unindexed space as if it were rendered.
- Make the runtime selector clip to the actual regional footprint and expose outside-coverage distance/area separately from missing/corrupt assets.
- Keep legacy horizon available outside the NextGen footprint until a deliberate hybrid composition or full replacement is implemented.
- Make handoff atomic and reversible. Do not delete the legacy renderer before the new renderer owns every pixel in the replacement envelope.

Acceptance: a partial regional ZIP can be previewed without falsely claiming full horizon coverage or leaving the rest of the world empty.

### 3. Offline DEM footprint and LOD pyramid

The OSM/content region and the far-terrain DEM footprint are different products. Far terrain must extend beyond the detailed road/building region.

- Add an explicit far-data coverage target around the region, initially configurable (for example 80 km), rather than deriving it only from OSM cells.
- Fetch/cache DEM data for that footprint, with source provenance and vertical datum metadata.
- Generate coarse parent levels over the full available far footprint and progressively finer levels toward the detailed region.
- Permit coarse tiles at the edge where source data exists by using an explicit valid-data mask and clipped/transition boundaries. Do not fabricate elevations outside source coverage.
- Preserve canonical shared-edge samples across adjacent tiles and levels.
- Validate that each child replacement has a complete parent fallback and that every declared coverage component has a valid coarse root.
- Export in resumable, bounded-memory batches. Use available CPU workers for independent DEM sampling/mesh builds, but cap memory and disk throughput.

Acceptance: the pack has a continuous coarse surface across its declared footprint, with no gaps at parent/child transitions and no claim beyond actual DEM coverage.

### 4. Runtime streaming and frame pacing

The current BeamNG streamer performs ZIP reads, decoding, mesh adaptation, and object creation synchronously in its update path, with a creation budget of one tile per update. This is a prototype, not the final high-throughput streamer.

- Measure time separately for archive read, decompression, mesh conversion, object creation, visibility swaps, and deletion.
- Move CPU-heavy decode/conversion into bounded worker jobs where BeamNG's Lua VM ownership rules permit it; keep engine object creation on the engine thread.
- Add a RAM cache with byte limits, predictable eviction, and reuse across camera movement.
- Prefetch tiles by camera velocity/direction and distance, prioritizing the near edge of the far field.
- Use adaptive per-frame creation budgets based on frame time and queue depth, not a fixed unmeasured limit.
- Keep make-before-break transitions, but only within verified coverage; do not evict the last valid fallback surface.
- Report queue depth, bytes resident, read/decode/create milliseconds, cache hits, and outside-coverage metrics.

Acceptance: no multi-second empty squares during camera movement; bounded frame-time spikes and bounded memory.

### 5. Far-field visual content

Terrain geometry alone is not the complete BeamNG.Earth appearance.

- Preserve near EarthNG roads/buildings/bridges/tunnels and recompute their terrain clearances where the improved DEM changes the ground.
- Add far terrain colour/land-cover data with consistent UVs, normals, haze, and Earth curvature.
- Add low-cost far representations for built-up areas and major structures so towns do not disappear into empty fields at distance.
- Add far forest/canopy silhouettes and density/height representation, while retaining the existing detailed vegetation near the player.
- Keep coastlines, lakes, rivers, ridges, and mountain silhouettes consistent between adjacent LODs.
- Treat imagery, DEM, land-cover and vegetation assets as separately licensed data inputs; the upstream MIT code license does not grant rights to third-party datasets.

Acceptance: from ground level and high altitude, the far landscape reads as continuous geography, with recognizable mountain silhouettes, forests, water and built-up areas.

### 6. Near/far terrain and curvature integration

- Define one coordinate, vertical datum, curvature, refraction, and camera-height contract shared by near TerrainBlock and far mesh placement.
- Ensure the far mesh sink/overlap closes visual seams without changing physics height.
- Add edge profile, normal, T-junction, and mixed-LOD transition tests.
- Validate the near-to-far ring while stationary, moving, climbing, and flying.
- Never solve a seam by arbitrarily raising seam tolerance or smoothing away real DEM features.

Acceptance: no visible cracks, floating sheets, sudden steps, or disagreement between visible ground and near physics.

### 7. Release gates

Do not replace the legacy renderer by default until all gates pass:

1. Rust/native and Python test suites pass.
2. ZIP/manifest/coverage validation passes for real regional packs.
3. Physics isolation is verified in BeamNG.
4. Same-LOD and mixed-LOD seams pass automated and visual tests.
5. Regional coverage, coarse fallback, and horizon extent are truthful and continuous.
6. Streaming and memory budgets are measured on representative hardware.
7. Visual comparison against BeamNG.Earth is completed from matched camera positions and altitudes.
8. Existing EarthNG roads, structures, vegetation, and BeamMP/multiplayer behaviour remain intact.
9. Rollback to the legacy renderer remains available until the replacement is proven.

## Implemented: terrain-only DEM footprint (2026-12-27)

The country exporter previously generated all requested levels through L9, but planned them only inside OSM/content coverage and filtered them through the OSM coverage polygon. Coarse parent levels therefore existed only over the same small footprint as roads/buildings. This was not a far horizon.

The exporter now:
- expands each region's projected content bounds by the configured 80 km horizon radius to form a separate rectangular terrain-only footprint;
- expands global z12 acquisition by 80 km plus a 150 km margin for snapped L9 tile overhang, while limiting optional high-resolution Mapterhorn regional acquisition to the horizon plus a 20 km margin;
- checks every planned tile's full bounds and bilinear halo against actual cached global z12 DEM tile availability, rather than OSM coverage;
- exports complete tiles at each requested level through L9 and records the terrain footprint, horizon radius, and an explicit completeness certificate;
- leaves the certificate false if any planned tile/level lacks full DEM coverage, so runtime handoff remains blocked.

Regression tests cover projected footprint expansion, DEM index isolation, and missing global DEM tiles. This is the first actual terrain-only expansion stage, not yet proof of a visually complete BeamNG horizon. The full 80 km pack must still be built and checked for archive size, tile coverage, edge continuity, mesh transitions, and runtime performance before handoff.

## Runtime profiling added (2026-12-27)

The EGFT streamer now records per-update CPU timings for tile archive read/decode, mesh conversion, BeamNG object creation, visibility changes, removal, and total update time. Each phase exposes last-call, cumulative, maximum and call-count fields in the streamer stats, along with active create/remove budgets. This is diagnostic instrumentation only; no worker count or frame budget was raised without measurements. A Lua lifecycle regression test asserts the timing fields are populated.

The DEM footprint planner also refuses to certify coverage beyond the global Mercator elevation source latitude limit rather than silently clipping the polar edge and claiming a complete horizon.


## Current implementation state

- EGFT v1 serializer/reader, native RTIN far-mesh kernel, seam checks, sparse quadtree selection, and a BeamNG preview streamer exist.
- Dublin's 13-tile pack validates the basic data path only.
- The latest runtime test exposed a physics-isolation defect: visible NextGen ProceduralMesh objects were not registered with the collision manager and therefore were not hidden during static collision rebuilds. The streamer now sets `collisionType=None` before `createMesh`; this change has a regression test and still needs an in-game physics verification.
- The current regional pack cannot replace the legacy 80 km horizon. Full DEM footprint, coarse coverage, safe hybrid rendering, and performance work remain outstanding.
- All work stays on `feature/nextgen-terrain`. Stable `development` is not to be merged, reset, or otherwise changed during this experiment.

## Background EGFT worker pipeline (2026-12-27)

The streamer uses the existing tileworker VM pool for `farPrepare` jobs. Worker VMs read mounted EGFT payloads in bounded chunks, decode and validate the arrays, apply tile z-origin/sink and the region colour-map UV transform, then write a compact EGM1 prepared payload. GE Lua reads and validates EGM1, constructs the BeamNG-specific point/face/UV values, and owns ProceduralMesh creation and visibility. Worker VMs never create scene objects or touch collision state.

Jobs are submitted nearest-first. If the configured pool has no free worker, the tile remains queued instead of falling back to synchronous ZIP IO. The no-worker fallback retains the original synchronous EGFT path. The legacy `farRead` worker branch remains for compatibility. This stage moves EGFT parsing and numeric preparation away from the game-engine update thread, but engine-specific value construction and object creation still run on GE Lua; no performance gain is claimed until CI and in-game profiling confirm it.

### Bounded decoded-tile cache

The streamer now retains decoded EGFT arrays after a mesh is unloaded, using a byte-accounted LRU capped at 128 MiB by default. It accounts for raw EGFT arrays (including both UV sets) and prepared EGM1 arrays (one UV set), plus indices; it refuses oversized entries, evicts oldest entries to stay within the cap, and releases everything on streamer shutdown. A camera revisit can therefore reuse decoded geometry rather than reading and parsing the same archive tile again. This cache is an optimization alongside worker-side mesh preparation; engine-specific mesh value construction and object creation remain on GE Lua. Tests have been added, but CI and in-game memory measurements are still pending.

### Worker-side EGFT preparation

The far streamer now submits `farPrepare` jobs. Worker VMs read EGFT assets, validate/decode the arrays, apply z-origin/sink and the region colour-map UV transform, and serialize a compact EGM1 payload. The preparation loops yield periodically and staged output is written in bounded chunks. GE Lua validates EGM1 and performs the BeamNG-specific FFI value construction and ProceduralMesh creation; no worker touches the scene graph, visibility, or collision state. The old `farRead` job remains compatible, and a no-worker synchronous fallback remains available. This moves decode and numeric preparation away from the game-engine update thread, but the per-vertex BeamNG value construction and object creation still run there. Tests and profiling are pending, so performance gains are not yet established.


## Far-field content preservation audit (2026-12-27)

A source-level audit identified why distant towns and forests disappear when the NextGen terrain handoff is used:

- The existing legacy far renderer already builds more than a coloured ground surface. In `mod/lua/ge/extensions/e2r/far.lua`, `buildLevel` emits raised forest canopy meshes (`e2rfar_canopy` and `e2rfar_canopy_side`), built-up roofs and walls (`e2rfar_roofs` and `e2rfar_walls`), and `buildLandmarks` emits distant tower/building silhouettes.
- These content meshes are currently mixed into the same per-band `ProceduralMesh` objects as the legacy terrain/material meshes. They are not independently owned scene objects.
- The current NextGen handoff calls `M.far.reset()`. That deletes the complete `E2R_far` group and clears the loaded EGF1 raster state, so it removes the canopy, roofs, walls and landmarks along with the old ground.
- EGFT v1 currently carries terrain positions, normals, UVs and triangle indices only. It has no far-content layer or building/forest proxy records. The NextGen handoff therefore has no replacement for those silhouettes.

### Required integration design

Do not duplicate the near OSM building/vegetation pipeline or generate a second independent set of world features. Reuse the already packaged EGF1 far rasters and the existing, tested legacy content-generation rules, but split ownership at the mesh/material boundary:

1. Partition each built far band into terrain meshes (colour-map/class ground and terrain skirts) and content meshes (forest canopy, built-up roofs/walls). Keep landmark batches as a separate content category.
2. Add a content-only far mode. In that mode the legacy renderer continues loading its EGF1 raster data and updating distant content as the camera moves, but does not emit legacy ground surfaces or terrain skirts.
3. Keep content-only objects in their own scene ownership group so NextGen can replace terrain without resetting raster state or deleting content.
4. Make the switch reversible and make-before-break: build/reveal content-only replacements before retiring combined legacy objects where possible. On rollback, restore full legacy terrain generation before hiding NextGen terrain.
5. Keep far content visual-only and verify its collision policy independently; the NextGen terrain collision fix does not automatically prove legacy content meshes are collision-safe.

### Acceptance tests

- A synthetic EGF1 forest raster produces a canopy content mesh in content-only mode but no legacy ground mesh.
- A synthetic built-up raster produces roof/wall content meshes while the legacy ground material mesh is omitted.
- Landmark batches remain available in content-only mode.
- Toggling content-only mode off restores normal full-terrain generation; toggling it on does not clear EGF1 raster state.
- Handoff and rollback preserve content object ownership, avoid duplicate ground surfaces, and never leave both terrain renderers visible over the same envelope.
- In BeamNG, inspect distant forest edges, town silhouettes, towers, camera movement, and collision rebuild behaviour.

This audit is a design prerequisite, not an implementation claim. Until this layer is split and tested, the NextGen renderer must not be described as preserving the complete far-field world content.


### Implemented: preserve legacy far content during terrain handoff (2026-12-27)

The first implementation stage now exists on `feature/nextgen-terrain`:

- `far.lua` has a reversible content-only mode. It keeps the EGF1 raster state and emits the existing canopy/roof/wall content meshes while suppressing legacy ground-material quads and terrain skirts.
- Existing combined legacy objects are hidden immediately and sent through the existing bounded deletion queue. The mode clears the old level plan so the next legacy update rebuilds content-only bands.
- A test-facing `buildContentLevels` entry point exercises the same content-only mesh path without changing the normal full-terrain builder.
- The NextGen handoff now switches the legacy renderer into content-only mode instead of calling `far.reset()`. The EGF1 content system remains active while EGFT supplies the terrain surface.
- Rollback hides NextGen first and restores full legacy generation. If a legacy batch is mid-flight, the rollback falls back to a full legacy reset/rebuild rather than leaving a partially switched renderer.
- Added regression tests for canopy-only mesh output and reversible retirement of combined legacy objects.

This is the first source-level split, not yet proof that every building/forest class survives visually. The tests must pass, the installed Lua modules must be refreshed, and BeamNG must verify content density, camera movement, collision rebuilds and the terrain/content overlap. NextGen handoff remains blocked by the existing incomplete 80 km horizon certificate in the current Dublin pack.


### Follow-up findings: textured rasters and remaining handoff gaps (2026-12-27)

A further audit found that textured EGF1 rasters encode raised forest/building influence as a smooth terrain displacement. When the legacy ground mesh is suppressed, that displacement must be materialized as content geometry. far.lua now does this only in content-only mode, and a regression fixture covers a textured raster containing both forest and built-up cells.

The first implementation is deliberately narrower than the target design above:
- Content-only batches still use the legacy far scene ownership. They are not yet in an independent E2R_far_content group.
- Existing combined batches are hidden/retired before replacement content-only batches are revealed. A temporary content gap is possible; make-before-break is not complete.
- Landmark generation remains in the normal far update path, but dedicated continuity tests and in-game verification are still pending.
- Legacy content collision behaviour has not been independently verified in BeamNG.

Therefore this work is an intermediate content-retention step, not completion of the content-layer split or proof of visual parity. The 80 km horizon certificate, full regional pack, CI, and in-game checks remain release gates.


### Implemented: independent far terrain/content ownership (2026-12-27)

The legacy far builder now separates completed band meshes by material before scene creation:
- Ground classes, colour-map ground and legacy terrain skirts are owned by `E2R_far`.
- Forest canopy/canopy sides, town roofs/walls, and landmark tower/glass parts are owned by `E2R_far_content`.
- The existing staged one-object-per-frame creation path is retained; each object is assigned to its owning SimGroup before mesh creation.
- Entering content-only mode keeps existing `_content_` objects visible, hides/queues only terrain objects, and rebuilds the content-only batches. At reveal, replacements become visible before old content is hidden and queued for deletion.
- Rollback rebuilds/reveals full legacy terrain and then retires the content-only set. Reset removes both scene groups.

Regression tests cover material partitioning, separate SimGroup ownership, retention of existing content during replacement, and landmark parts being routed through the content path. This is now a source-level make-before-break content handoff for newly built split batches. It is not yet a BeamNG runtime proof: restart with the updated Lua, inspect forest/town/landmark continuity, and verify collision rebuild behaviour for the separate content group. The horizon certificate and complete regional terrain pack remain independent blockers for NextGen handoff.


### Implemented: wait for legacy terrain before hiding NextGen on rollback (2026-12-27)

Rollback previously hid NextGen before the full legacy terrain renderer had rebuilt, which could create an empty horizon. The handoff controller now requests full legacy mode first and keeps NextGen visible. It waits until `far.status()` reports every configured legacy level present and no build/staged batch active, then hides NextGen, restores the prior visibility/fog envelope, and shuts down the streamer if preview was disabled. The world update continues this gate after preview disable; region changes also wait rather than immediately destroying the old streamer.

This is a source-level readiness gate, not a guarantee under missing/corrupt legacy EGF1 data. In that case the controller deliberately keeps the currently visible NextGen surface rather than hiding it and exposing an empty horizon. BeamNG runtime validation remains required.

The rollback gate is stricter than a level-count check: every configured legacy LOD must report actual non-zero terrain faces, and the renderer must have no active build/staged batch. An empty plan entry or a level with no terrain geometry cannot authorize hiding NextGen.


### Implemented: defer content-mode rollback until legacy batches are idle (2026-12-27)

`world.lua` no longer calls `far.reset()` when `setContentOnly(false)` refuses a switch because a legacy build/staging batch is active. Instead it records `nextGenFarRestoreContentPending`, keeps NextGen visible, and retries the mode switch from `updateNextGenFarPreview` on subsequent frames. Once the legacy renderer is idle, it restores full legacy mode and waits for every configured LOD to contain real terrain faces before hiding NextGen. This preserves the active content batch and avoids clearing the shared far fog/visibility envelope during rollback. This is a source-level lifecycle fix; CI and in-game rollback testing are still required.
