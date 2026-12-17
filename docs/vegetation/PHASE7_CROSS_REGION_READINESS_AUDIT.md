# Phase 7 — Cross-region readiness and consistency audit

Date: 2026-12-17  
Branch: `feature/earthng-1.3-radar`  
Scope: static source review of the regional registry, context resolver, Flora species/model metadata and current Phase 7 evidence notes. No tests, validators, CI, benchmarks or BeamNG runtime checks were run.

## Executive status

The registry currently contains **11 regional community profiles** covering the 11 unique RESOLVE ECO_IDs represented by the 12 Phase 5 reference points. This is coverage of reference-point community design, not global ecological coverage.

| Community key | Reference ECO_ID | Palette status | Candidate scope / boundary |
|---|---:|---|---|
| `puget_maritime_forest` | 364 | `partial_existing_flora_zone` | Existing PNW Flora zone only; closed forest/open woodland/riparian scope; not a new registry-driven palette |
| `northern_rockies_interior` | 361 | `candidate_review_required` | Conifer habitat review only; elevation and moisture unresolved |
| `central_valley_mosaic` | 385 | `candidate_review_required` | Oak woodland/savanna and riparian woodland review; grassland/wetland flora withheld |
| `great_basin_shrub_steppe` | 430 | `candidate_review_required` | Pinyon-juniper woodland review only; basin-floor shrub-steppe not authorized |
| `mojave_desert_scrub` | 433 | `candidate_review_required` | Creosote-bursage structural review and montane juniper review; saline/Joshua-tree identity withheld |
| `cape_floristic_mosaic` | 90 | `candidate_review_required` | Fynbos/renosterveld/strandveld structural review; succulent Karoo and forest pockets withheld |
| `southwest_australia_mosaic` | 206 | `candidate_review_required` | Jarrah-marri silhouette and kwongan structural review; mallee and saline transitions withheld |
| `chilean_matorral_mosaic` | 596 | `candidate_review_required` | Matorral/espinal structural review; sclerophyllous and Andean identities withheld |
| `arabian_desert_mosaic` | 809 | `candidate_review_required` | Wadi/sand-desert review; gravel desert has no candidate authorization; date palm managed-only |
| `java_bali_tropical_mosaic` | 230 | `candidate_review_required` | Semi-evergreen lowland/montane structural review; seasonal deciduous and limestone species withheld |
| `central_amazon_mosaic` | 473 | `candidate_review_required` | Terra-firme/várzea/igapó structural review only; white-sand campina/campinarana withheld |

**Readiness count:** 1 partial existing-zone link, 10 candidate-review queues, 0 fully approved regional palettes, 0 registry-backed spawn-weight sets.

**Implementation status:** the standalone regional lookup prototype now has a streaming EGR1 geometry builder, a coarse tile candidate-index builder, Lua readers/resolver, local random-access loader and SHA-256 implementation. The builder/oracle include post-quantization topology gates, source/encoded antimeridian checks, dense-directory integrity and cross-artifact identity checks. These are implementation changes only: no artifacts or GEOS corpus have been generated in this phase, no Lua/GEOS parity has been established, and the loader has not been run in BeamNG. The lookup is not connected to the ecological context provider or generator.

## Static consistency findings

### 1. Resolver and palette gate agree with the conservative status model

- `vegetation_context.resolve()` requires explicit `communityKey` and `habitatKey`; it does not infer either from longitude, climate, ecoregion, biome or city.
- Profiles require `wild` land use. Missing land-use context fails closed; mapped/managed placement origins do not silently become wild.
- Realm, biome and ecoregion constraints reject mismatches when those context fields are supplied. They are not inferred by the resolver.
- `vegetation_context.palette()` rejects `withheld` and `candidate_review_required`. The only currently accepted palette status is `partial_existing_flora_zone`; it now requires a non-empty source module, source zone and dense, unique, non-empty habitat scope, and returns a detached copy.
- `vegetation_context.layer()` exposes only explicitly declared roles, returns a detached copy, and does not cross-fallback between roles.
- Context normalization rejects supplied ECO_ID values unless they are finite terrestrial uint16 integers. Nested provenance is deep-copied to prevent post-validation mutation through shared table references.
- The provider requires evidence for all supplied dimensions; required habitat-specific dimensions include hydrology for wet/floodplain/riparian/wadi/vernal-pool, substrate for soil/geology/salinity-bound habitats, and elevation for montane/coastal-mountain/Andean transitions.
- The per-tile cache stores only structurally valid resolved/unresolved results; context dataset cache keys use length-prefixed components to prevent delimiter collisions.
- Registry layer entries are policy-only metadata, not asset assignments or density/weight instructions.

### 2. Candidate metadata is not executable model mapping

Two candidate vocabularies coexist intentionally:
- `candidateModelKeys` names keys in the Flora species table for structural inspection.
- `candidateFamilies` names path-derived inventory families for human asset review.

Neither field is consumed by the resolver as a spawn assignment. Neither approves a species identity, installed VFS path, material, scale, LOD, visual appearance or runtime use. Do not convert these lists directly into weights or generator selectors.

### 3. Flora role inventory is an availability crosswalk, not ecological suitability

Flora's role inventory is derived from the current species/model metadata and resolved model availability. It can help identify which installed entries claim a broad structural role, but it does not establish:
- a regional native range;
- suitability for a named habitat;
- a correct species identity for a generic stock proxy;
- local land cover, substrate, flood regime, elevation or disturbance;
- runtime material/LOD/rendering correctness.

A key in the species table is not proof that its model resolves in the current VFS. Pack presence and stock fallback must remain explicit.

### 4. Regional evidence boundaries are now represented, but not resolved at runtime

The ten candidate-review profiles now record regional exclusions and limited structural scopes. The most important unresolved ecological splits remain:
- Great Basin basin-floor shrub-steppe versus pinyon-juniper uplands;
- Mojave saline basin/Joshua-tree/montane transitions;
- Arabian gravel desert versus wadi, dune and managed oasis;
- Southwest Australia mallee and saline woodland transitions;
- Cape succulent Karoo and indigenous forest pockets;
- Chilean sclerophyllous and Andean transitions;
- Java-Bali seasonal deciduous, semi-evergreen, limestone and montane communities;
- Amazon terra-firme, white-water várzea, black-water igapó and white-sand campinarana.

The registry lists habitat keys, but a validated source of those local habitat keys is still absent. A caller supplying arbitrary strings is not a habitat classifier.

## Integration blockers

1. **No production habitat-context dataset/provider.** The evidence-gated adapter, schema-v1 offline tile reader and bounded per-tile cache now exist as infrastructure. No validated geographic/terrain/land-cover/hydrology source shard or source-to-vocabulary mapping exists, and none of these modules is connected to the spawn path.
2. **No regional palette is approved for new spawning.** Candidate review is not approval; all ten candidate profiles remain rejected by the palette accessor.
3. **No full candidate visual review.** Inventory path/family and static file checks do not substitute for model-viewer or in-game review.
4. **No complete near/far representation crosswalk.** ForestItemData, TSStatic fallback, imposters/LODs, OSM rows/points, GroundCover and detail-cell scatter need explicit consistent treatment before regional mappings are enabled.
5. **No regional density/cover policy.** Structural differences such as open scrub, heath, savanna, closed forest, wetlands and sparse desert cannot be represented safely by species choice alone.
6. **Reference points are not habitat plots.** Ecoregion IDs constrain broad geography only; the 12 city/reference points do not establish local natural vegetation or pre-conversion land cover.

## Safe next implementation sequence

1. Obtain or author licensed, versioned source data and an offline preprocessing pipeline that emits the schema-v1 tile shard. Populate it only with provenance-backed classifications, confidence methodology and explicit unknown/boundary handling. It must not infer habitat from climate or ecoregion alone.
2. Finish targeted visual review of the existing candidate assets and record exact VFS paths, role, evidence status and limitations.
3. Define cover/density and wetland/floodplain/sparse-desert policies independently from species selection.
4. Crosswalk each approved role/model through every applicable near/far/OSM/turf/detail spawn representation.
5. Keep Flora Pack present/absent behavior and managed/editor-authored placements separate.
6. Enable one narrowly scoped regional palette only after evidence review and explicit approval; keep all other profiles fail-closed.

## Handoff

This audit is a static consistency and readiness review. It does not claim syntax, test, CI, asset-rendering or BeamNG runtime verification. No runtime generator behavior was changed by this audit.

### 5. Context evidence gates reject unproven optional dimensions

The provider requires explicit evidence for community, habitat and land use. Habitat-specific gates additionally require hydrology for wetland, floodplain, riparian, wadi and vernal-pool contexts; substrate for white-sand, limestone, saline, dune/rock, fynbos, renosterveld, strandveld, succulent-Karoo, kwongan and selected Mediterranean woodland/scrub contexts; and elevation for montane, subalpine, coastal-mountain and Andean transitions. Any optional hydrology, substrate, elevation or wetness value supplied by a tile must also have matching provenance evidence. This is a conservative input contract, not a classifier: it does not create any geographic data or turn candidate profiles into approved palettes.

Context normalization rejects invalid supplied ECO_ID values. The context cache accepts only well-formed `resolved`/`unresolved` results, and partial palette access requires source module, source zone and a dense, unique, non-empty habitat scope. These checks reduce malformed or under-specified data entering the pipeline but do not replace a real licensed dataset and review.
- Runtime context input treats ECO_ID as a numeric schema field rather than coercing strings. Partial palette habitat scope is validated by explicit entry count and maximum index, avoiding Lua's undefined sparse-table length behavior.
