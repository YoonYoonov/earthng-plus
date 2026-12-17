# Phase 7 — Conservative community registry

Date: 2026-12-17  
Branch: `feature/earthng-1.3-radar`  
Scope: static ecological context registry and integrity tests. No runtime integration.

## Purpose

Add the first data layer consumed by the isolated Phase 7 context resolver. The registry preserves the regional distinctions synthesized in Phase 5 while refusing to invent local habitat, species identity, model assignments or spawn weights.

## Profiles

The registry contains 11 reference community profiles for the 12 Phase 4 anchors. Seattle and Vancouver intentionally share the Puget maritime profile and RESOLVE ECO_ID 364; their different EKG1 climate samples do not automatically select a different community.

| Profile | Reference ECO_ID | Explicit habitat distinctions |
|---|---:|---|
| Puget maritime forest | 364 | closed forest, open woodland, riparian, wetland |
| Northern Rockies interior | 361 | ponderosa open woodland, mixed conifer, subalpine conifer, riparian |
| Central Valley mosaic | 385 | valley grassland, oak savanna, foothill oak woodland, riparian woodland, vernal pool, seasonal wetland |
| Great Basin shrub-steppe | 430 | sagebrush steppe, salt-desert shrub, pinyon-juniper woodland, montane shrub/woodland |
| Mojave desert scrub | 433 | creosote-bursage scrub, saline basin, Joshua-tree woodland, montane transition |
| Cape Floristic mosaic | 90 | fynbos, renosterveld, strandveld, succulent Karoo transition, indigenous forest pocket |
| Southwest Australia mosaic | 206 | jarrah-marri woodland, kwongan heath, mallee woodland, saline woodland transition |
| Chilean matorral mosaic | 596 | sclerophyllous woodland, matorral scrub, espinal savanna, coastal/mountain transitions |
| Arabian desert mosaic | 809 | gravel/rock desert, wadi corridor, sand desert, southwest montane transition |
| Java-Bali tropical mosaic | 230 | seasonal moist-deciduous, semi-evergreen lowland, limestone, montane/volcanic transition |
| Central Amazon mosaic | 473 | terra-firme, white-water varzea, black-water igapo, white-sand campina |

## Data contract and limits

- Each profile has an explicit realm, broad biome key, reference ecoregion constraint, habitat allow-list and wild-only land-use scope.
- Habitat keys are accepted only when explicitly supplied by a caller. The registry does not classify coordinates, climate, terrain, water, soil or land cover.
- The layer records are structural policy placeholders only (`structural_policy_only`). They define role names, not density values, species, asset paths, visual proxies, or spawn weights.
- No managed profile is introduced here. Parks, towns, gardens, orchards, roadsides and OSM-mapped vegetation remain separate origins and cannot resolve through these wild-only profiles.
- Wild-only scope is fail-closed: when a profile declares `landUses`, a caller must provide an explicit compatible `landUseKey`; missing land-use context is unresolved, never assumed to be wild.
- Ecoregion IDs are compatibility constraints, not proof that the whole ecoregion has one habitat.
- No profile contains a species-to-mesh mapping. Botanical and asset evidence gates remain unchanged.

## Verification

`earthng/test_vegetation_registry.py` checks profile count, required metadata, wild-only scope, policy-only layer records, exact habitat resolution, ecoregion rejection, no climate/ecoregion inference and managed-origin rejection.

The registry is not imported by the game runtime and is not connected to any spawn path. `generator.lua`, `flora.lua`, `biome.lua`, `turf.lua`, `detail.lua`, `world.lua`, the current three-group diagnostic mix and all assets remain untouched.

## Next gate

Run the new LuaJIT-backed tests and CI. Then review registry keys and habitat naming before introducing a disabled-by-default caller seam. Do not integrate generator or assign assets until exact-path Phase 2 evidence and visual review are available.


## Compatibility hardening

The resolver now rejects an explicitly supplied realm or broad biome when it conflicts with the selected profile (`realm_mismatch`, `biome_mismatch`). Missing realm/biome values remain unknown rather than being inferred. The registry uses the canonical RESOLVE realm vocabulary; the Central Amazon profile is `Neotropic`, not `Neotropical`.

Regression tests cover both mismatch paths and enforce the canonical realm set. These checks are still isolated from runtime spawn paths.
