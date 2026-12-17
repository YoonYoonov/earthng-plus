# Phase 7 — RESOLVE and habitat-context runtime bridge

## Status

vegetation_context_runtime.lua is an opt-in composition layer. It joins three independently constructed inputs:

1. the exact RESOLVE point resolver (ECO_ID + source feature identity);
2. the evidence-gated offline tile dataset reader;
3. the bounded per-tile context cache and the explicit community registry.

It is not required by generator.lua, biome.lua or any current spawn path. No runtime vegetation behavior changes merely by adding this module.

## API

```lua
local runtimeModule = require('ge/extensions/e2r/vegetation_context_runtime')
local runtime, err = runtimeModule.new(
  ecoregionBundle.resolver,
  habitatDataset,
  contextCache,
  vegetationRegistry
)

local result = runtime:resolve(longitude, latitude, tileI, tileJ, tileSizeM)
```

The caller must load and validate the RESOLVE bundle, then use `vegetation_context_asset_loader.open({shard = ..., manifest = ...}, jsonDecode, {expectedTileSizeM = ..., expectedEcoregionSourceSha256 = ecoregionBundle.resolver.sourceSha256})` to read the bounded local shard and sidecar through BeamNG VFS path resolution. The loader calls `vegetation_context_dataset.loadVerified()`, which checks the raw shard digest, schema-v2 metadata, exact RESOLVE source fingerprint, tile/region counts, canonical keys, repeated region identity and every record's provider evidence contract before creating the dataset reader. The caller then creates the bounded cache and bridge. The caller supplies the same deterministic game-tile indices and tile size used by the build pipeline.

## Resolution rules

The bridge captures the validated resolver, dataset and cache method references at construction and requires `cache.resolve` to be callable. It also rejects a non-table registry override. The bridge therefore does not re-read mutable method fields from the caller-owned dependency tables for each tile request.

The bridge rejects a mismatched tile size before invoking the context cache, so an invalid-size unresolved result cannot poison a future valid cache entry. It captures the RESOLVE source fingerprint and a private copy of the registry at construction; caller mutation of the original registry or resolver's exposed hash field does not silently change the bridge's pinned identity.

- RESOLVE must return one exact terrestrial ECO_ID. no_match, ambiguous, invalid and unavailable results remain unresolved.
- The habitat dataset must return an evidence-validated context for the exact tile. Missing or malformed tile data remains unresolved.
- The cache key combines the dataset/provider revision from dataset:cacheKey() with the exact ECO_ID and source feature index. A tile may cross an ecoregion boundary; omitting the exact feature from the key could reuse a context cached for the other side.
- The normalized context receives the exact ECO_ID as a registry constraint. The community resolver then checks the explicit community, habitat, land-use, realm/biome constraints (when supplied), and ecoregion membership.
- RESOLVE does not select a habitat, community, species, palette or spawn weight. ECO_ID is a broad geographic constraint only.
- Any unresolved stage returns an explicit unresolved result. The caller must retain the existing vegetation selection unchanged.

## Deliberate non-goals

- No call from generator.lua or any other runtime spawn path.
- No coordinate-to-game-tile conversion; the caller must use the established tile grid.
- No inferred habitat from climate, ECO_ID, longitude, city name or neighbouring tiles.
- No fallback to a nearby tile when a record is absent or ambiguous.
- No palette activation, asset assignment, density/cover policy or species selection.
- No claim that the RESOLVE Lua reader, binary loader, SHA-256 implementation or offline shard has passed in-game validation.

## Remaining gate

The repository still has no production habitat-context shard or validated source-to-vocabulary mapping. The bridge can only resolve records that meet the provider's evidence contract and match the registry. Before any generator integration, author a versioned source-backed shard, generate and audit the RESOLVE artifacts, verify the Lua readers against the GEOS reference corpus, then perform the targeted BeamNG loader smoke check and user-led in-game validation.
