# Phase 7 — compact offline tile habitat dataset

## Runtime contract

`mod/lua/ge/extensions/e2r/vegetation_context_dataset.lua` reads an already-loaded Lua table representing one compact, preprocessed tile-index shard. It does not open files, parse GeoJSON, access the network, inspect coordinates beyond integer tile indices, or infer ecological classes.

The caller is responsible for loading a bounded local artifact once (for example, through the engine's JSON reader), then constructing the dataset reader. The reader validates the decoded shard schema, dataset/provider identity and tile-size contract, and delegates each exact tile record to `vegetation_context_provider.resolve()`. It does not authenticate the file bytes or validate an external manifest; packaging/hash verification belongs to the loader.

## Schema version 1

A shard has this shape:

```lua
{
  schemaVersion = 1,
  dataset = {id = 'habitat_context_global', version = '2026-12-17.1'},
  provider = {id = 'earthng_offline_habitat', version = '1'},
  tileSizeM = 500,
  tiles = {
    ['12_-8'] = {
      values = {
        communityKey = 'central_amazon_mosaic',
        habitatKey = 'white_water_varzea',
        landUseKey = 'wild',
        hydrologyKey = 'white_water_floodplain',
      },
      evidence = {
        community = {
          value = 'central_amazon_mosaic',
          sourceId = 'source-id',
          dataset = 'source-dataset',
          version = 'source-version',
          featureId = 'feature-id',
          confidence = 0.91,
          resolutionM = 30,
        },
        habitat = { ... },
        landUse = { ... },
        hydrology = { ... },
      },
    },
  },
}
```

The example values are illustrative only and do not authorize any actual regional classification. Each tile must contain source-backed evidence records that satisfy the provider contract. Additional evidence dimensions are required for the corresponding specialized habitats.

## API

```lua
local datasetModule = require('ge/extensions/e2r/vegetation_context_dataset')
local dataset, err = datasetModule.new(loadedShard, 500)
if dataset then
  local cacheKey = dataset:cacheKey(tileI, tileJ)
  local result = cache:resolve(cacheKey, function()
    return dataset:resolveTile(tileI, tileJ, 500)
  end)
end
```

- `new(loadedShard, expectedTileSizeM)`: validates schema version, dataset/provider identity, positive finite tile size and the presence of the tile map. Individual tile records are validated lazily when requested; this constructor does not scan or copy the full shard.
- `resolveTile(i, j, tileSizeM)`: looks up the exact integer tile key `i_j`, then validates its values and evidence through the provider adapter.
- `cacheKey(i, j)`: creates a collision-resistant cache key containing length-prefixed dataset ID/version, provider ID/version, tile size and tile indices. This prevents delimiter-containing identifiers from aliasing another dataset/provider tuple, and prevents a cache entry from silently surviving a revision change when the caller uses the returned key.
- Missing tiles, malformed records, invalid query indices and tile-size mismatches return explicit unresolved results. A malformed record is not silently replaced by a neighbouring tile.


A tile may additionally carry `substrateKey`, `elevationBand` and `wetnessClass`. When any optional dimension is present, its matching evidence table is mandatory and must bind the same value. The provider also enforces habitat-specific minimum requirements; for example, a vernal-pool tile needs hydrology evidence, while a kwongan-heath tile needs substrate evidence. No-data and mixed-class tile boundaries must be represented explicitly as missing/unresolved records rather than copied from an adjacent tile.

The reader does not copy the full shard. Treat the loaded shard as immutable for the lifetime of the reader. Recreate the reader and clear/invalidate the associated context cache when the shard changes.

## Artifact production requirements

The repository does not currently contain a production shard or a validated source-to-vocabulary mapping. A future offline preprocessing pipeline must:

1. Record source dataset licenses, versions, dates, geographic coverage and stable feature identifiers.
2. Build tile records using the exact game tile grid and declared tile size.
3. Preserve separate evidence for community, habitat and land use, plus hydrology/substrate/elevation where required. Any optional hydrology, substrate, elevation or wetness value included for a tile must also carry matching provenance evidence.
4. Define boundary policy explicitly. Mixed or ambiguous tiles must be unresolved or split into smaller, separately indexed units; do not choose a dominant class without a documented, defensible rule.
5. Define confidence methodology and temporal validity. The adapter's 0.80 floor is a software gate, not a calibrated probability.
6. Keep the output compact and sharded so the game loads only the relevant local artifact, never a global multi-hundred-megabyte GIS file.

No sample tile in this document is production data. Until a real, versioned shard exists, no runtime integration or ecological classification is enabled.

The dataset reader captures dataset/provider metadata and the tile map in private method state. It does not expose its tile shard or provider table through public fields; the original loaded shard remains caller-owned and must be treated as immutable for the reader lifetime. This keeps the implementation lazy and avoids copying an entire potentially large local shard.
