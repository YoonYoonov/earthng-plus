# Phase 7 — compact offline tile habitat dataset

## Runtime contract

`mod/lua/ge/extensions/e2r/vegetation_context_dataset.lua` reads an already-loaded Lua table representing one compact, preprocessed tile-index shard. It does not open files, parse GeoJSON, access the network, inspect coordinates beyond integer tile indices, or infer ecological classes.

The caller loads and authenticates the shard and its manifest before constructing the reader. The reader validates the decoded schema, dataset/provider identity, exact RESOLVE source fingerprint and tile-size contract, then delegates each exact tile/region record to `vegetation_context_provider.resolve()`.

## Schema version 2

A shard is keyed by the exact game tile and the exact RESOLVE source feature within that tile:

```lua
{
  schemaVersion = 2,
  dataset = {id = 'habitat_context_pilot', version = '2026-12-17.1'},
  provider = {id = 'earthng_offline_habitat', version = '1'},
  ecoregionSourceSha256 = '<64 lowercase hex chars from the RESOLVE source manifest>',
  tileSizeM = 500,
  tiles = {
    ['12_-8'] = {
      regions = {
        ['364_17'] = {
          ecoregion = {
            ecoId = 364,
            featureIndex = 17,
            sourceSha256 = '<same RESOLVE source fingerprint>',
          },
          values = {
            communityKey = 'candidate_profile_key',
            habitatKey = 'candidate_habitat_key',
            landUseKey = 'wild',
          },
          evidence = {
            community = { ... },
            habitat = { ... },
            landUse = { ... },
          },
        },
      },
    },
  },
}
```

All example labels and values are illustrative only, not production assignments.

The ecoregion source fingerprint binds feature indices to the exact source snapshot. A different RESOLVE source snapshot must produce a new shard or an explicit migration. The region record repeats ECO_ID, feature index and source fingerprint so an incorrectly keyed record fails closed.

## Why the region dimension is part of the tile key

A 500 m game tile can cross an ecoregion boundary. Schema v1's single record per tile could not represent two independently constrained regional contexts. Schema v2 stores separate records under `tile.regions[ecoId_featureIndex]`; a missing side remains unresolved. It does not copy the neighboring region's context or guess which region dominates.

The tile record still represents one reviewed habitat context for that tile-region intersection. If multiple incompatible habitats occur inside the same intersection, the preprocessing stage must mark it unresolved. Finer sub-tile segmentation requires a future explicit schema revision.



### BeamNG local asset adapter

`vegetation_context_asset_loader.open({shard = ..., manifest = ...}, jsonDecode, options)` is a separate opt-in VFS adapter. It resolves both local virtual paths to real paths, reads the sidecar under a 1 MiB cap and the shard under a configurable default 256 MiB cap (hard maximum 512 MiB), checks the sidecar's artifact filename against the requested shard path, then delegates byte hashing and schema/evidence validation to `loadVerified()`. It retains no file handle and exposes only the verified dataset reader. Actual VFS path resolution, `io.open`, file seek/read and memory behavior must still be confirmed in BeamNG; the generator does not invoke this module.

## API

```lua
local datasetModule = require('ge/extensions/e2r/vegetation_context_dataset')
local sha256 = require('ge/extensions/e2r/sha256')

-- rawShard is the exact shard byte string; manifest is the decoded sidecar.
-- jsonDecode is the engine's JSON decoder, injected by the caller.
local dataset, err = datasetModule.loadVerified(
  rawShard,
  jsonDecode,
  manifest,
  function(bytes) return sha256.digest(bytes) end,
  500,
  ecoregionResolver.sourceSha256
)
if dataset then
  local key = dataset:cacheKey(tileI, tileJ, ecoId, featureIndex)
  local result = cache:resolve(key, function()
    return dataset:resolveTile(tileI, tileJ, 500, ecoId, featureIndex)
  end)
end
```

- `loadVerified(rawBytes, jsonDecode, manifest, sha256, expectedTileSizeM, expectedEcoregionSourceSha256)`: checks shard byte length and SHA-256, sidecar schema and metadata, exact RESOLVE source fingerprint, dense canonical tile/region keys, tile/region counts, repeated region identity, and every record's provider evidence contract before returning a reader. JSON and SHA functions are injected; this module still performs no file I/O.
- `new(loadedShard, expectedTileSizeM)`: constructs a reader over a caller-loaded schema-v2 table. This lower-level constructor validates the root identity and tile-size contract but does not authenticate raw bytes or scan all records; prefer `loadVerified` for packaged shards.
- `matchesEcoregionSource(sourceSha256)`: confirms the shard was built against the exact RESOLVE source snapshot.
- `matchesTileSize(requestedTileSizeM)`: compares a request against the reader's captured tile size before any result is inserted into the per-tile cache.
- `resolveTile(i, j, tileSizeM, ecoId, featureIndex)`: selects only the exact tile-region record, verifies its repeated identity, then validates evidence through the provider.
- `cacheKey(i, j, ecoId, featureIndex)`: binds dataset/provider versions, tile size, RESOLVE source fingerprint, tile indices and region identity.

The sidecar digest protects against accidental or unsynchronized artifact replacement when the manifest is trusted. It is not a digital signature: authenticity still depends on distributing the sidecar and shard through a trusted, versioned package, and the caller should pin the expected RESOLVE source fingerprint from the verified geometry bundle.

Missing tiles, missing region records, malformed identities, invalid query indices and tile-size/source mismatches return explicit unresolved results. No neighboring tile or region fallback is permitted.

## Evidence and production requirements

Each record must contain separate evidence for community, habitat and land use. Specialized habitats require their corresponding hydrology, substrate or elevation evidence. Evidence must bind the exact emitted value to source IDs, dataset release, feature ID, confidence and native resolution.

The repository does not currently contain a production shard or a validated source-to-vocabulary mapping. See `PHASE7_HABITAT_SOURCE_STACK.md` for the candidate sources, licensing notes and classification policy. No sample tile in this document is production data.

The reader does not copy the full shard. Treat the caller-owned loaded shard as immutable for the reader lifetime. Recreate the reader and clear/invalidate the associated context cache when the shard changes.
