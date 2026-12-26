# BeamNG.Earth terrain port matrix

Status: initial source inventory, 2026-12-26  
Reference: `TecnaGamer/BeamNG.Earth` @ `8c09ea1d64a49fd1f9ee9e0eda95ba7edce76d9b`  
Target: `YoonYoonov/earthng-plus` @ `feature/nextgen-terrain`

This is a file-level port ledger, not a claim that the listed code has already been imported. The upstream repository is MIT-licensed at the pinned revision; copied code must retain its copyright and licence notice. Data, imagery, model and texture licences are separate.

## 1. Runtime terrain and streaming

| Upstream source | Responsibility established from source | EarthNG destination / action | Status |
|---|---|---|---|
| `mod/beamng_earth/lua/ge/extensions/beamngEarth/terrain.lua` | Moving near TerrainBlock, physics/visual terrain separation, terrain material binding | Port to `mod/lua/ge/extensions/e2r/` with EarthNG naming and current world lifecycle | Not ported |
| `.../terrainfiles.lua` | Lifetime/ownership of delivered terrain files | Port into EarthNG local-pack asset lifecycle; replace network ticket ownership with pack references | Not ported |
| `.../terrainpatch.lua` | Collision ground patches for remote BeamMP vehicle islands | Adapt only after BeamMP collision architecture comparison; preserve current stable BeamMP behaviour | Not ported |
| `.../farfield.lua` | Client quadtree tile lifecycle, LOD swaps, prefetch, hysteresis, visibility and budgets | Replace current `e2r/far.lua` clipmap, not layer another renderer on top | Source audited; first selector slice ported, runtime not integrated |
| `.../horizon.lua` | Engine visible distance and atmospheric horizon integration | Port to EarthNG level/environment setup | Not ported |
| `.../geotile.lua`, `.../tileindex.lua` | Global tile placement across anchors and spatial lookup | Port with EarthNG coordinate-frame adapter | Not ported |
| `.../groundcover.lua` | GroundCover integration with terrain surface layers | Adapt to EarthNG ground classes/materials and existing vegetation assets | Not ported |
| `.../farcars.lua`, `.../plantstream.lua` | Far player-car / plant streaming examples | Audit dependencies; do not replace EarthNG buildings or props | Not ported |

## 2. Upstream producer and geometry pipeline

| Upstream source | Responsibility established from source | EarthNG destination / action | Status |
|---|---|---|---|
| `server/heightmap.py` | World-locked near physics heightmap sampling and export | Move producer into existing offline country build; output EarthNG-packaged heightmaps | Not ported |
| `server/farfield.py` | Dynamic quadtree selection, tile mesh construction, LOD error and swap groups | Port selection/mesh rules; prebuild or locally generate tile products during map export | Selector, RTIN local mesh kernel, DEM-sampling tile producer and versioned EGFT tile/manifest serializer implemented; country-pack integration and Lua reader remain open |
| `server/farpvs.py` | Potentially-visible-set selection using terrain occlusion | Adapt to offline precomputation plus client-local visibility queries where feasible | Not ported |
| `server/dem.py` | Mapterhorn/AWS source acquisition, cache, source classes and fallback | Compare directly with current `mapterhorn_*.py`; reuse upstream behaviour where stronger | Partial independent prototype exists |
| `server/dsmground.py` | DSM-to-ground filtering | Replace/validate current `mapterhorn_ground.py` against upstream implementation and source classes | Partial independent prototype exists |
| `server/hrdem.py`, `server/mtarchive.py`, `server/mtrelease.py` | Regional high-resolution elevation and archive release access | Port into offline acquisition with source/licence manifest | Partial independent prototype exists |
| `server/genground.py` | Generated ground appearance from source imagery and land-cover/building/road masks | Port/adapt ground classification and far/near appearance without replacing EarthNG authored road/building materials | Not ported |
| `server/fartex.py` / `native/earthfast/src/fartex.rs` | Far tile texture warping, mip generation and encoding | Integrate into map-pack far texture builder | Not ported |

## 3. Native kernels

| Upstream source | Responsibility | Action | Status |
|---|---|---|---|
| `native/earthfast/src/terrainblock.rs` | TerrainBlock lattice and Torque terrain file | Port compatible kernel/build integration | Not ported |
| `native/earthfast/src/farglobal.rs` | Global quadtree mesh, clipping, normals and geometric error | Port as core far-mesh kernel | Not ported |
| `native/earthfast/src/farlocal.rs` | Local anchor-plane far mesh | Port as core local mesh kernel | RTIN simplifier, split45 surface sampler, normal-space error, palette UVs, full-resolution normals, indexed mesh, four independent skirts, height quantisation and TerrainBlock sink ported into Rust kernels; producer/runtime integration remains open |
| `native/earthfast/src/fartex.rs` | Texture warp/mip/encode kernels | Port as far texture kernel | Not ported |
| `native/earthfast/src/demtiles.rs` | DEM tile selection/decoding | Port where current Python/native adapters do not match | Not ported |

The upstream RTIN kernel from `native/earthfast/src/lib.rs` is adapted into `rust/crates/kernels/src/far_rtin.rs`. `rust/crates/kernels/src/far_mesh.rs` now assembles the full local tile payload: adaptive faces, full-grid shading normals, palette and planar UVs, four independently closed edge skirts, quantised geometry and optional TerrainBlock sink. The mesh is exported through `earthng_far_local_mesh`; `earthng/native_tool.py` exposes it as `Kernels.far_local_mesh()` when a rebuilt native DLL is present. This is a callable offline mesh primitive, not yet invoked by `earthng-mapbuilder far` or written into the country ZIP.

The `earthfast` crate contains additional supporting modules. The dependency closure must be determined from Rust module declarations and Python call sites before copying/building the crate; the table above is only the first directly relevant slice.

## 4. Offline runtime adaptation

The reference `server/README.md` identifies `earthd` as a companion server and protocol 4 producer. EarthNG's runtime must not require this process. Ported server functions must be classified as:

- **Offline producer:** run during existing map download/build/export and write versioned assets into the EarthNG pack.
- **Client runtime:** Lua chooses the required local tiles, performs prefetch/atomic swaps, updates visibility and releases unused objects.
- **Offline equivalent required:** any feature whose upstream behaviour assumes a live server must receive a documented local-pack equivalent before acceptance.
- **Not applicable:** unrelated upstream services/features, with explicit reason in the port ledger.

No hidden fallback to the current five-level clipmap is allowed to count as a completed port.

## 5. EarthNG content preservation gates

- Keep EarthNG building models, meshes, texture/material assignments and XY placement.
- Keep EarthNG road topology, markings, materials, bridge decks and tunnel geometry.
- Rebuild terrain-dependent road profiles, clearances and supports against the new DEM without silently moving XY geometry.
- Keep EarthNG vegetation and prop assets; adapt distant stand-ins/aggregates only where needed to reproduce the reference's landscape readability.
- Keep BeamMP and ZIP-mod workflows; test against the stable development baseline without modifying that branch.

## 6. First vertical slice

Target scene: Switzerland / Alps.

Required chain:
1. Fetch and classify source DEM with provenance and vertical datum.
2. Build the near world-locked heightmap and terrain surface.
3. Build local quadtree far terrain with reference-compatible mesh error, curvature, texture and skirts.
4. Build the outer/global far tiles and horizon selection for the selected map coverage.
5. Package all required local assets and manifests.
6. Load/swap/retire tiles in EarthNG Lua without a companion process.
7. Verify EarthNG roads, buildings, bridges, tunnels and vegetation remain aligned.
8. Compare against the pinned upstream scene and old EarthNG screenshot at the same camera pose.

## 7. First imported implementation slice

- `mod/lua/ge/extensions/e2r/far_quadtree.lua` ports the upstream distance-based quadtree selection contract: 256 m L0 base, L0–L9 standard levels, K(L) refinement thresholds, near exact levels L-1/L-2, 25% refinement hysteresis, optional horizon-disc selection and per-node line-of-sight culling.
- `mod/lua/ge/extensions/e2r/far_quadtree_mesh.lua` adds a standalone regular-grid tile builder using the EarthNG `createMesh` record shape, alternating TerrainBlock split45 triangulation, sampled normals, a 2x reference-surface error estimate and perimeter skirts. It is a compatible first geometry slice, not yet the upstream native RTIN mesh or full `far_local_mesh` implementation.
- Both modules are deliberately standalone. Neither is called by `e2r/far.lua`; no packaged quadtree tiles or far textures are generated or streamed yet.
- `earthng/test_far_quadtree.py` adds coverage, exact near-level, hysteresis, horizon-cull and curvature-radius tests. `earthng/test_far_quadtree_mesh.py` adds mesh counts, skirt depth, geometric error, plane normals and missing-sample checks. Tests are authored but have not yet been executed in this environment.
- Upstream MIT licence text is retained at `third_party/beamng-earth/LICENSE`.

## 8. Known implementation mismatch

Current EarthNG `mod/lua/ge/extensions/e2r/far.lua` is a five-level geometry clipmap (100 m base, levels 100–1,600 m, nominal ~100 km view) with rasterized land-cover/building aggregates. It is not equivalent to upstream's dynamic quadtree, separate near TerrainBlock/mesh modes, global geotile placement or horizon/PVS pipeline. Retain it only as a rollback baseline until the replacement passes acceptance.


## 9. Versioned local far-tile pack contract

Added `earthng/far_tile_pack.py` as an opt-in offline serialization layer for the output of `Kernels.far_local_mesh()`:

- Binary tile magic `EGFT`, format version 1, explicit level/x/y identity and bounded vertex/triangle counts.
- Fixed little-endian arrays: positions, normals, palette UV, planar UV and triangle indices.
- ZIP members live under `earthng/far/v1/tiles/{level}/{x}/{y}.egft`; the deterministic index is `earthng/far/v1/manifest.json`.
- Manifest records tile bounds, sample spacing, requested/observed errors, skirt depth, TerrainBlock sink, geometry counts, byte length and SHA-256.
- Writer rejects duplicate tile keys, existing manifests, invalid bounds, non-finite geometry and out-of-range indices. Validator checks schema, tile identity, hashes, header and payload lengths.

This defines the serialization boundary only. It is not yet called by `build_country._add_far`, does not acquire/sample DEMs, and has no Lua reader. Existing EGF1 raster members and active clipmap remain unchanged. Do not mark the quadtree renderer as installed or enable it until the producer, runtime reader, asset manifest/version checks and installer exclusions are updated together.


The offline tile producer is now present in `earthng/far_tile_pack.py`:

- `build_terrain_tile(terrain, kernels, ...)` samples the existing `fast_sources.Terrain` in projected frame coordinates.
- It creates the RTIN elevation lattice from raw DEM samples, a same-resolution smoothed geometry lattice, and a smoothed half-spacing reference lattice for normal-space error.
- It calls `Kernels.far_local_mesh()` and returns a complete tile record including projected bounds and LOD parameters.
- `build_and_append_terrain_tiles()` materializes all requested tile records before writing, then appends the binary payloads and manifest. A failed DEM/native build therefore does not leave a half-written manifest.
- Manifest records preserve `zOrigin`, since mesh Z positions are relative to the native mesh's vertical origin.

This is a callable offline DEM-to-tile producer, but it is not yet invoked by `build_country`: no country coverage/quadtree selection is fed into it, and current country packs continue to use EGF1 far rasters. Lua loading and installer compatibility remain open.


## 10. Region coverage planning

Added `plan_coverage_tiles` and `plan_geographic_coverage` to `earthng/far_tile_pack.py`. They convert region coverage boxes into the existing global 256 m quadtree coordinate lattice, deduplicate overlapping boxes, sort tile keys deterministically, and enforce a configurable tile-count limit.

The initial planner emits one explicitly selected coarse level (default L4 / 4.096 km). It does not pretend to generate every LOD for a whole country: doing that at L0 would create an enormous offline build and archive. Fine near-field levels need a separate camera-independent strategy or bounded local streaming. The planner is currently a tested building block, not yet called from `build_country`; country-pack integration must also give each region its own manifest namespace and define how partial edge tiles with incomplete DEM coverage are handled.


## 11. Country-builder integration (opt-in)

The country region exporter now accepts `nextgen_far_level`; the CLI exposes `--nextgen-far-level 0..9`. Default `None` preserves existing EGF1-only country builds. When enabled, `_region_end` plans coverage, filters to tiles with a complete 75 m DEM halo, calls the native local-mesh kernel, and writes one selected LOD into a country-and-region-specific namespace under `earthng/countries/<country>/far/v1/regions/<region>/`. The ordinary region manifest receives a `farQuadtree` pointer and projected grid anchor.

The quadtree lattice is anchored to projected world coordinates using each frame's UTM origin, so region frames in the same CRS can share tile keys. Region pack members are recorded in the existing resumable-part cache and replayed with their original ZIP storage mode. The higher-level `country_fetch.build_place(..., nextgen_far_level=...)` API forwards the opt-in through both streaming pack and separate export jobs.

Automated tests have been added for namespaced archive validation, world anchoring, country-builder opt-in generation and part replay. This does not yet activate runtime rendering: EGFT Lua loading, quadtree selector integration, versioned asset manifest checks and installer support remain outstanding. The old EGF1 writer and default build path are unchanged.


## 12. Lua EGFT reader

Added `mod/lua/ge/extensions/e2r/far_tile_pack.lua` as a LuaJIT FFI decoder for EGFT v1. It checks header/version/flags, tile identity, geometry bounds, exact payload length, finite vertex attributes and index ranges, and resolves paths under the owning country pack using the region descriptor. This is intentionally not wired into the active renderer yet. The selector still needs a bounded tile cache, camera-to-world-grid key conversion, manifest lookup, mesh/material conversion and safe swap/removal budgets.
