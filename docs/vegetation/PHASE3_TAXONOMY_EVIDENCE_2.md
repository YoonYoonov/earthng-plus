# Phase 3 — Taxonomy and native-range evidence (second batch)

Branch: `feature/earthng-1.3-radar`  
Registry baseline: `VEGETATION_ASSET_REGISTRY.json` v0.2.0  
Scope: second evidence pass for explicitly named conifers, Mediterranean trees, redwood, eucalyptus and generic poplar/Italy assets. This is a research note, not ecological or visual approval.

## Method and confidence

Names and paths are evidence about asset naming only. Kew Plants of the World Online (POWO) is used for accepted names and native-range summaries; USDA Forest Service is used where it provides useful redwood context. A native range is not a climate class, planting recommendation, spawn rule, or proof that a game mesh depicts that species.

Confidence labels:
- **Strong name candidate**: common name maps closely to a recognized species name.
- **Genus only**: model name supports a genus or broad common-name group, not a species.
- **Ambiguous**: multiple taxa or non-taxonomic naming remain plausible.
- None of these labels means visually verified.

## Evidence table

| Registry hint | Records | Taxonomic interpretation | Native-range evidence | Asset decision |
|---|---:|---|---|---|
| Scots pine | 2 | Strong name candidate: *Pinus sylvestris*. | Europe to the Russian Far East and Caucasus (POWO). | Record as a name-derived species candidate; no variety or local provenance inference. |
| Maritime pine | 4 | Strong name candidate: *Pinus pinaster*. | Western and central Mediterranean (POWO). | Record as a name-derived species candidate. The suffix `_2` is a model variant, not a botanical variety. |
| Radiata pine | 4 | Strong name candidate: *Pinus radiata*. | Native to California and Mexican Pacific islands (POWO). | Record as a name-derived species candidate. Its presence in a West Coast USA level does not prove a native planting or wild stand. |
| Cypress | 2 | Genus/common-name level only: likely Cupressaceae/cypress group; *Cupressus sempervirens* is a plausible Mediterranean candidate but not proven by `cypress_tree` or `cypress_hedge_3m`. | *Cupressus sempervirens* itself is native from the eastern Mediterranean to Iran; Kew lists Italy among introduced locations. | Keep species unresolved. Do not silently equate generic cypress with Italian cypress. |
| Olive | 1 | Strong name candidate: *Olea europaea*. The model name does not distinguish wild olive from cultivated forms/cultivars. | POWO gives a broad native range from Africa and the Mediterranean to south-central China. | Species candidate only; cultivation status and ornamental/production use remain unresolved. |
| Cork oak | 4 | Strong name candidate: *Quercus suber*. | Western and central Mediterranean (POWO); Kew's profile describes Mediterranean cork-oak landscapes and seasonal conditions. | Separate species candidate. Do not infer the model's bark or leaf geometry from its name. |
| Holm oak | 6 | Strong name candidate: *Quercus ilex*. | Southern/central Europe to the Mediterranean (POWO). | Separate species candidate. City-small/tall are asset size/use variants, not taxa. |
| Redwood | 8 | Ambiguous common name. Could mean coast redwood (*Sequoia sempervirens*) or giant sequoia (*Sequoiadendron giganteum*); Kew and USDA distinguish them as separate taxa with different native ranges. | Coast redwood: southwest Oregon to western California. Giant sequoia: California's Sierra Nevada. | Keep species unresolved until mesh or source metadata distinguishes them. The West Coast USA level path is suggestive context, not proof. |
| Eucalyptus | 4 | Genus-level candidate: *Eucalyptus*. No species is named. | Kew gives the genus native range as Philippines to Australia, including Australia, New Guinea and nearby archipelagos. | Keep species null. Two records are a group mesh and distant/LOD asset, not ordinary single-tree instances. |
| Poplar | 3 | Genus-level candidate: *Populus*. | Genus range is broad and includes multiple temperate regions; this name alone does not establish a species. | Keep species null. Three large models are size variants. |
| Italy generic | 7 | Not a botanical taxon. Names are `scraggly`, `scraggly_2`, and `tall_plant`. | No defensible native range can be attached. | Leave taxonomy and ecology unknown; inspect mesh and source placement before classifying. |

## Record-level cautions

- Scots pine: 2 records, both generic base assets in Italy/Small Island paths.
- Maritime pine: 4 records, two named variants duplicated across Italy and Small Island level paths.
- Radiata pine: 4 records: one forest model, two size variants and one weathered model.
- Cypress: 2 records; one is explicitly a 3 m hedge asset, which may have a different placement role from a tree instance.
- Olive: 1 record.
- Cork oak: 4 records, two size variants represented in Automation Test Track and Italy paths.
- Holm oak: 6 records, including city-small and city-tall variants across Driver Training and Italy.
- Redwood: 8 records with broad/split/tall and numbered names; no scientific clue distinguishes coast redwood from giant sequoia.
- Eucalyptus: 4 records, including one group mesh and one distant asset.
- Poplar: 3 large variants.
- Italy generic: 7 records with non-taxonomic names. Do not use the map name as a species label.

## Source references

1. Kew POWO — Scots pine (*Pinus sylvestris*): https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:263353-1
2. Kew POWO — maritime pine (*Pinus pinaster*): https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:263216-1
3. Kew POWO — radiata pine (*Pinus radiata*): https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:30020085-2
4. Kew POWO — Italian cypress (*Cupressus sempervirens*), as a possible but unconfirmed candidate: https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:261974-1
5. Kew POWO — olive (*Olea europaea*): https://powo.science.kew.org/taxon/610675-1
6. Kew POWO — cork oak (*Quercus suber*): https://powo.science.kew.org/taxon/296785-1
7. Kew POWO — holm oak (*Quercus ilex*): https://powo.science.kew.org/taxon/296290-1
8. Kew POWO — coast redwood (*Sequoia sempervirens*): https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:263741-1
9. USDA Forest Service, *Silvics of North America* — coast redwood native range and distinction from giant sequoia: https://research.fs.usda.gov/silvics/redwood
10. Kew POWO — giant sequoia (*Sequoiadendron giganteum*): https://powo.science.kew.org/taxon/234727-2
11. Kew POWO — accepted genus *Eucalyptus* and native range: https://powo.science.kew.org/taxon/27534-1
12. Kew POWO — accepted genus *Pinus* (context for broad genus distribution): https://powo.science.kew.org/taxon/urn:lsid:ipni.org:names:328247-2

## Conclusions and next actions

1. Scots pine, maritime pine, radiata pine, olive, cork oak and holm oak have defensible species-level **name candidates**. They are not visually verified.
2. Cypress remains unresolved at species level. *Cupressus sempervirens* is plausible in a Mediterranean-themed asset set but must not be assigned automatically.
3. Redwood remains unresolved between coast redwood and giant sequoia; level location and generic basename are insufficient.
4. Eucalyptus and poplar remain genus-only. Italy generic assets remain unclassified.
5. The next useful pass is to audit the remaining broadleaf/morphotype groups and then consolidate all taxonomy evidence into a single candidate table with explicit unresolved states.

No registry field, generator, flora, biome, game asset, runtime file or existing working mix was modified.
