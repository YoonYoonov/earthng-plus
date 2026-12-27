# BeamNG.Earth upstream source snapshot

- Upstream: https://github.com/TecnaGamer/BeamNG.Earth
- Pinned revision: `8c09ea1d64a49fd1f9ee9e0eda95ba7edce76d9`
- Snapshot date: 2026-12-27
- License: MIT; see [LICENSE](LICENSE).
- Purpose: pristine, byte-for-byte reference source for the EarthNG Plus NextGen Terrain port.
- This directory is not loaded by the game and is not part of the installed mod runtime.

## Client Lua source copied verbatim

Original upstream path is retained beneath `mod/beamng_earth/lua/ge/extensions/beamngEarth/`:

- `farfield.lua`
- `terrain.lua`
- `terrainpatch.lua`
- `terrainfiles.lua`
- `geotile.lua`
- `tileindex.lua`
- `horizon.lua`
- `farcars.lua`
- `plantstream.lua`
- `groundcover.lua`

## Direct Lua dependencies copied verbatim

- `geodesy.lua`
- `crossover.lua`
- `lattice.lua`
- `satmat.lua`
- `governor.lua`
- `stopwatch.lua`
- `collisionfoci.lua`
- `texdbg.lua`

All 18 Lua files above were fetched from the pinned commit and committed without edits. Their Git blob SHA values are intended to match upstream exactly. Runtime integration must copy these sources into the active mod path only after the dependency closure and EarthNG compatibility boundary have been audited.

## Port rules

1. Preserve these files as pristine references. Never edit them to make integration convenient.
2. Runtime copies, if required, live outside this vendor snapshot and must have a per-file classification in `docs/NEXTGEN_TERRAIN_PORT_MATRIX.md`.
3. Prefer COPY AS-IS. Use a compatibility adapter only for the BeamNG.Earth-to-EarthNG API boundary.
4. Keep original copyright notices and MIT license text.
5. The upstream server producer cannot become a gameplay companion-server dependency. Adapt its offline producer path to the existing EarthNG ZIP pack build.
6. This MIT license does not automatically license upstream DEM, imagery, textures, models, or other third-party assets.

## Native Rust source snapshot

The following native terrain/far-field source files and their original crate manifest were also copied verbatim:

- `native/earthfast/Cargo.toml`
- `native/earthfast/src/demtiles.rs`
- `native/earthfast/src/farglobal.rs`
- `native/earthfast/src/farlocal.rs`
- `native/earthfast/src/farpvs.rs`
- `native/earthfast/src/fartex.rs`
- `native/earthfast/src/genground.rs`
- `native/earthfast/src/terrainblock.rs`

These modules are reference inputs, not yet linked into the EarthNG native crate. Their `crate::` module dependencies, PyO3/API surface, build features, and transitive source dependencies must be mapped before integration. Copying these isolated files into the active Rust crate would be misleading and likely fail to compile.


## Expanded Python offline producer dependency snapshot

The pristine `server/` snapshot now contains the upstream far-field producer and a broad dependency closure, including DEM, imagery, geometry, DAE/CDAE, staging, cache, revisit, geodesy, map-cell, seasonal, and provider helpers. The exact current inventory is 40 Python modules. Every file retains its upstream path beneath `vendor/beamng-earth/server/` and is copied without edits. This is a source snapshot, not an executable standalone EarthNG producer yet: some modules still depend on upstream `earthfast`, provider/cache infrastructure, and additional modules outside the current closure.

## Expanded native dependency snapshot

The native source inventory now contains 26 Rust files beneath `vendor/beamng-earth/native/earthfast/`, including the far selector/state machine, global/local mesh kernels, DEM tile helpers, geotile frame logic, imagery/texture helpers, and shared dependencies. These are preserved references; no EarthNG native crate replacement or build is claimed.


## Native far-field host state and ABI

The full upstream native crate root and all 29 files under `native/earthfast/src/host/` are now preserved. The host selection API is the stateful `earthfast.far_select` wrapper, not merely the low-level `farsel::far_select_nodes` function. The local far-mesh API also has a specific upstream signature with `eps`, `fine_limit`, `precision`, `quantum` and an 11-item result; EarthNG's current native C ABI is not interchangeable. See `docs/NEXTGEN_TERRAIN_UPSTREAM_PORT_STATUS.md` for the boundary contract.


## Isolated far-terrain native crate

`native/earthfast-farfield/` wires the original farfield modules from the pristine source snapshot into a smaller PyO3 crate, avoiding unrelated world-server road/radio/GPU/image dependencies. It includes the original local/global mesh, quadtree/horizon selection, PVS and full host-state modules. A small `root_helpers.rs` contains exact upstream helper excerpts from the preserved full `earthfast/src/lib.rs`; the original file is not modified. The isolated crate is currently source-wired but **not yet compiled**. WGS84 ENU native functions and the upstream fast-module version contract remain before producer activation.


WGS84 ENU conversion and vectorized view-distance helpers have now been extracted verbatim from the preserved upstream root module and registered. The offline producer compatibility shim uses explicit symbol capabilities rather than claiming the full upstream native version. Linux/Windows build verification is in progress; the isolated crate remains unapproved for runtime activation until CI passes.


The isolated crate now wires only the original farfield host-state modules, not the full upstream Host listener / companion-server implementation. The upstream `farlocal.rs` remains pristine; a separate build copy contains one iterator compatibility adjustment required by the CI compiler. The first compile exposed and helped remove unrelated host dependencies; the narrowed crate is queued for a fresh Linux/Windows compile.


CI checkpoint: the isolated crate has passed Ubuntu `cargo check`, release build, and capability-shim unit tests. Windows `cargo check` has passed; Windows release build and the newly added native import/export smoke tests are still pending. The smoke test also enforces that the build-only `farlocal_compat.rs` differs from the pristine source by exactly one documented line.
