# Phase 3 — Taxonomy and native-range evidence (first batch)

Branch: `feature/earthng-1.3-radar`  
Registry baseline: `VEGETATION_ASSET_REGISTRY.json` v0.2.0  
Scope: evidence review for five high-frequency tree-name groups. This document does not approve any asset for ecological spawning or runtime use.

## Method and confidence

The asset names and paths are treated as naming evidence, not visual identification. Botanical references establish what a named taxon means and its published native range; they do not prove that a BeamNG mesh depicts that taxon. Confidence labels below describe the strength of the **name-to-taxon inference**, not visual certainty.

- **Strong name candidate**: the model name explicitly names a recognized taxon/common name with a stable taxonomic mapping.
- **Genus only**: the name identifies a genus or broad common-name group, not a species.
- **Unresolved**: naming conflict or insufficient evidence.
- Native range is recorded only at the supported taxonomic level. It is not a climate class, spawn rule, or proof of local suitability.

## Evidence table

| Registry family hint | Records | Taxonomic interpretation | Native-range evidence | Asset decision |
|---|---:|---|---|---|
| Douglas fir | 34 | Strong name candidate: *Pseudotsuga menziesii*. USDA Forest Service recognizes coast variety *var. menziesii* and Rocky Mountain variety *var. glauca*. The asset names do not distinguish these varieties. | Western North America, from British Columbia through western North America into the mountains of Mexico; coastal and interior varieties have different distributions. | Species candidate may be recorded as a name-derived candidate. Do not assign variety, climate group, or precise ecoregion. |
| Beech | 24 | Genus-level candidate: *Fagus*. Species unresolved. Kew recognizes multiple species in the genus, including European beech (*F. sylvatica*) and American beech (*F. grandifolia*). | Genus native range spans temperate Northern Hemisphere to Mexico. The European beech species alone is native to Europe. | Keep scientific species null. Do not assume *F. sylvatica* merely because the folder says beech. |
| Oak | 26 | Genus-level candidate: *Quercus* for generic oak models. Separate explicitly named Italy assets support candidates *Quercus suber* (cork oak) and *Q. ilex* (holm oak), but those are separate family hints in the registry and must not be conflated with generic Oak. | The genus has a broad native range across the temperate Northern Hemisphere to Malesia and Colombia. Cork oak is western/central Mediterranean; holm oak is southern/central Europe to the Mediterranean. | Generic oak species remains null. Explicit cork/holm oak names can be tracked separately as species candidates, still pending visual confirmation. |
| Aspen | 30 | Genus-level candidate: *Populus*; species unresolved. European aspen (*P. tremula*) and quaking aspen (*P. tremuloides*) are both plausible species behind a generic “aspen” label in different geographic contexts. | *P. tremula*: temperate Eurasia and Algeria. *P. tremuloides*: subarctic America to Mexico; USDA describes an exceptionally broad North American range. | Do not choose a species from the generic basename. Nine records in the shared library path have a birch-folder/aspen-basename conflict; preserve the conflict. |
| Juniper | 11 | Genus-level candidate: *Juniperus*. The genus includes many species and growth forms; “juniper” does not identify one species. | Kew gives a very broad genus range from subarctic/temperate Eurasia to tropical African mountains, North America to Guatemala, and the Caribbean. | Keep species null. The `ut_juniper_grove.DAE` road-sign-support path remains a possible compound/non-instance asset. |

## Record-level cautions

- Douglas fir: 34 records comprise 26 size variants, 6 group meshes and 2 chopped/unspecified assets. Group meshes must not be treated as ordinary individual-tree instances.
- Beech: 24 records comprise 6 forest variants, 15 size variants and 3 overhang/special-placement shapes.
- Generic Oak: 26 records comprise 6 forest variants, 9 size variants, 10 base/unspecified and 1 distant/LOD asset.
- Aspen: 30 records comprise 6 forest variants, 18 size variants, 4 special-placement shapes and 2 low-detail/low variants. The nine records under `trees_library/birch/` retain an explicit folder/name conflict.
- Juniper: 10 ordinary named tree candidates plus 1 likely support/compound asset.

## Source references

1. USDA Plants Database — Douglas-fir accepted name and classification: https://plants.sc.egov.usda.gov/plant-profile/psme
2. USDA Forest Service, *Silvics of North America* — Douglas-fir native range, varieties and environmental associations: https://research.fs.usda.gov/silvics/douglas-fir
3. USDA Forest Service FEIS — coast Douglas-fir distribution: https://research.fs.usda.gov/feis/species-reviews/psemenm
4. Kew Plants of the World Online — accepted genus *Fagus* and its broad native range/species list: https://powo.science.kew.org/taxon/30048723-2
5. Kew Plants of the World Online — *Fagus sylvatica* accepted species and European native range: https://powo.science.kew.org/taxon/305836-2
6. Kew Plants of the World Online — accepted genus *Quercus* and broad native range: https://powo.science.kew.org/taxon/325819-2
7. Kew Plants of the World Online — cork oak (*Quercus suber*): https://powo.science.kew.org/taxon/296785-1
8. Kew Plants of the World Online — holm oak (*Quercus ilex*): https://powo.science.kew.org/taxon/296290-1
9. Kew Plants of the World Online — European aspen (*Populus tremula*): https://powo.science.kew.org/taxon/302387-2
10. Kew Plants of the World Online — quaking aspen (*Populus tremuloides*): https://powo.science.kew.org/taxon/208337-2
11. USDA Forest Service — quaking aspen native range and habitat: https://www.srs.fs.usda.gov/pubs/misc/ag_654/volume_2/populus/tremuloides.htm
12. Kew Plants of the World Online — accepted genus *Juniperus* and native range: https://powo.science.kew.org/taxon/60436243-2

## Conclusions and next actions

1. The strongest species-level name candidate in this batch is Douglas fir = *Pseudotsuga menziesii*. Its coastal/interior variety remains unresolved.
2. Generic beech, oak, aspen and juniper records should remain at genus/common-name level; do not populate species fields with a convenient guess.
3. Cork oak and holm oak should be tracked as distinct explicit-name candidates, not folded into generic Oak.
4. Native-range evidence is ready to cite at the levels shown above, but ecological registry fields remain unpopulated until asset identity and intended use are reviewed.
5. Next, inspect the nine birch/aspen conflict records and the grouped/overhang/distant variants, then extend the evidence pass to the remaining explicitly named Mediterranean and conifer groups.

No generator, flora, biome, game asset, runtime file or existing registry field was modified.
