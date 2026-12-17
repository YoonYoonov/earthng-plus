# Phase 7 — Conservative community registry

Date: 2026-12-17  
Branch: `feature/earthng-1.3-radar`  
Scope: static ecological context registry. Runtime integration remains intentionally isolated until habitat and exact geographic context are available.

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

## Verification and runtime status

Historical resolver/registry regression tests are present in `earthng/test_vegetation_registry.py`; they are not to be run during the current implementation phase.

The registry is not imported by the game runtime and is not connected to a spawn path. The former global diagnostic has since been retired and the generator's existing regional/climate selectors restored. This registry remains a conservative reference layer, not a live habitat classifier.

## Next implementation gate

A runtime caller must not guess community or habitat from climate, longitude, city anchors or ecoregion names. First provide a compact, offline and exact geographic/habitat context source with a documented policy for invalid source geometry. Then add evidence-backed role/asset assignments. Until those prerequisites exist, retain the current generator selectors as fallback and keep the resolver isolated.


## Compatibility hardening

The resolver now rejects an explicitly supplied realm or broad biome when it conflicts with the selected profile (`realm_mismatch`, `biome_mismatch`). Missing realm/biome values remain unknown rather than being inferred. The registry uses the canonical RESOLVE realm vocabulary; the Central Amazon profile is `Neotropic`, not `Neotropical`.

Regression tests cover both mismatch paths and enforce the canonical realm set. These checks are still isolated from runtime spawn paths.


## Current implementation policy (2026-12-17)

No test suites, CI runs, long validators or benchmarks are to be launched while implementation continues. Historical test files and results remain documentation only. The user will perform the final in-game launch and report runtime issues.


## Selector safeguards added after the initial registry

The existing climate/world-zone path now has several conservative anti-misassignment guards while the explicit community resolver remains isolated:

- PNW profile accepts both Seattle Csb and Vancouver Cfb within the existing geographic bounds.
- Australian eucalyptus proxy is limited to temperate and lowland Mediterranean canopy candidates; it no longer overrides tropical or arid climate groups.
- Beach palms respect the existing climate palm-eligibility flag.
- California/western North American proxy sets and sagebrush-style dry-steppe density are restricted to the Northern Hemisphere; southern-hemisphere deserts do not receive the Sonoran saguaro profile.
- The Flora Pack rainforest world zone is withheld globally because its current list mixes Indo-Pacific/cultivated taxa and cannot represent Neotropical or African rainforest communities.
- The African-leaning savanna Flora Pack zone is withheld in the western hemisphere.
- Southern-hemisphere Mediterranean and temperate climates do not receive the Old World / northern-temperate Flora Pack species pools.

These guards reduce known false regional assignments. They do not create new community classification, species-accurate palettes, or habitat resolution. The generic generator climate fallback remains active where a Flora Pack world zone is withheld.


## Installed asset-role catalog (2026-12-17)

`flora.lua` now exposes two read-only catalog helpers:

- `M.roleOf(species)` classifies a declared flora species by placement form: `canopy`, `canopy_conifer`, `subcanopy`, `shrub`, `herb`, `grass`, `reed`, `aquatic`, `vine`, `deadwood`, or `ground_debris`.
- `M.availableByRole()` groups only species whose models are actually available through the current installed VFS / Flora Pack manifest. It uses the same model resolver as spawning, so a species declared in metadata but lacking an installed model is omitted. Results are sorted and cached against the current model table; `M.setManifest()` invalidates the cache.

This is deliberately an asset-role inventory, not an ecological assignment. A shrub model being available does not make that shrub native to every shrubland; a reed model does not imply a wetland; and a conifer model does not establish a local conifer community. The 11 registry profiles therefore remain policy-only until habitat-specific species evidence is added.

The generator's existing spawn paths already distinguish forest undergrowth, ground herbs, deadwood and shoreline bank plants. This catalog provides the missing common vocabulary for later connecting those paths to validated habitat roles without inventing model availability or crossing roles.


### Crosswalk to existing generator spawn paths

Manual inspection of the current generator confirms these existing consumers:

| Existing spawn path | Flora asset role(s) | Current limitation |
|---|---|---|
| Forest stand trees via `M.stand()` / `M.tree()` / `M.plant()` | `canopy`, `canopy_conifer` | Regional tree lists are climate/region selectors, not habitat-specific range maps. |
| Forest undergrowth via `M.undergrowth()` | `shrub` | Stock proxy models are available, but not every proxy is native to every registry community. |
| Small plants via `M.LAYERS` / `M.layer()` | `herb`, `grass` | Optional pack assets only; no model means no flora-pack layer. |
| Shoreline bank via `M.layer('bank')` | `reed`, `aquatic` | Only used on the existing shoreline/water path; not a general wetland classifier. |
| Forest dead material via `M.layer('deadwood')` | `deadwood` | Existing scatter path; no regional deadwood composition is authored yet. |
| Tropical lianas in the species table | `vine` | No separate general vine spawn path is wired by this work. |

The current species metadata does not expose a distinct subcanopy asset role: young tree growth is represented through the shrub/undergrowth path. That distinction must not be fabricated in the registry merely because the registry schema has a `subcanopy` policy label. The asset catalog reports model form and availability; the generator's existing paths remain the authority for what can actually spawn.


### Layer-entry crosswalk and role corrections

The flora asset catalog now also exposes `M.availableLayerEntriesByRole()`. It returns only layer entries whose species have installed models, grouped by the same placement roles, while preserving the original `M.LAYERS` layer name and authored weight. Results are sorted and returned as defensive copies. The cache is tied to the same resolved model table and is invalidated when the manifest changes.

Manual source review also corrected two role edge cases:
- The generic dead-tree species now carries explicit deadwood metadata, so it is classified as `deadwood`, not canopy.
- Heather is explicitly a shrub for asset-role reporting, even though its `herb` metadata remains useful to the existing ground-layer placement path.

This API creates a factual bridge between installed models, the existing layer catalog and placement roles. It does not activate the experimental community registry, alter spawn weights, or establish that a layer or species is ecologically appropriate at a given location.

The role taxonomy also distinguishes `ground_debris` from `deadwood`: the mossy-boulder entry belongs to the existing deadwood scatter layer for placement purposes, but it is not woody material. Explicit per-species role overrides therefore take precedence over generic dead-material metadata. Runtime commit: `bfce704ba9426bdac02adb554782cce0cbd81e15`.

Young-tree variants in `M.SPECIES` carry an explicit `of` parent-species field (for example, `oak_young` / `pine_young`). `M.roleOf()` now classifies those as `subcanopy` before the generic shrub flag is considered. This aligns the asset catalog with the registry's existing subcanopy policy role without changing their current generator placement or claiming a separate sapling spawn path. Runtime commit: `71c1ef4b951764988b45306c18bada60e0089267`.


## Existing Flora palette crosswalk (2026-12-17)

The Puget maritime profile now carries an explicit, non-executable palette reference:

- `palette.status = partial_existing_flora_zone`
- `palette.sourceModule = flora`, `palette.sourceZone = pacific_northwest`
- scope is limited to the existing closed-forest, open-woodland and riparian expressions;
- wetland habitat classification and complete coastal hemlock/cedar/fir representation remain excluded.

This is a pointer to the existing `flora.lua` zone, not a second copy of its species weights. The current zone already contains Douglas-fir, western aspen and black cottonwood model candidates, plus generic/European stand-ins such as Scots pine, Norway spruce, silver fir, larch, alder and birch. It is therefore a partial visual palette with explicit proxy limitations, not a complete Puget native species list. The existing `q.wet` branch is not equivalent to a wetland habitat classifier.

The other ten regional profiles remain without a palette link. Their Phase 5 evidence and reviewed asset coverage do not justify inventing species/model assignments. Layer role records remain policy-only, and the registry is still not imported by runtime generation. Schema version is now 2 to identify the optional palette metadata field.



All profiles now expose a palette status. The ten profiles without an evidence-backed regional link default explicitly to `status = withheld` with reason `no_region_specific_species_and_asset_evidence`; absence is no longer an ambiguous nil field. Only Puget has the partial existing-zone reference described above. This metadata does not change resolver acceptance or runtime placement.


## Palette metadata resolver API

`vegetation_context.lua` now exposes `M.palette(resolution)` alongside `M.layer()`. It returns a palette link only for a resolved context, rejects missing/withheld palettes, checks the exact habitat against a partial palette's declared scope, and rejects unknown palette statuses. Current accepted status is only `partial_existing_flora_zone`; it returns a reference to the existing Flora zone, not species weights or a spawn-ready pool. Callers must still validate model availability and preserve the existing selector fallback. This API does not activate the registry in runtime generation.


## Regional candidate review queues (2026-12-17)

Two additional profiles now record concrete existing Flora model keys for future visual review, without promoting them to ecological palettes:

- **Northern Rockies interior:** `douglas_fir`, `pine`, `spruce`, `fir`, `larch`, `aspen`, `black_cottonwood`; scope is the three forest structures and riparian. The keys are mostly generic. Douglas-fir is explicitly named, but that alone does not establish local suitability. Elevation/aspect selection and native-range claims remain excluded.
- **Central Valley:** `oak`, `poplar`, `willow`, `alder`, `aspen`; scope is oak savanna, foothill oak woodland and riparian woodland. The stock oak is not confirmed valley/blue oak, and poplar is not confirmed Fremont cottonwood. Grassland and vernal-pool/seasonal-wetland flora remain unsupported.

Both use `palette.status = candidate_review_required`. `vegetation_context.palette()` deliberately rejects this status: it is a review queue, not a spawn-ready palette. The other eight unsupported profiles remain `withheld`; Puget remains the only partial existing-zone reference. No registry palette is connected to runtime generation.

The palette accessor also reports the distinct fail-closed reason `palette_candidate_review_required` for these two review queues, rather than collapsing them into the generic unsupported-status result.



## Great Basin candidate review queue (2026-12-17)

The Great Basin profile now records a narrow visual-review queue, not an ecological palette:

- Candidate asset families: path-derived Utah juniper, generic bush and dry-grass forms.
- Scope is restricted to the explicitly supplied `pinyon_juniper_woodland` habitat. No candidate is authorized for sagebrush-steppe, salt-desert shrub or montane shrubland.
- The Utah juniper family is not taxonomically verified as *Juniperus osteosperma*. It must not be used as basin-floor canopy or as a substitute for sagebrush.
- Sagebrush, bitterbrush, shadscale, greasewood and singleleaf pinyon still have no confirmed matching stock asset in the reviewed evidence.
- `palette.status = candidate_review_required`; `vegetation_context.palette()` rejects it. No density, species weights, model assignments or runtime spawn behavior were added.

This preserves the ecological distinction between open shrub-steppe, saline basin shrubland and upland pinyon-juniper woodland. A generic juniper silhouette is not a license to paint the entire Great Basin with conifers.



## Mojave candidate review queue (2026-12-17)

The Mojave profile now records a narrow visual-review queue, not an ecological palette:

- Generic bush and dry-grass model families may be inspected as open low-scrub structural forms within `creosote_bursage_scrub`. They are not identified as creosote bush (*Larrea tridentata*) or white bursage (*Ambrosia dumosa*).
- The path-derived juniper family is review-only for `montane_transition`; it is not a Joshua-tree, Mojave yucca or low-desert canopy substitute.
- `saline_basin` and `joshua_tree_woodland` receive no candidate assets from this record. No reviewed stock model confirms halophyte/saltbush, Joshua tree, Mojave yucca, or cactus identity.
- Sonoran saguaro assignments are explicitly excluded from the Mojave profile.
- `palette.status = candidate_review_required`; `vegetation_context.palette()` rejects it. No density, species weights, model assignments or runtime spawn behavior were added.

This keeps low-elevation creosote-bursage scrub, saline basin vegetation, Joshua-tree woodland and montane transitions distinct. A generic shrub silhouette is not botanical evidence.



## Arabian desert candidate review queue (2026-12-17)

The Arabian profile now records a review-only candidate queue, not an ecological palette:

- Existing `acacia`, `generic_bush` and `dry_grass` families may be inspected as broad structural candidates for wadi/sand-desert contexts. Their model keys do not establish *Vachellia*, ghaf, *Tamarix*, *Calligonum*, *Haloxylon* or native desert-grass identity.
- `date_palm` is review-only for the explicit managed scope `oasis_or_irrigated_settlement`. It is not authorized as wild gravel-desert, dune or generic wadi canopy. A fan-palm mesh is not a date-palm substitute.
- `gravel_rock_desert` receives no woody candidate authorization until a sparse-cover policy exists. Southwest montane transition also remains unassigned.
- `palette.status = candidate_review_required`; `vegetation_context.palette()` rejects it. No density, species weights, model assignments or runtime spawn behavior were added.

This keeps open gravel/rock desert, drainage-fed wadi vegetation, psammophilous dune communities, montane systems and managed oasis planting distinct. Climate class BWh alone cannot select among them.



## Cape Floristic Region candidate review queue (2026-12-17)

The Cape profile now records a restricted visual-review queue, not a regional species palette:

- Generic bush and dry-grass families may be inspected as broad structural forms within fynbos heath, renosterveld and strandveld. They do not establish Proteaceae/proteoid, Erica/ericoid, restioid, renosterbos, native Cape grass or geophyte identity.
- The generic eucalyptus family is explicitly excluded as a Cape native proxy.
- No reviewed stock model confirms Protea, Erica, restio, renosterbos, Cape geophyte, strandveld succulent or Aizoaceae-rich succulent Karoo identity.
- Succulent Karoo transition and indigenous forest pockets receive no candidate authorization in this queue.
- `palette.status = candidate_review_required`; `vegetation_context.palette()` rejects it. No density, species weights, model assignments or runtime spawn behavior were added.

Fynbos, renosterveld, strandveld, succulent Karoo and sheltered indigenous forest remain distinct. In particular, generic Mediterranean shrubs cannot stand in for the Cape's proteoid/ericoid/restioid structure, and the registry does not infer habitat from climate alone.



## Southwest Australia candidate review queue (2026-12-17)

The Southwest Australia profile now has a restricted, non-executable visual-review queue:

- Generic eucalyptus is a canopy-silhouette candidate for jarrah-marri woodland only. It does not establish jarrah, marri or karri identity, and it is not authorized as a mallee substitute.
- Generic bush and dry-grass are broad structural candidates for kwongan review only. They do not represent Banksia, Hakea, Grevillea or restioid identity.
- Mallee woodland and saline woodland transition receive no candidate authorization. The reviewed assets do not establish multi-stem mallee architecture, Triodia hummock grass or saline halophytes.
- Radiata pine remains a managed/introduced planting candidate, not native regional canopy.
- `palette.status = candidate_review_required`; the existing palette accessor rejects it. No model mapping, spawn weight or runtime behavior was added.

Jarrah-marri woodland, karri tall forest, kwongan heath, mallee and saline transitions remain ecologically distinct. In particular, a tall single-trunk eucalyptus silhouette cannot stand in for multi-stem mallee or the low, species-rich structure of kwongan.



## Chilean Matorral candidate review queue (2026-12-17)

The Chilean profile now has a narrow, non-executable visual-review queue:

- Generic bush and dry-grass families may be inspected as broad structural forms in open matorral scrub and espinal savanna only.
- They do not establish peumo, boldo, litre, quillay, patagua, espino (*Vachellia caven*) or native Chilean grass identity.
- No reviewed asset confirms local cactus/bromeliad forms or Andean Nothofagus identity. Sclerophyllous woodland, coastal/mountain transition and Andean transition receive no candidate authorization.
- Generic oak, beech and eucalyptus are not accepted as native Chilean sclerophyllous canopy proxies. Radiata pine remains managed/introduced, not native canopy.
- `palette.status = candidate_review_required`; the palette accessor rejects it. No model mapping, weights or runtime spawn behavior were added.

The Santiago EKG1 neighbourhood's BSk/Csa mix remains a climate sensitivity observation, not a local habitat classifier. Aspect, elevation, moisture and landform are still unresolved inputs; neither broad Mediterranean climate nor the city anchor can choose between matorral, espinal and mountain vegetation.



## Eastern Java-Bali tropical candidate review queue (2026-12-17)

The Java-Bali profile now has a restricted, non-executable structural review queue based on existing Flora species keys:

- `tree_fern`, `bamboo`, `pandan`, `liana_hang` and `liana_trunk` may be inspected as structural candidates in semi-evergreen lowland and montane-volcanic contexts.
- `fern`, `monstera` and `alocasia` are understory-form candidates only. Their presence in the Flora species table does not prove that a model resolves in the installed VFS or that it is native to the local habitat.
- No reviewed asset confirms the documented eastern Java-Bali canopy taxa. Seasonal-deciduous canopy, limestone specialists and lowland native tree identity remain unassigned.
- Coconut palm, mango, rubber tree, breadfruit and banana are excluded from wild native defaults; managed cultivation must be explicit. A broad tropical climate does not authorize plantation or garden species in wild forest.
- `palette.status = candidate_review_required`; the current palette accessor rejects it. No model mapping, weights or runtime spawn behavior were added.

The Denpasar reference point is urban/coastal and cannot identify pristine local forest. Seasonal monsoon forest, semi-evergreen lowland forest, limestone communities and montane volcanic transitions remain distinct; climate class alone does not choose among them.



## Central Amazon candidate review queue (2026-12-17)

The Central Amazon profile now records a restricted structural review queue. It is not a spawn palette:

- `tree_fern`, `bamboo`, `liana_hang`, `liana_trunk` and `fern` are broad structural visual-review candidates only. None establishes Amazonian species identity, a resolved installed model or suitability for every forest type.
- `reed` and `sedge` require independently established wetland/margin context. They are not terra-firme understory defaults and do not identify várzea or igapó tree communities.
- No reviewed asset confirms terra-firme, white-water várzea, black-water igapó or white-sand campinarana canopy taxa. Campina/campinarana receives no candidate authorization.
- Coconut palm is not a generic Amazon canopy proxy. Mango, rubber tree, breadfruit, banana and papaya remain managed-only, not wild native defaults. Water lily is not a floodplain forest proxy.
- Flood regime, white-water versus black-water setting, and white-sand substrate require independent evidence. Rainforest climate and river proximity alone do not select a habitat palette.
- `palette.status = candidate_review_required`; the current accessor rejects it. No model mapping, weights or runtime spawn behavior were added.

Manaus is an urban reference point within a landscape of upland, secondary, riparian and floodplain habitats. The point-level ecoregion label does not classify the local plot or its hydrology.



## Habitat context provider adapter (2026-12-17)

Added `mod/lua/ge/extensions/e2r/vegetation_context_provider.lua` as a data-source-agnostic validation boundary upstream of the existing context resolver. It requires explicit community, habitat and land-use values with matching evidence records, provider/dataset identity, feature IDs, numeric confidence of at least 0.80 and source resolution. Hydrology, substrate and elevation evidence are additionally required for selected habitat groups. The adapter performs no geographic classification, network access or runtime dataset loading and is not yet connected to the spawn path. See `PHASE7_HABITAT_CONTEXT_PROVIDER_CONTRACT.md` for the payload and integration contract.

A successful provider validation does not approve a candidate palette. The existing resolver and palette gate remain unchanged; all candidate-review profiles continue to fail closed.
