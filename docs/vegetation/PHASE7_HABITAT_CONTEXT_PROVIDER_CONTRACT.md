# Phase 7 — Habitat context provider contract

Date: 2026-12-17  
Status: adapter contract implemented; no production data provider connected.

## Purpose

`mod/lua/ge/extensions/e2r/vegetation_context_provider.lua` validates a context payload produced by an independently maintained geographic/habitat provider. It does not classify coordinates, query external services, inspect terrain, infer habitat from climate or select a regional community.

The module is deliberately upstream of `vegetation_context.resolve()`:

1. A provider samples authoritative local data and chooses explicit community, habitat and land-use values.
2. The adapter verifies provider identity, evidence provenance, feature identity, confidence, source resolution and value-to-evidence agreement.
3. The caller passes the returned `result.context` to `vegetation_context.resolve(context, registry)`.
4. The existing resolver applies realm/biome/ecoregion/land-use/habitat constraints. The palette gate still rejects withheld and candidate-review profiles.

A successful adapter result is not proof that the provider's classification is ecologically correct. It means only that the required evidence contract is present and internally bound.

## Input shape

```lua
{
  provider = { id = 'provider_name', version = 'dataset_or_algorithm_version' },
  values = {
    communityKey = 'central_amazon_mosaic',
    habitatKey = 'white_water_varzea',
    landUseKey = 'wild',
    hydrologyKey = 'white_water_floodplain',
    -- substrateKey is required for soil/geology/salinity-bound habitats.
    -- elevationBand is required for montane and mountain-transition habitats.
    -- wetnessClass is optional, but requires matching evidence when supplied.
  },
  evidence = {
    community = {
      value = 'central_amazon_mosaic',
      sourceId = 'source_identifier',
      dataset = 'dataset_name',
      version = 'dataset_version',
      featureId = 'feature_or_record_id',
      confidence = 0.94,
      resolutionM = 30,
    },
    habitat = { ...same fields, value = 'white_water_varzea' },
    landUse = { ...same fields, value = 'wild' },
    hydrology = { ...same fields, value = 'white_water_floodplain' },
    -- substrate/elevation/wetness evidence appears when its matching value is supplied.
  },
}
```

Every required evidence record must:
- carry a non-empty source ID, dataset name/version and feature/record ID;
- include confidence as a finite numeric value in the inclusive range [0.80, 1.0];
- declare source resolution as a finite positive numeric value in metres;
- include a `value` exactly equal to the selected context value; mismatched evidence cannot authorize a different selected class.

The 0.80 threshold is a conservative software acceptance floor, not a scientifically calibrated probability. Providers must document how their confidence values are produced. Do not convert categorical confidence labels into numeric probabilities without a defensible method.

## Habitat-specific evidence gates

In addition to community, habitat and land-use evidence:

| Habitat keys | Required evidence dimension | Required selected value |
|---|---|---|
| `white_water_varzea`, `black_water_igapo`, `wetland`, `seasonal_wetland`, `riparian`, `riparian_woodland`, `wadi_corridor`, `vernal_pool` | `hydrology` | `values.hydrologyKey` |
| `white_sand_campina`, `limestone_forest`, `salt_desert_shrub`, `gravel_rock_desert`, `sand_desert`, `saline_basin`, `fynbos_heath`, `renosterveld`, `strandveld`, `succulent_karoo_transition`, `kwongan_heath`, `saline_woodland_transition`, `sclerophyllous_woodland`, `matorral_scrub` | `substrate` | `values.substrateKey` |
| `montane_transition`, `southwest_montane_transition`, `montane_volcanic_transition`, `subalpine_conifer_forest`, `montane_shrub_woodland`, `coastal_mountain_transition`, `andean_transition` | `elevation` | `values.elevationBand` |

These are required gates in the current adapter, not a complete habitat ontology. In addition, **every optional context value supplied by a tile** (`hydrologyKey`, `substrateKey`, `elevationBand` or `wetnessClass`) must have a matching evidence record even when the habitat does not require that dimension. Supplying evidence without its corresponding value is also rejected. A production provider may require additional dimensions for fire regime, disturbance, soil chemistry, canopy cover, salinity, slope/aspect or seasonal inundation; it must not weaken these checks.

## Output and fail-closed behavior

- Success: `{status = 'resolved', context = ..., provenance = ...}`.
- Failure: `{status = 'unresolved', reason = ...}`; callers must not pass a partial or guessed context to the registry resolver.
- The context uses `source = 'habitat_context_provider'` and carries the provider identity and every validated evidence record in `provenance`. Validated `hydrologyKey`, `substrateKey`, `elevationBand` and `wetnessClass` values are preserved in the normalized context.
- The adapter does not invent `communityKey`, `habitatKey`, `landUseKey` or habitat dimensions.
- Optional climate, realm and ecoregion fields are not copied from the provider payload by this first contract revision. They must not be used as substitute evidence for habitat classification.

## Explicit non-goals and integration limits

- No runtime network access or remote GIS request.
- No loading or parsing of large GeoJSON/RESOLVE datasets in the game runtime.
- No per-plant, per-vertex or per-scatter-point classification. A future provider must resolve once per tile/build context and cache its result.
- No fallback from missing evidence to climate class, longitude, city, nearest biome or neighboring habitat.
- No automatic approval of candidate-review palettes, no species/model assignment, no density or spawn weights.
- No change to existing selectors or generator behavior. The adapter is not yet called by the production spawn path.

## Next integration requirements

1. Select and version the actual local data sources for land cover/use, terrain/elevation, substrate and hydrology; record licenses and geographic coverage.
2. Define stable feature IDs and deterministic coordinate-to-feature lookup outside the per-plant path.
3. Document confidence calibration, boundary handling, temporal validity and no-data behavior.
4. Add explicit mapping from source classifications to the registry's community/habitat vocabulary, with an unknown result for ambiguous or unsupported cases.
5. Connect the adapter at tile/build-context construction only after the provider's data format and performance profile are established.
6. Keep palette authorization and asset visual review as separate gates.

No tests, validators, CI, benchmarks or BeamNG runtime checks were run for this implementation.
