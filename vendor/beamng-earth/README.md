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
