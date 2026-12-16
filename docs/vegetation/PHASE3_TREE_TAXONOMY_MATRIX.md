# Phase 3 — Consolidated tree taxonomy candidate matrix

Branch: feature/earthng-1.3-radar
Registry: VEGETATION_ASSET_REGISTRY.json v0.2.0
Source reviews: PHASE3_TREE_FAMILY_AUDIT.md and PHASE3_TAXONOMY_EVIDENCE.md (batches 1–3).

## Purpose

This matrix consolidates all 189 tree-role registry records into name-derived taxonomic candidates and unresolved identity groups. It is an evidence index, not visual identification, ecological approval, or approval for procedural spawning.

Confidence describes only the inference from asset name/path:
- Species candidate: common/model name maps to a likely accepted species, but mesh identity is not visually confirmed.
- Genus candidate: only genus-level inference is defensible.
- Ambiguous: multiple taxa or interpretations remain plausible.
- Morphotype only: descriptive/biome-style name without defensible taxonomy.
- Unresolved/support: identity or instance role is unclear.

Native range is not a climate model, local suitability decision, ornamental-use classification, or spawn instruction.

## Consolidated matrix

| Registry family hint | Records | Taxonomic candidate | Evidence status | Native-range note | Required next review |
|---|---:|---|---|---|---|
| Douglas fir | 34 | Pseudotsuga menziesii | Species candidate | Western North America; coastal and interior varieties differ. | Do not choose variety without asset/source evidence. Separate group meshes and chopped forms from individual trees. |
| Beech | 24 | Fagus spp. | Genus candidate | Temperate Northern Hemisphere; individual species have narrower ranges. | Determine European vs American beech only with visual/source evidence. |
| Oak | 26 | Quercus spp. | Genus candidate | Broad Northern Hemisphere range extending into Malesia and Colombia. | Keep generic oak separate from cork oak and holm oak. |
| Aspen | 30 | Populus spp. | Genus candidate; identity conflict on 9 shared-library paths | Eurasian and North American aspen species have different ranges. | Resolve birch-folder/aspen-basename conflict; do not choose P. tremula or P. tremuloides by guess. |
| Juniper | 11 | Juniperus spp. | Genus candidate | Very broad range across Northern Hemisphere and tropical African mountains. | Confirm whether 10 named assets are single-tree meshes; review road-sign grove support mesh separately. |
| Scots pine | 2 | Pinus sylvestris | Species candidate | Europe to Russian Far East and Caucasus. | Verify model identity; no variety/provenance inference. |
| Maritime pine | 4 | Pinus pinaster | Species candidate | Western and central Mediterranean. | Suffix _2 is a model variant, not a botanical variety. |
| Radiata pine | 4 | Pinus radiata | Species candidate | Native to California and Mexican Pacific islands. | Verify identity and distinguish planted/ornamental use from native vegetation. |
| Cypress | 2 | Cupressus sp.; possible C. sempervirens | Ambiguous | Italian cypress candidate is eastern Mediterranean to Iran; generic “cypress” is insufficient. | Confirm species and distinguish hedge asset from tree instance. |
| Olive | 1 | Olea europaea | Species candidate | Mediterranean and broader Africa-to-Asia range in POWO. | Cultivated/wild/ornamental status unresolved. |
| Cork oak | 4 | Quercus suber | Species candidate | Western and central Mediterranean. | Keep separate from generic oak; verify mesh identity. |
| Holm oak | 6 | Quercus ilex | Species candidate | Southern/central Europe to Mediterranean. | City-small/tall are asset variants, not taxa; verify mesh identity. |
| Redwood | 8 | Sequoia sempervirens or Sequoiadendron giganteum | Ambiguous | Coast redwood: southwest Oregon to western California; giant sequoia: Sierra Nevada, California. | Visual/source review required to distinguish the two. |
| Eucalyptus | 4 | Eucalyptus spp. | Genus candidate | Genus native range includes Australia, New Guinea and nearby archipelagos. | Species unknown; group and distant/LOD meshes are not ordinary individual instances. |
| Poplar | 3 | Populus spp. | Genus candidate | Broad genus distribution; species unknown. | Keep species null; inspect intended use. |
| Italy generic | 7 | None | Morphotype/name only | No range can be assigned. | scraggly and tall_plant require mesh/source inspection. |
| Tropical broadleaf morphotype | 16 | None | Morphotype only | “Tropical” is not a taxon or a single native range. | Retain morphotype hint only; no species or biome assignment. |
| Spanish bayonet | 2 | Yucca aloifolia | Species candidate from common name | Southeastern Texas/USA, Bermuda, Central and southern Mexico; seasonally dry tropical biome per POWO. | Visual/source confirmation required; common names can be inconsistent. |
| Tropical thin-wall mix | 1 | None | Unresolved/support mesh | Not applicable. | Inspect spawn path; do not treat as a normal individual tree. |

Record count check: 189 records across the groups above. This is a count of registry records, not 189 unique species or necessarily 189 unique model geometries.

## Summary by evidence status

| Evidence status | Family groups | Records |
|---|---|---:|
| Species candidate | Douglas fir, Scots pine, maritime pine, radiata pine, olive, cork oak, holm oak, Spanish bayonet | 59 |
| Genus candidate | Beech, generic oak, aspen, juniper, eucalyptus, poplar | 105 |
| Ambiguous | Cypress, redwood | 10 |
| Morphotype only | Italy generic, tropical broadleaf morphotype | 23 |
| Unresolved/support | Tropical thin-wall mix | 1 |

These are mutually exclusive family-group buckets. They classify naming evidence only, not approval.

## Cross-cutting cautions

1. No ecological approval: no record is approved for a biome, climate zone, habitat community, or spawn probability based solely on taxonomy research.
2. No visual verification: mesh silhouettes, leaves, bark, fruit, seasonal appearance and scale have not been inspected.
3. No automatic native-vs-ornamental inference: a taxon can be native in one region and planted elsewhere. Asset presence in a level folder is not proof of local native status.
4. No species inflation: genus-only groups remain genus-only. Generic oak is not automatically cork oak or holm oak; generic aspen is not automatically European or quaking aspen.
5. No instance-role inflation: group meshes, forest variants, LOD/distant models, chopped trees, overhangs, wall forms and support assets must not enter ordinary single-tree spawn pools without confirming their intended placement path.
6. Duplicate semantics: registry content fingerprints identify byte-identical assets. They do not prove that different files are different species or visibly different trees.

## Recommended next work

1. Review the nine birch-folder/aspen-basename conflicts and the two redwood alternatives using mesh previews or trusted source metadata.
2. Review ambiguous cypress and generic Italy assets.
3. Separate tree-role records into instance candidates versus group/LOD/special-placement/support roles.
4. Once identity is better supported, create region-aware ecological community candidates using authoritative flora and ecoregion sources. Keep native-range evidence separate from climate tolerances and game spawn policy.
5. Prepare a Phase 3 completion report and Phase 4 geographic/spawn audit proposal. Do not edit generator/flora/biome runtime files without separate explicit approval.

## Botanical source index

- Douglas-fir: USDA Forest Service, Silvics of North America — https://research.fs.usda.gov/silvics/douglas-fir
- Beech genus: Kew POWO — https://powo.science.kew.org/taxon/30048723-2
- Oak genus: Kew POWO — https://powo.science.kew.org/taxon/325819-2
- Cork oak: Kew POWO — https://powo.science.kew.org/taxon/296785-1
- Holm oak: Kew POWO — https://powo.science.kew.org/taxon/296290-1
- European aspen: Kew POWO — https://powo.science.kew.org/taxon/302387-2
- Quaking aspen: Kew POWO — https://powo.science.kew.org/taxon/208337-2
- Juniper genus: Kew POWO — https://powo.science.kew.org/taxon/60436243-2
- Scots pine: Kew POWO — https://powo.science.kew.org/taxon/263353-1
- Maritime pine: Kew POWO — https://powo.science.kew.org/taxon/263216-1
- Radiata pine: Kew POWO — https://powo.science.kew.org/taxon/30020085-2
- Italian cypress, possible only: Kew POWO — https://powo.science.kew.org/taxon/261974-1
- Olive: Kew POWO — https://powo.science.kew.org/taxon/610675-1
- Coast redwood: USDA Forest Service — https://research.fs.usda.gov/silvics/redwood
- Giant sequoia: Kew POWO — https://powo.science.kew.org/taxon/234727-2
- Eucalyptus genus: Kew POWO — https://powo.science.kew.org/taxon/27534-1
- Spanish bayonet / Yucca aloifolia: Kew POWO — https://powo.science.kew.org/taxon/325009-2; UF/IFAS — https://ask.ifas.ufl.edu/publication/fp614

## Scope confirmation

This document consolidates existing research notes only. It does not change VEGETATION_ASSET_REGISTRY.json, any registry review state, generator.lua, flora.lua, biome.lua, game archives, models, or runtime behavior.
