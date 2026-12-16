# Phase 5 — California Central Valley BeamNG asset review shortlist

Date: 2026-12-16  
Branch: `feature/earthng-1.3-radar`  
Inventory snapshot: `BeamNG_Vegetation_Asset_DB/20261216_111643`  
Registry: `docs/vegetation/VEGETATION_ASSET_REGISTRY.json` v0.2.0

## Scope and limitation

This is a path, role, metadata and static-validation shortlist for the six communities in `PHASE5_CALIFORNIA_CENTRAL_VALLEY_COMMUNITIES.md`. It is **not visual approval**. The inventory's model validator checks DAE structure and indices; it does not render meshes or establish leaf shape, bark, colour, scale, material, LOD quality, pivot, collision, or ecological identity.

The validation snapshot reports 740 models checked: 725 verified and 15 warning. The report explicitly says this is static analysis, not a full renderer or visual check. The model path list is deduplicated by content fingerprint and may have several VFS paths/copies. Do not copy a path from the inventory into runtime code without checking the actual active VFS path and existing spawn mechanism.

## Candidate queue

### A. First-priority visual inspection

| Priority | Candidate path | Static result | Potential use | Decision |
|---|---|---|---|---|
| A1 | `assets/meshes/foliage/trees_library/oak/tree_oak_large_a.dae` | verified; 4 geometries, 4 meshes, 7,968 triangles | Valley-oak savanna canopy visual proxy | Inspect silhouette, canopy spread, scale and leaf material. Taxonomy stays *Quercus* spp. / generic oak. |
| A1 | `assets/meshes/foliage/trees_library/oak/tree_oak_large_b.dae` | verified; 4 geometries, 4 meshes | Valley-oak savanna canopy visual proxy | Same checks; compare with large_a. |
| A1 | `assets/meshes/foliage/trees_library/oak/tree_oak_large_c.dae` | registry candidate; technical result not separately quoted here | Valley-oak savanna canopy visual proxy | Check before use. |
| A1 | `levels/west_coast_usa/art/shapes/trees/trees_oak/oak_a.dae` | verified; 5 geometries, 5 meshes | Alternate generic oak silhouette | Compare visually with library oak. Keep generic identity. |
| A1 | `levels/west_coast_usa/art/shapes/trees/trees_oak/oak_b.dae` | candidate | Alternate generic oak silhouette | Inspect. |
| A1 | `levels/west_coast_usa/art/shapes/trees/trees_oak/oak_c.dae` | candidate | Alternate generic oak silhouette | Inspect. |
| A1 | `levels/west_coast_usa/art/shapes/trees/trees_oak/oak_d.dae` | candidate | Alternate generic oak silhouette | Inspect. |
| A1 | `levels/automation_test_track/art/shapes/trees/trees_poplar/s_poplar_large_01.dae` | verified; 5 geometries, 5 meshes, 28,642 triangles | Tall riparian-tree visual proxy only | Compare crown, trunk and branching to Fremont cottonwood references. Never label as *Populus fremontii* from filename alone. |
| A1 | `levels/automation_test_track/art/shapes/trees/trees_poplar/s_poplar_large_02.dae` | candidate | Alternate poplar visual proxy | Inspect. |
| A1 | `levels/automation_test_track/art/shapes/trees/trees_poplar/s_poplar_large_03.dae` | candidate | Alternate poplar visual proxy | Inspect. |
| A1 | `levels/east_coast_usa/art/shapes/groundcover/3d_grass_test/s_grass_green_long_01.dae` | verified; 1 geometry, 1 mesh | Grassland structure | Inspect whether this is an individual tuft, patch or test-only helper; assess repetition and scale. |
| A1 | `levels/east_coast_usa/art/shapes/groundcover/3d_grass_test/s_grass_green_short_01.dae` | registry candidate | Short grassland layer | Inspect with long variant. |
| A1 | `levels/johnson_valley/art/shapes/groundcover/s_gc_dry_grass_01.dae` | verified; 1 geometry, 1 mesh | Dry-season grass colour/structure proxy | Inspect hue and silhouette; Johnson Valley provenance does not make it ecologically native to the Central Valley. |
| A1 | `assets/meshes/props/nature/s_road_side_drain_dirt/s_road_side_drain_grass_4m_a.dae` | registry groundcover candidate | Broad groundcover patch | Inspect whether it is a roadside drainage assembly rather than a reusable groundcover instance. |
| A1 | `assets/meshes/foliage/bushes/generibush.dae` | verified; 4 geometries, 4 meshes | Generic shrub layer | Inspect silhouette and whether it looks natural in oak savanna/riparian edge. Generic morphotype only. |

### B. Conditional / community-specific inspection

| Candidate | Potential use | Why conditional |
|---|---|---|
| `levels/Utah/art/shapes/trees/Juniper/Juniper_bush_small_01.dae` and dry variants | Dry foothill scrub / open woodland edge | Not a default Central Valley grassland shrub. Confirm species identity and visual form; likely genus-only at best. |
| `levels/Utah/art/shapes/trees/Juniper/Juniper_tree_01.dae` through `04.dae` | Dry foothill / rocky scrub candidate | Check actual form, scale and whether they are single-tree instances. Do not assume all junipers represent California native foothill taxa. |
| `levels/west_coast_usa/art/shapes/trees/trees_eucalyptus/eucalyptus_tall.dae` | Managed urban/agricultural planting only | Introduced genus; not native Central Valley wild community. The `eucalyptus_group.dae` is a group mesh and `eucalyptus_tall_distant.dae` is a distant/LOD asset, not a normal single-tree candidate. |
| `levels/west_coast_usa/art/shapes/trees/trees_conifer/redwood_tall.dae` and related redwood forms | Not in the Central Valley base palette | Coast redwood vs giant sequoia identity unresolved; coastal/fog-belt or Sierra montane context is not Sacramento valley-floor grassland. Exclude from initial valley-floor shortlist. |
| `levels/italy/art/shapes/trees/trees_italy/cork_oak_large_1.dae`, `cork_oak_medium.dae` | No default Central Valley assignment | Cork oak is Mediterranean; it is not a substitute for Valley Oak. |
| `levels/italy/art/shapes/trees/trees_italy/holm_oak.dae` and city variants | No default Central Valley assignment | Holm oak is Mediterranean; urban ornamental planting would need a separate explicit managed-planting decision. |
| `levels/east_coast_usa/art/shapes/trees/trees_aspen/tree_aspen_large_a.dae` | Not a Central Valley cottonwood substitute | Birch-folder/aspen-basename identity conflict remains unresolved; aspen ecology is not a defensible proxy for riparian Fremont cottonwood. |

## Explicit exclusions from normal single-instance candidate pools

Keep these roles separate unless their intended placement path is confirmed:
- `*_forest_*.dae` group/forest variants;
- `*_group.dae` combined group meshes;
- `*_distant.dae` LOD/distant models;
- `*_wall.dae`, `*_overhang_*.dae` special-placement geometry;
- deadwood, logs, blockers, collision helpers and compound road-sign grove assets.

## Community coverage assessment

| Community | Best available current candidate class | Coverage |
|---|---|---|
| CV-GRASS | Generic long/short/dry grass and generic groundcover | Partial structural proxy; no verified native perennial grass or vernal-pool taxa |
| CV-OAK-SAVANNA | Generic oak large variants + grass layer | Best current candidate; species identity and visual fit unconfirmed |
| CV-FOOTHILL | Generic oak + conditional juniper/grass | Weak; no verified blue oak or foothill pine identity |
| CV-RIPARIAN | Generic poplar candidates + generic shrub | Weak; no verified Fremont cottonwood, willow, sycamore, alder or ash model |
| CV-VERNAL | Generic low groundcover only | Major gap; no verified vernal-pool flora or seasonal wetland plant set |
| CV-URBAN | Eucalyptus and existing planted/decorative sets | Possible managed planting only; inspect existing selector ownership and intended placement |

## Recommended visual review protocol

For each candidate, collect:
1. one isolated daylight screenshot at a consistent camera distance;
2. one close view of canopy/leaf material;
3. one scale comparison beside a known-size object or player vehicle;
4. one in-world placement screenshot showing how it reads in a small group;
5. exact VFS model path and whether the model is individual, group, LOD, or special-placement geometry.

Then assign one of:
- `visual_approved_proxy`: acceptable shape for a named broad morphotype, not a botanical species claim;
- `visual_rejected`;
- `needs_material_or_scale_check`;
- `special_placement_only`;
- `identity_unresolved`.

Do not change registry taxonomy/ecology fields until evidence supports them. Do not change runtime selectors or spawn weights as part of this review.

## Current conclusion

The most defensible first inspection set is generic oak canopy + generic grass + generic shrub. Poplar is a secondary riparian silhouette candidate only. Eucalyptus belongs, if anywhere, in a separate managed/ornamental planting layer. Cork oak, holm oak, redwood and ambiguous aspen assets must not be used as automatic Central Valley native vegetation.

No Lua, generator, flora, biome, asset, registry taxonomy, runtime selector, or diagnostic mix was modified. No in-game visual verification is claimed. This shortlist is a request for actual rendered inspection, not approval to integrate the assets.


## Follow-up: forest placement and managed-item cross-check

The Phase 2 validation outputs provide stronger evidence than filename search alone:

- `forest_type_references_validation.csv` contains resolved references for the three `s_poplar_large_01/02/03` models. The corresponding `.forest4.json` definitions exist in both Automation Test Track and Snowy Mountain; their combined placement records in this snapshot are 436 (158+155+97 and 9+6+11). This confirms that these are registered forest types in the scanned content, not that they are Fremont cottonwood.
- Oak large variants `tree_oak_large_a/b/c` and oak bush variants `tree_oak_bush_a/b/c` have resolved managed-item references and forest definitions across several levels. Their use in East Coast USA, Derby and other levels proves the engine-side placement data exists; it does not identify a North American oak species.
- `generibush` and `generibush_small` have resolved forest definitions across multiple levels. They are usable as generic shrub candidates only after visual review.
- Utah `Juniper_tree_01..04` and associated bush variants have resolved forest definitions. This is stronger evidence of engine placement support, but not a reason to put Utah juniper into the Central Valley valley-floor profile.
- West Coast USA `eucalyptus_tall` has a resolved forest definition. Keep it restricted to managed/ornamental planting, not native wild communities.
- The managed-item table contains legacy IDs `tree_poplar_a` and `tree_poplar_b` whose referenced `poplar_a.dae` / `poplar_b.dae` paths are not found in the scanned archives. Do not select these stale/unresolved IDs. Prefer the three `s_poplar_large_0x` entries whose actual paths and forest definitions resolve.

### Important interpretation

A resolved forest type means the `.forest4.json` placement definition points to a managed-item ID and the associated model path was found in the scanned archive inventory. It does **not** prove:
- that the model looks like the named species;
- that every material/texture dependency resolves in the same archive or active VFS;
- that the model is suitable for the Central Valley;
- that a particular level's placement count should become a spawn weight in EarthNG.

The reviewed material dependency index contains many `UNRESOLVED_BY_INDEX` and `BASENAME_ONLY` entries. The scanner itself warns these are index-level results and do not prove runtime absence. Material dependency resolution needs a separate VFS-aware audit before model integration.

## Visual inspection availability

The repository contains no preview renders or model screenshots for these stock assets. The vegetation scanner explicitly indexes DAE/CDAE paths and does not read model geometry; Phase 2 static validation checks geometry/index integrity but does not render a model. Therefore this review cannot honestly provide a visual contact sheet from repository data alone.

When a candidate's botanical identity or silhouette matters, the next useful evidence is an in-game or model-viewer screenshot of the exact VFS model, preferably isolated against a neutral background with a scale reference. Send that screenshot here; a second vision model can propose a likely identity, and the result will be stored as an attributed hypothesis rather than silently promoted to confirmed taxonomy.


## Follow-up: broader tree and groundcover coverage audit

A second pass over the complete `vegetation_models_unique.csv` model-path inventory was used to check whether the initial shortlist had missed other plausible Central Valley morphotypes. The audit searched the tree, shrub and groundcover role families, then cross-checked candidate paths against `forest_type_references_validation.csv`. This remains an inventory/metadata review: the CSV's validation note explicitly says geometry was not inspected.

### Additional findings

- **No indexed willow, Fremont cottonwood, sycamore, alder or ash model family was found** in the scanned tree/shrub/groundcover model-path inventory. This strengthens the documented riparian asset gap; it does not prove such assets cannot exist outside this snapshot or in unindexed content.
- **West Coast USA oak assets** (`oak_a.dae`, `oak_b.dae`, `oak_c.dae`, plus `oak_a_distant.dae`) are additional oak silhouette candidates. The distant variant is LOD/distant geometry and must not enter a normal single-instance pool. The ordinary oak paths have resolved archive entries, but the reviewed forest-reference CSV does not show the same kind of resolved managed-item forest definitions for all these paths. Keep them as visual-review candidates, not as already-approved spawn assets.
- **Radiata pine** paths (`pine_radiata_large.dae`, `pine_radiata_small.dae`, `pine_radiata_forest.dae`, `pine_radiata_weathered.dae`) have resolved forest-definition references in West Coast USA. Radiata pine is a California coastal/managed-planting candidate, not a defensible default Central Valley native foothill tree. The forest/group and weathered variants need separate treatment; do not promote them into valley-floor or native foothill pools on filename alone.
- **Existing Utah juniper** remains a dry-foothill-only conditional silhouette candidate. Its Utah path and placement metadata do not establish that it is the locally appropriate Central Valley foothill juniper.
- **Generic grass clump** (`levels/west_coast_usa/art/shapes/trees/grassclump_large.dae`) has a forest-reference record, but its actual shape/role must be visually checked before treating it as groundcover. It may be a larger clump/placement unit rather than a small grass tuft.
- The inventory contains numerous additional shrub, bush, deadwood, forest/group, wall and LOD variants. These are not automatically new ecological candidates. Generic shrub forms remain unidentified visual proxies; deadwood, grouped meshes, forest variants and LOD/distant meshes stay outside normal single-instance vegetation pools unless their placement semantics are explicitly supported.

### Shortlist status after this pass

| Community | Best evidence-backed asset direction | Remaining gap |
|---|---|---|
| CV-GRASS | Generic green/dry grass candidates; grassclump_large as uncertain assembly | No confirmed native grass species or vernal-pool ground layer |
| CV-OAK-SAVANNA | Generic oak large variants; West Coast oak variants as extra visual candidates | No confirmed valley oak identity; rendered shape/scale/material review pending |
| CV-FOOTHILL | Generic oak plus conditional juniper; radiata pine excluded from native default | No confirmed blue oak / foothill pine match |
| CV-RIPARIAN | Three resolved poplar models as silhouette-only candidates | No willow/cottonwood/sycamore/alder/ash family found in this inventory pass |
| CV-VERNAL | Generic low grass only | Major seasonal-wetland and vernal-pool flora gap |
| CV-URBAN | Eucalyptus tall / radiata pine only as managed planting candidates where appropriate | Must remain separate from native vegetation profiles |

No screenshot or rendered model was available in this audit. No candidate has gained visual approval or botanical species status. The next screenshot queue should remain limited to the oak variants, poplar variants, grass/grassclump candidates, generic shrub, and (only if needed for managed planting) eucalyptus/radiata pine. No Lua, generator, selector, spawn weight, registry taxonomy/ecology, asset, or diagnostic mix was modified.


## Follow-up: candidate mesh-validation status

Cross-checked the candidate shortlist against `phase2_validation/models_validation.csv` and the associated geometry-warning detail file. The relevant snapshot summary is 740 models checked (725 `verified`, 15 `warning`), with zero fatal errors reported by the validation summary. These are static DAE/index checks only.

- The canonical generic oak candidates `tree_oak_large_a.dae` and `tree_oak_large_c.dae`, plus `tree_oak_bush_a/b/c.dae`, are marked `verified`.
- Canonical `tree_oak_large_b.dae` is marked `warning`: two degenerate/repeated-vertex triangles are recorded in the source asset. Its level copies also carry repeated-vertex warnings (five in the scanned copies). This is not a demonstrated runtime failure, but it should be a lower-priority visual candidate and should not be described as cleanly verified.
- The three `s_poplar_large_01/02/03.dae` candidates are marked `verified` in both Automation Test Track and Snowy Mountain copies.
- Generic `generibush` / `generibush_small`, green long/short grass variants, dry grass variants, roadside 4 m grass assets, West Coast `grassclump_large`, Utah juniper tree variants, radiata pine variants, and `eucalyptus_tall` are marked `verified` in the listed model-validation records.

The word `verified` here means the static geometry/index checks passed; it does not mean visually suitable, correctly scaled, materially complete, correctly placed, or botanically identified. Oak large B's warning is a triage note, not grounds for assuming it is unusable. No runtime or registry changes were made.


## Follow-up: material dependency audit and extension-normalization correction

The first read of `phase2_validation/materials_validation.csv` and `textures_validation.csv` appeared to show that all references for the candidate families were missing. A deeper cross-check against the raw archive texture inventory corrected that interpretation.

### What the archive inventory actually shows

- Candidate-related material files are successfully parsed. The material references commonly use `.png` paths, for example `assets/materials/tree/oak/t_oak_bark/t_oak_bark_b.color.png`.
- The raw `textures.csv` inventory records the corresponding texture asset in the archive with the same path stem but a `.dds` extension, e.g. `assets/materials/tree/oak/t_oak_bark/t_oak_bark_b.color.dds` in `content/assets/materials/tree.zip`.
- Across the candidate-related material dependency rows selected from the reviewed dependency inventory, **1,182 of 1,222 rows** have an exact path match after normalizing the referenced `.png` extension to the archived `.dds` extension. These 1,182 rows represent 285 distinct archived texture paths.
- **40 rows / 11 distinct references** remain unmatched by that extension-normalized lookup. Most unmatched references belong to merged-foliage material variants in the broad oak/Italy material libraries. Four West Coast USA references also remain unmatched in the oak/conifer material set: three WCU oak bark textures and one Douglas-fir trunk color texture. These require targeted follow-up rather than being silently counted as resolved.
- Generic bush textures are present in `content/assets/materials/foliage.zip`; oak, poplar, eucalyptus and conifer texture families are present in `content/assets/materials/tree.zip`; green and dry grass texture families are present in `content/assets/materials/foliage.zip`.

### Correct interpretation

The earlier `UNRESOLVED_BY_INDEX` / `not_found_in_archive` flags are false negatives for many of these dependencies because the Phase 2 validator compares the literal `.png` reference against archive paths while the raw inventory contains corresponding `.dds` entries. The extension-normalized archive match is stronger evidence that the texture payload exists in scanned archives, but it does **not** prove that the engine resolves the material's `.png` reference to that `.dds` payload at runtime. That mapping, VFS overlay precedence, and actual material rendering still need an in-game check.

Therefore, do not label the oak/poplar/grass/generic-bush texture sets as missing wholesale. Record them as `archive_texture_counterpart_found_runtime_mapping_unverified` where the extension-normalized path match exists. Keep the 11 unmatched reference paths in a separate follow-up queue. This is a correction to the interpretation of the Phase 2 dependency report, not a change to the original scanner output.

### Practical effect on the shortlist

- Generic oak, poplar, generic bush, and green/dry grass candidates remain viable for the next visual inspection stage; their principal texture families have corresponding `.dds` archive entries.
- West Coast oak and radiata pine candidates need extra care because a small number of West Coast-specific material references remain unmatched.
- Eucalyptus has its bark texture counterpart in the tree texture archive; its leaf/material completeness and visual suitability remain subject to runtime inspection.
- No material has been visually approved, and no species identity is inferred from texture names.

No Lua, generator, selector, spawn weight, registry taxonomy/ecology, asset, or diagnostic mix was modified.


## Follow-up: triage of the 11 unmatched texture references

A source-material-level pass was performed on the 11 unique references (40 repeated dependency rows) that did not match the archive texture inventory after `.png` → `.dds` extension normalization. None of the 11 has an exact basename match anywhere in the scanned `textures.csv` inventory, so these remain genuinely unmatched within this snapshot rather than simple extension-only false negatives.

### Grouped findings

1. **Oak merged foliage — 2 references.** `t_oak_merged_foliage_d.color.png` and `t_oak_merged_foliage_nm.normal.png` are referenced by the broad `trees_oak/main.materials.json` catalogs in Derby, Driver Training, Industrial, Hirochi Raceway and East Coast USA. These are shared catalog entries. The index does not establish that the specific generic oak large meshes shortlisted from `assets/meshes/foliage/trees_library/oak/` bind to this merged-foliage material. Keep this as an unresolved oak-library material dependency, not as proof that the shortlisted oak meshes render incorrectly.
2. **Italy merged foliage / cork oak — 5 references.** Four Italy merged-foliage maps (base color, normal, occlusion and roughness) plus one cork-oak trunk normal map are referenced by `trees_italy/main.materials.json` catalogs across Italy/Cliff/Small Island/Driver Training/Industrial. These are Mediterranean/Italy library material dependencies and do not belong in the Central Valley candidate shortlist. Their unresolved status is documented for completeness, but it does not block the generic Central Valley oak/poplar/grass candidates.
3. **West Coast shared conifer catalog — 4 references.** Three WCU oak-bark maps and one Douglas-fir trunk base-color map are referenced by `levels/west_coast_usa/art/shapes/trees/trees_conifer/main.materials.json`. The shared catalog path does not prove that the radiata pine models or the separate WCU oak models actually bind to these four maps. Do not attribute these unresolved references to radiata pine without model-level material binding evidence.

### Scope and confidence correction

The dependency inventory links references to a `main.materials.json` file, not to an individual DAE model. The current snapshot does not provide a verified DAE-material binding map for each shortlisted mesh. Therefore, the 11 unresolved references are **material-catalog-level findings**, not confirmed missing dependencies of individual candidate models.

For the Central Valley shortlist, the only potentially relevant unresolved group is the two-entry generic oak merged-foliage catalog group, and even that is not yet linked to the exact oak mesh candidates. The Italy group is out of ecological scope; the WCU conifer catalog group is not attributable to radiata pine or WCU oak meshes from the current evidence.

### Required next evidence

To close the remaining question, inspect the actual material names assigned inside the candidate DAE files (or load each candidate in the BeamNG World Editor / model viewer and capture its rendered materials). Then trace only those material names into the corresponding material catalog and confirm the referenced texture payload in the running VFS. Do not change the scanner's raw status or claim a runtime failure based on the archive index alone.

No Lua, generator, selector, spawn weight, registry taxonomy/ecology, asset, or diagnostic mix was modified.


## Follow-up: determine whether the current inventory can prove per-model material usage

Inspected the inventory and validator source to establish whether the remaining material question can be answered from existing reports.

- `beamng_vegetation_asset_scanner.py` explicitly indexes `.dae` / `.cdae` model paths and does not read model geometry. Its metadata parser reads selected text files such as material catalogs and forest definitions, but it does not extract COLLADA material bindings from DAE meshes.
- `validate_beamng_vegetation_assets.py` does read DAE XML, but `parse_dae()` is a geometry/index validator. It does not inspect COLLADA `library_materials`, `instance_material`, `bind_material`, or material target bindings. The current Phase 2 reports therefore cannot map a shortlisted DAE to a particular `main.materials.json` material entry.
- `vegetation_material_dependencies_reviewed.csv` records the source material catalog and texture references. It does not record which individual DAE model uses each material name.

### Conclusion

The unresolved 11 references cannot be responsibly assigned to individual shortlisted models from the current CSV evidence. This confirms that the remaining blocker is not another filename search: it is a missing per-model material-binding index.

### Recommended next audit (read-only)

Add a separate inventory report (do not change existing validator status semantics) that reads DAE XML from the scanned ZIP archives and extracts:

1. model path and archive;
2. COLLADA material symbol and `instance_material` target;
3. matching `library_materials` / effect identifiers where present;
4. the material catalog file and named BeamNG material entry that resolves the model's material name;
5. the texture references from that exact material entry, with exact and `.png` → `.dds` archive counterpart checks.

The report should preserve unresolved/ambiguous material bindings as such and should not treat a catalog's unused entries as dependencies of every model in its folder. CDAE remains a separate opaque-format case unless a supported decoder is available. The final confirmation still requires a runtime World Editor/model-viewer check for VFS resolution and rendered appearance.

No scanner, validator, Lua, generator, selector, spawn weight, registry taxonomy/ecology, asset, or diagnostic mix was modified in this documentation-only follow-up.


## DAE material-binding audit tool added

Added `audit_beamng_dae_material_bindings.py` as a separate read-only Phase 5 utility, without changing the existing Phase 2 validator.

### What it does

- Reads the existing `vegetation_models_reviewed.csv` inventory and processes DAE models (CDAE is explicitly skipped).
- Reads `.materials.json` / `.materials` catalogs from ZIP archives under the selected BeamNG `content` directory without extracting files.
- Extracts COLLADA `instance_geometry` / `instance_controller` material bindings, including geometry target, material symbol, material target and the referenced effect ID where present.
- Retains primitive material symbols when no visual-scene binding exists and emits an explicit row when no material binding is found.
- Matches binding identifiers against BeamNG catalog `name` / `mapTo` fields using exact case-insensitive equality; records unmatched and ambiguous cases rather than guessing.
- Writes `dae_material_binding_audit.csv` and `dae_material_binding_audit_summary.json` into a separate output directory.

### Run

```powershell
py -3 audit_beamng_dae_material_bindings.py --game-root "E:\\SteamLibrary\\steamapps\\common\\BeamNG.drive" --inventory-dir ".\\BeamNG_Vegetation_Asset_DB\\20261216_111643"
```

Smoke test only (not a complete audit):

```powershell
py -3 audit_beamng_dae_material_bindings.py --limit-models 20
```

### Important limitations

- Exact identifier matching is conservative. An unmatched row can indicate an external/global material library or BeamNG-specific mapping not represented by the extracted identifiers; it is not proof of a broken model.
- A catalog match is not proof of runtime VFS resolution, overlay precedence, material completeness or correct rendering.
- Loose files outside `content` ZIPs are not indexed. CDAE remains opaque.
- The output is an evidence index for targeted review, not a visual approval or botanical identification.


## DAE material catalog matching correction (2026-12-16)

A local full-game archive search by the user confirmed that several material identifiers reported as unmatched by the first DAE audit are present in BeamNG material catalogs:

- generibush_leaves appears in the ECA_coast_bush catalogs in Derby and East Coast USA, and in the Italy-tree catalogs in Cliff, Driver Training, Industrial, Italy and Small Island.
- leaves_thin and leaves_strong appear in shared tree catalogs across multiple levels, including Automation Test Track, East Coast USA, West Coast USA, Johnson Valley, Utah and others.
- ColorEffectR27G177B88 appears in the global art_shapes.zip race material catalog.
- oak_leaves_01 and Birch_Bark_01 also occur in level-specific oak/aspen/birch catalogs.

The first analyzer version missed these cases because it only read name / mapTo values and required exact identifier equality. Some catalogs can encode material names as JSON object keys, while COLLADA identifiers can carry terminal -material / -effect suffixes, including repeated suffixes.

### Analyzer correction

Updated the read-only audit utility to:

- recognize material-shaped JSON objects keyed by material name;
- match exact identifiers first, then conservative terminal suffix normalization while preserving original DAE identifiers;
- handle stacked suffixes such as -material-material;
- collapse repeated identical catalog definitions for ambiguity assessment while retaining their source rows; genuinely different definitions remain ambiguous;
- emit catalog_match_method (exact or suffix_normalized) so the reason for a match is visible.

The catalog search output proves that these definitions exist in the scanned game archives. It does not by itself prove which catalog BeamNG selects for a particular model, whether an override wins, or whether the material renders correctly. Runtime VFS and visual checks remain necessary. No vegetation selector, generator, Lua, spawn weights, registry, assets or diagnostic mix were changed.
