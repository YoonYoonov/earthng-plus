# Phase 7 per-tile habitat context cache

## Purpose

`vegetation_context_cache.lua` is a bounded, data-source-agnostic cache for the result of an evidence-gated habitat-context resolver. It prevents repeated provider work when the same tile/build key is requested more than once. It does not discover a habitat, classify coordinates, load geodata, or choose vegetation.

The cache is deliberately not wired into `generator.lua`. The current generator build API has tile indices and a tile size, but there is no production habitat provider or validated tile-context source in the repository. Connecting a cache without that source would only cache guesses. The existing vegetation selector therefore remains authoritative.

## API

Load with:

```lua
local cacheModule = require('ge/extensions/e2r/vegetation_context_cache')
local cache = cacheModule.new(256)
local result = cache:resolve(tileKey, function()
  local providerInput = loadValidatedTileContext(tileKey)
  return vegetationContextProvider.resolve(providerInput)
end)
```

- `new(maxEntries)`: creates an independent cache. The default capacity is 256; accepted capacity is clamped to 1..4096.
- `resolve(tileKey, resolver)`: calls the resolver once for a cache miss, caches only structurally valid `resolved` results with a context table or `unresolved` results with a non-empty reason, and returns a defensive deep copy.
- `invalidate(tileKey)`: removes one ready entry.
- `clear()`: removes all entries.
- `stats()`: returns entry count, capacity, hits, misses and resolver failures.

Keys must be non-empty strings. The caller must include every input that can change the result, such as tile coordinates, tile size, provider/data revision and any context-affecting build mode. A coordinate-only key is insufficient when the underlying dataset or provider version can change.

## Failure and mutation behavior

- Invalid keys and resolver arguments fail closed with an unresolved result.
- Resolver exceptions, non-table results, unknown statuses and malformed resolved/unresolved result shapes are not cached; the caller receives an unresolved result.
- A re-entrant request for the same key while it is being loaded fails closed instead of recursing.
- Structurally valid `resolved` and `unresolved` results are cached. Malformed results and unknown statuses are not cached. This avoids repeatedly querying a known-missing tile source during the same cache lifetime. Invalidate or clear after source data changes.
- Returned values are deep-copied, including nested provenance, so callers cannot mutate the cached record through a returned reference. Resolved context/profile/palette/layer APIs also return detached registry copies.
- Eviction is least-recently-used among ready entries. The loading sentinel is never evicted.

## Integration gates

Before connecting this cache to the vegetation build path, all of the following are required:

1. A compact, offline, versioned habitat dataset or provider must exist in the mod/repository or in a documented local data location.
2. The provider must return explicit community, habitat and land-use values with source feature identifiers, dataset/version, confidence and spatial resolution as required by `vegetation_context_provider.lua`.
3. Tile-key construction must include tile size and provider/data revision, and must be identical across near/far build requests only when their ecological context is genuinely identical.
4. The integration point must run once per tile/build context, outside per-plant/per-vertex loops.
5. Missing, stale, ambiguous or insufficiently evidenced data must leave the existing vegetation selection unchanged.

No runtime network access, full-size GeoJSON parsing, coordinate-only biome inference, or per-plant provider calls are permitted.

## Current status

The cache is infrastructure only. It has no production data source and no runtime call site. No palette approval, species assignment, spawn weight or generator behavior is changed by this module.
