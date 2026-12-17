# Phase 7 — one-shot in-game vegetation context bootstrap

## Purpose

`vegetation_context_bootstrap.lua` is the composition point for the already implemented local RESOLVE and vegetation-context loaders. It removes the need for game-time shell commands or Python processes: the game-side caller supplies packaged virtual paths and the engine JSON decoder, and the bootstrap opens and validates both artifact bundles, pins the vegetation shard to the exact RESOLVE source fingerprint, creates the bounded per-tile cache, and returns one runtime resolver.

This is a runtime composition API, not yet an active generator integration. It deliberately does not change `generator.lua`, any vegetation selector, scene spawn path, density, weights or species pool.

## API

```lua
local bootstrap = require('ge/extensions/e2r/vegetation_context_bootstrap')

local vegetation, err = bootstrap.open({
  tileSizeM = 500,
  ecoregionPaths = {
    index = '...',
    indexManifest = '...',
    geometry = '...',
    geometryManifest = '...',
  },
  vegetationPaths = {
    shard = '...',
    manifest = '...',
  },
}, jsonDecode, {
  maxCacheEntries = 256,
})

if vegetation then
  local result = vegetation:resolve(longitude, latitude, tileI, tileJ)
  -- Keep the returned bundle for the level lifetime.
  -- On level teardown: vegetation:close()
end
```

The example paths are placeholders, not names of files currently shipped by the repository.

## Lifecycle and failure behavior

- Opens the RESOLVE index/geometry bundle first and uses its verified `sourceSha256` as the expected fingerprint for the vegetation shard.
- Opens the vegetation shard through the existing VFS adapter, checks its manifest and artifact digest, then validates schema-v2 identities and evidence.
- Constructs the existing evidence-gated runtime bridge and a bounded tile cache.
- `resolve(longitude, latitude, tileI, tileJ)` applies the fixed 500 m tile-size contract and exact RESOLVE feature identity.
- `close()` clears the cache and closes the geometry source; it is idempotent.
- If any stage fails, already-open resources are closed and the caller receives a reason. No partially initialized runtime is returned.
- Missing or invalid artifacts must leave the existing vegetation generator untouched. The integration caller must treat bootstrap failure as an unavailable optional enhancement, not as a world-generation failure.

## What remains before the player simply opens a map

1. Produce and package actual RESOLVE and schema-v2 vegetation artifacts for the map/region. The repository currently has no production vegetation shard or reviewed source-to-community crosswalk.
2. Add the bootstrap call to the actual level lifecycle after the level's artifact paths and coordinate transform are known.
3. Pass each vegetation placement's real tile indices and geographic query coordinate through the runtime resolver. The current generator has not been wired to this resolver.
4. Only after data and placement semantics are reviewed, integrate a narrowly scoped selector without bypassing existing model availability/fallback logic.
5. Verify the complete path in BeamNG. No in-game claim is made by this bootstrap implementation.

Normal play must never require the user to run the Python source-preparation tools. Those remain authoring/build-time tools used to create packaged artifacts before installation.

## Validation policy

The bootstrap is intentionally small and composes existing validated modules. \`earthng/test_vegetation_context_bootstrap.py\` contains mocked LuaJIT contract coverage for source-fingerprint forwarding, resolve argument forwarding, idempotent close/cache cleanup, partial-open cleanup (including thrown loader/constructor errors) and invalid configuration. These tests are authored but not executed under the current repository policy. They do not validate BeamNG VFS behavior or real packaged artifacts. No tests, CI, benchmark, source download, artifact generation or BeamNG run is part of this change.
