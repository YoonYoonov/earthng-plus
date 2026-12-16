# Phase 3 — Taxonomy and native-range evidence (third batch)

Branch: `feature/earthng-1.3-radar`  
Registry baseline: `VEGETATION_ASSET_REGISTRY.json` v0.2.0  
Scope: tropical broadleaf morphotypes, Spanish-bayonet assets and remaining ambiguous tree meshes. This report does not authorize ecological placement or generator integration.

## Method and confidence

The registry paths and filenames are naming evidence only. No mesh has been visually identified in this pass. Botanical sources establish accepted taxa and native ranges, but do not establish that the game asset depicts a given species.

- **Strong name candidate** means the asset basename uses a common name mapped to a likely taxon by a botanical reference. It is not visual confirmation.
- **Morphotype only** means the asset name or folder indicates a broad growth/biome appearance but does not support a taxon.
- **Unresolved** means the asset may be a compound/special-placement mesh or its identity is too vague.

## Evidence table

| Registry hint / path | Records | Taxonomic interpretation | Native-range evidence | Asset decision |
|---|---:|---|---|---|
| Tropical broadleaf morphotype | 16 | No defensible genus or species. Names are `tro_tree_1`, `tro_tree_2`, and `tropical_plant_01/02/03`. Folder `tropical_wide_leaves` describes a visual/asset grouping, not a botanical taxon. | No native range can be assigned without identification. “Tropical” spans many unrelated plant lineages and continents. | Keep taxonomy and native range null. Retain morphotype hint only. |
| Spanish bayonet | 2 | Strong common-name candidate: *Yucca aloifolia*. UF/IFAS explicitly maps Spanish bayonet to *Y. aloifolia*. However, common names can be used inconsistently and the meshes have not been visually inspected. | Kew POWO gives native range as southeastern Texas to southeastern USA, Bermuda, Central and southern Mexico; the species grows primarily in seasonally dry tropical biome. | Add *Yucca aloifolia* as a name-derived candidate only. Do not mark as verified species or infer a tropical rainforest placement. |
| `tro_mix_thin_wall.dae` | 1 | No taxonomic identity. The name and current variant classification indicate a thin-wall mix/special-placement shape. | Not applicable. | Treat as structural/special-placement candidate, not an ordinary tree instance, until its spawn use is confirmed. |

## Record-level cautions

- The 16 tropical records comprise six `tro_tree_2`/ `tro_tree_1` named size/base variants and ten `tropical_wide_leaves` models. The names do not identify species.
- `spanishbayonet1.dae` and `spanishbayonet2.dae` are both in the West Coast USA tree folder. That location is context only; it does not prove a native stand, cultivar, or exact species.
- `tro_mix_thin_wall.dae` should not enter a normal individual-tree spawn pool based on its current evidence.

## Source references

1. Kew Plants of the World Online — accepted genus *Yucca*, its native range and accepted species list: https://powo.science.kew.org/taxon/30003895-2
2. Kew Plants of the World Online — *Yucca aloifolia*, accepted name, native range and biome summary: https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:325009-2
3. University of Florida IFAS Extension — *Yucca aloifolia*, common name “Spanish bayonet”, native origin and horticultural description: https://ask.ifas.ufl.edu/publication/fp614
4. Kew Plants of the World Online — *Yucca gloriosa*, illustrating that other accepted *Yucca* species exist and common-name resolution must be treated cautiously: https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:325010-2

## Conclusions and next actions

1. Tropical broadleaf records remain morphotypes only. Assigning a species or continent-wide native range would be fabricated precision.
2. Spanish bayonet files have a plausible *Yucca aloifolia* name candidate supported by UF/IFAS, but need visual or source-metadata confirmation before a taxonomic assignment is promoted.
3. The thin-wall tropical mix remains excluded from ordinary tree-instance assumptions pending spawn-path inspection.
4. The tree-family taxonomy pass now has explicit evidence notes for the major named groups and the main unresolved morphotypes. The next step is consolidation: produce a single cross-family candidate matrix, list all unresolved/conflicting records, and keep native-range facts separate from ecological suitability and spawn approval.

No registry field, generator, flora, biome, game asset, runtime file or existing working mix was modified.
