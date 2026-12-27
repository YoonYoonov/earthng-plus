# BeamNG.Earth source-port status

Pinned upstream: `TecnaGamer/BeamNG.Earth@8c09ea1d64a49fd1f9ee9e0eda95ba7edce76d9`.

This document separates source preservation from runtime integration. A pristine source copy is not, by itself, a working port.

## Client Lua

### Original source installed into the mod tree, unchanged, but dormant

The following 18 files are present both in `vendor/beamng-earth/` and in the original BeamNG extension namespace under `mod/lua/ge/extensions/beamngEarth/`:

- `farfield.lua`, `terrain.lua`, `terrainpatch.lua`, `terrainfiles.lua`
- `geotile.lua`, `tileindex.lua`, `horizon.lua`, `farcars.lua`
- `plantstream.lua`, `groundcover.lua`
- Direct dependency set: `geodesy.lua`, `crossover.lua`, `lattice.lua`, `satmat.lua`, `governor.lua`, `stopwatch.lua`, `collisionfoci.lua`, `texdbg.lua`

The active-path copies are byte-identical to the pinned upstream originals. They are intentionally **not required/activated by EarthNG Plus yet**. This prevents accidental startup of the upstream protocol-4 companion-server client against EarthNG's offline EGFT pack. The BeamNG.Earth extension namespace remains separate from `e2r`.

### Compatibility boundary required before activation

- Upstream `farfield.lua` consumes protocol-4 far-tile/shape/material lifecycle and upstream governor scheduling. EarthNG's installed content is ZIP/EGFT, not upstream .cdae/TSStatic tile delivery.
- Upstream `terrain.lua` and `terrainpatch.lua` own TerrainBlock/physics lifecycle. They must not replace EarthNG's existing terrain, road, bridge, tunnel or scenery content wholesale.
- Upstream `satmat.lua` expects upstream material/texture naming and lifecycle. EarthNG must map its own region DDS/materials through a narrow adapter.
- Upstream `geotile.lua` is origin-independent geographic content placement. It is not interchangeable with EarthNG's current projected region-local EGFT coordinate contract without an explicit frame adapter.
- No upstream companion socket/server client is to be activated in gameplay.

## Native Rust

### Pristine reference files

The following eight files and original `Cargo.toml` are preserved under `vendor/beamng-earth/native/earthfast/`:

- `src/demtiles.rs`, `src/farglobal.rs`, `src/farlocal.rs`, `src/farpvs.rs`
- `src/fartex.rs`, `src/genground.rs`, `src/terrainblock.rs`
- `Cargo.toml`

### Dependency findings

The upstream native crate is a 355-source-file PyO3 cdylib, not a standalone far-mesh crate. Its `lib.rs` declares far-field modules alongside shared modules and exposes them through the Python module. Direct source references include:

- Far geometry: `dm`, `geotiles`, `levels`, `rtin_core`, `farglobal`
- Far imagery: `finished_tile`, `photomesh`, `leafon`, `paintlist`, `snowlook`, `bc1fast`, `gpu`, `texdds`, and shared colour/season helpers
- DEM tiles: `dm`, `texdds`, Terrarium helpers, `fartex`
- Ground producer: `groundpaint`, `par`, frame conversion helpers
- TerrainBlock: frame conversion and parallel sampling helpers

The original crate also depends on sibling `roadsys` and `radio` crates, PyO3, NumPy, wgpu, JPEG/texture codecs and other dependencies. Copying only the selected .rs files into EarthNG's existing `kernels` crate would not preserve source behavior and would not compile.

### Integration decision

- Do not replace EarthNG's existing native crate wholesale: it owns unrelated EarthNG map-builder kernels and its ABI is already consumed by Python.
- Port upstream far-field modules with their full dependency closure, retaining upstream source and APIs wherever possible.
- Add a narrow EarthNG FFI adapter for the offline ZIP/EGFT producer. Do not import upstream socket/server runtime or require a companion service in-game.
- Keep existing EarthNG road, building, bridge, tunnel, vegetation and other content pipelines intact unless a specific upstream module is proven to be a terrain-only producer dependency.

## Current state

- Source snapshot: 26 upstream files, all blob hashes verified against the pinned upstream Git tree.
- Runtime Lua namespace: 18 exact copies installed, dormant.
- Native source: 8 exact core source files plus original manifest preserved; dependency closure not yet ported.
- Visible terrain hand-off: remains gated off.
- Tests and BeamNG runtime: not yet run for this source-copy phase.


## Offline producer source snapshot

The following upstream server-side terrain producer modules are now preserved verbatim under `vendor/beamng-earth/server/`:

- `farfield.py`, `farpvs.py`, `genground.py`, `heightmap.py`, `dem.py`, `dsmground.py`, `hrdem.py`.

These are **offline producer references**, not a gameplay server. Their imports show a much wider closure (`fast`, `dmath`, `dnp`, `imagery`, `cdae`, `dae`, `mapcells`, `season`, DEM provider/cache/staging modules and others). The correct next step is to map their functions and dependencies onto the existing EarthNG country/region pack build, keeping the original producer algorithms and adapting only input/output/storage boundaries. No new companion service is introduced.


## Expanded offline producer and native dependency closure (2026-12-27)

- Expanded the pristine Python snapshot to 40 upstream server modules, covering the original farfield producer plus DEM/imagery/heightmap/DAE/CDAE, caching, staging, revisit, geodesy, mapcells, season and regional provider helpers.
- Expanded native pristine references to 26 Rust source files, including `farsel.rs`, `geotiles.rs`, `levels.rs`, `farcontent.rs`, `farrestore.rs`, `farstandin.rs`, `host/farselect.rs`, `host/farstate.rs`, `host/pose_view.rs`, and shared dependencies `dm.rs`, `finished_tile.rs`, `groundpaint.rs`, `par.rs`, `photojpeg.rs`, `leafon.rs`, `snowlook.rs`, `bc1fast.rs`, `texdds.rs`, `gpu.rs`.
- Source inspection confirms the upstream `farfield.build_tile` requires `earthfast.far_local_mesh` and DEM/heightmap APIs; global far and horizon selection require further upstream native APIs. It is not safe to activate the Lua or Python modules against EarthNG's existing kernels yet.
- The current phase preserves algorithms verbatim and maps dependency boundaries. Runtime activation remains disabled pending the EarthNG offline-pack adapter and compatible native FFI.
- No CI or in-game verification is claimed.


## Native far-field ABI boundary audit (2026-12-27)

### Exact upstream local-mesh contract

The pinned `native/earthfast/src/farlocal.rs::far_local_mesh` signature is:

```text
far_local_mesh(elev, full, reference, origin, size, spacing, eps,
               fine_limit, precision, terrain, terrain_spacing, margin, quantum)
    -> (positions, normals, palette_uv, planar_uv, triangles, grid,
        z_origin, vertical_error, sink, skirt_depth, normal_error)
```

This is not the current EarthNG `Kernels.far_local_mesh` ABI. EarthNG currently exposes a custom `earthng_far_local_mesh` C ABI with different inputs, capacity management, and a dictionary-shaped Python result. In particular, upstream has explicit `eps`, optional `fine_limit`, `precision`, and `quantum` semantics; these must not be silently mapped onto `max_error` or discarded. The original `farfield.build_tile` calls the upstream tuple API and stores the returned full-grid surface, error, sink, skirt and normal-error fields in its `Built` object.

### Selection contract

Upstream Python `farfield.select` is not a direct call to `farsel::far_select_nodes`. It resolves `fast._ef.far_select`, which is registered by `native/earthfast/src/host/farselect.rs` and coordinates the traversal in `farsel.rs` with the host far-state/swap-group model in `host/farstate.rs`. The selection closure therefore includes the complete upstream `host/` Rust subtree (29 files, including its nested tracker and credits modules), not just the standalone traversal kernel. All 29 host source files are now vendored pristine and SHA-verified against the pinned revision.

The native crate root `lib.rs` is also now preserved pristine. It contains the PyO3 registration table, the `rtin_core` implementation used by `farlocal.rs`, the crate-level release helper, and the authoritative module declarations. This is a reference snapshot, not an instruction to compile the entire 1,184-file crate into EarthNG unchanged.

### Integration decision

Do not route the upstream Python producer through EarthNG's existing custom RTIN ABI. The compatibility boundary must expose the upstream function names, argument ordering, tuple shapes, dtypes, and semantic options exactly, while forwarding to the original upstream Rust implementations. The offline pack adapter may then translate the upstream `Built` record into the EGFT serialization schema; it must not alter mesh selection or simplification semantics. The host state bridge must persist/restore the upstream refined/hold/swap state without requiring the companion network server. The host's network listener is not to be started by EarthNG.


## Isolated native far-terrain crate (2026-12-27)

A separate `vendor/beamng-earth/native/earthfast-farfield/` crate now wires the original far-terrain modules without pulling the entire upstream world-server crate and its unrelated road/radio/GPU/image dependencies into EarthNG's native workspace.

- `Cargo.toml`: minimal dependency set for the selected original modules (PyO3, NumPy, libm, serde/serde_json, sha2, and the upstream Windows host-file APIs).
- `lib.rs`: path-includes pristine upstream `dm.rs`, `par.rs`, `geotiles.rs`, `levels.rs`, `clearance.rs`, `farglobal.rs`, `farlocal.rs`, `farsel.rs`, `farpvs.rs`, and the complete 29-file `host/` subtree. It registers the original local mesh, global mesh/selection, horizon/quadtree selection, host far-select/state, and PVS Python entry points.
- `root_helpers.rs`: exact upstream helper bodies extracted from the retained pristine `lib.rs`: `release`, `view_distance`, `rtin_core`, `py_hypot`, and its `frexp_exp`/`ldexp1` helpers. Only visibility/module placement is adapted; the algorithm bodies are preserved. Source provenance is recorded in-file.
- `clearance.rs` was added as a missing exact dependency of `host/farselect.rs`.
- Upstream `roadsys` and `radio` Cargo manifests are retained for dependency audit; the isolated far-terrain crate does not link either subsystem.

**Not complete / not verified:** this crate has not yet been compiled. The upstream Python producer's WGS84 `geodesy.EnuFrame` still needs its exact native `geodetic_to_enu`/`enu_to_geodetic` root-helper closure and matching registration. Upstream `fast.py` version/capability negotiation also needs an explicit adapter; this partial crate must not be loaded as a complete upstream `earthfast` module yet. No CI or in-game pass is claimed.


## WGS84 ENU and farfield capability contract (2026-12-27)

- The original WGS84 conversion closure from upstream `lib.rs` is now present in `earthfast-farfield/root_helpers.rs`: `g2e_one`, `e2g_one`, `frame_of`, `three`, `geodetic_to_enu`, `geodetic_to_enu_c`, `enu_to_geodetic`, and `enu_to_geodetic_c`. Function bodies and floating-point operation order were copied verbatim; only module placement and crate visibility changed.
- Added the exact upstream `view_distances` vector kernel. The isolated module now registers it, `geotiles::geo_tile_info`, and both `farpvs::far_pvs` / `far_pvs_tex_px` entry points. The existing original module registrations provide `far_local_mesh`, surface/grid/axes helpers, `far_skirt_depth`, `far_horizon_radius`, host `far_select` / `far_select_global` / `far_last_global_select`, and `far_swap_groups`.
- Added `earthng/beamng_earth_farfield_compat.py`: a boundary shim that checks the actual named farfield symbols instead of falsely advertising the partial extension as upstream `VERSION=703`. It relaxes only the known farfield-specific `fast.require` calls; every unrelated upstream version check remains strict.
- Added unit tests for capability acceptance, missing-symbol rejection, and preservation of non-farfield version checks.
- Added `.github/workflows/nextgen-farfield-native.yml` to compile/check the isolated crate on Linux and Windows and run the capability adapter tests.

**Verification status:** the workflow has been triggered and is still running at the time of this update. No compile success is claimed until both platform jobs finish. The full upstream `fast.py` is not replaced, and the isolated extension does not claim to implement unrelated road, radio, GPU, or server APIs.


## First native compile feedback and narrowed host closure (2026-12-27)

The first CI compile exposed that including the entire upstream `host/mod.rs` pulled in unrelated host recording/staging, compressed Cdae, far-restore, and GPU modules. That expanded the dependency graph beyond the farfield API and would have dragged in the companion-server transport surface. The isolated crate now includes only the original farfield host-state dependency closure:

- pristine upstream `host/farselect.rs`, `host/farstate.rs`, `host/msgs.rs`, `host/pyjson.rs`, `host/restore.rs`, and `host/restore_tiles.rs`;
- a small `host_farfield.rs` parent module which supplies the original sibling-module layout and a non-constructible `Wire` sentinel. No `Host` class, listener, accept loop, or companion-server transport is registered. The optional `conn_send` Wire fast-path cannot match a live connection; Python's ordinary writer fallback remains available.
- The first compile also identified one upstream `farlocal.rs` expression where the selected toolchain inferred a borrowed grid iterator. The pristine source remains untouched at `native/earthfast/src/farlocal.rs`; a build-only `farlocal_compat.rs` copy differs at exactly one line, changing `grid.into_iter().map(|x| ...)` to `grid.iter().map(|&x| ...)`. The numerical values and ordering are unchanged. This is recorded as COPY + COMPILER COMPATIBILITY PATCH, not an algorithm rewrite.

The CI failure before this narrowing was useful: it found a manifest path issue, then exposed the dependency boundary and the one-line iterator compatibility issue. The corrected isolated closure has been pushed for another Linux/Windows run; no success is claimed until it finishes.


## Native CI checkpoint (2026-12-27)

- The narrowed isolated crate passed `cargo check` and `cargo build --release` on Ubuntu in workflow run `52043884457`.
- The same run passed the Python farfield capability-adapter unit tests on Ubuntu.
- Windows `cargo check` also passed in that run; its release build was still running at this checkpoint.
- Added a native import/export smoke test. It loads the produced extension under the correct Python ABI suffix, checks the complete required farfield symbol surface, and rejects any fake global `VERSION` attribute.
- The smoke test also compares `farlocal_compat.rs` against pristine upstream `farlocal.rs` and fails unless the one documented iterator line is the only difference.
- A second Linux/Windows run including the new native smoke test is queued/running. Windows release build and the new smoke test remain pending; do not call the cross-platform port verified yet.
