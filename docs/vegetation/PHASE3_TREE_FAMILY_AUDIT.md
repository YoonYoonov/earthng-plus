# Phase 3 — Tree asset family audit (initial pass)

Registry version: 0.2.0  
Branch: `feature/earthng-1.3-radar`  
Registry commit after this update: `e38f70588806ec3a46aa2b6a0fb990d93b27f4a3`

## Scope

Reviewed all 189 registry records with normalized role `tree`. This pass uses only indexed VFS paths, filenames, inventory role/variant hints, metadata-reference counts and Phase 2 static-validation results. No DAE visual inspection or in-game review was available. Consequently, family labels below are **path-derived visual-family hints**, not confirmed botanical identities.

## Family-hint counts

- Douglas fir: 34
- Aspen: 30
- Oak: 26
- Beech: 24
- Tropical broadleaf morphotype: 16
- Juniper: 11
- Redwood: 8
- italy: 7
- Holm oak: 6
- Cork oak: 4
- Maritime pine: 4
- Radiata pine: 4
- Eucalyptus: 4
- Poplar: 3
- unknown: 3
- Cypress: 2
- Scots pine: 2
- Olive: 1

## Review flags

- `FAMILY_HINT_ONLY`: 123
- `GENERIC_OR_AMBIGUOUS`: 24
- `STRUCTURAL_OR_DISTANCE_VARIANT`: 16
- `TROPICAL_MORPHOTYPE`: 16
- `IDENTITY_CONFLICT`: 9
- `POSSIBLE_NON_INSTANCE`: 1

## Confirmed data-quality cautions

1. Shared library folder `.../trees_library/birch/` contains model basenames `tree_aspen_*`. Both labels are preserved as conflicting evidence; no Birch/Populus taxonomy is assigned.
2. Italy assets include clear filename hints such as cork oak, holm oak, maritime pine, Scots pine, cypress and olive, but also generic names such as `scraggly` and `tall_plant`. The latter remain ambiguous.
3. Redwood, radiata pine, Douglas fir, beech, oak, poplar, eucalyptus and juniper names are retained as common-name hints only. Scientific species are not inferred.
4. Group meshes, distant variants, wall/overhang shapes and other special-placement forms are flagged separately from ordinary single-tree candidates.
5. The `ut_roadsigns/ut_juniper_grove.DAE` record is a likely support/compound asset rather than an ordinary tree instance and needs usage inspection.
6. Tropical generic assets are recorded as morphotypes, not assigned invented species names.
7. Some records are likely separate model variants or map-specific copies. The registry deduplicates identical content, not semantically similar models.

## What this pass does not establish

- It does not confirm that a mesh visually depicts the named species.
- It does not establish native range, climate tolerance, habitat or ecological suitability.
- It does not confirm whether a model is an individual tree, a grouped mesh, an imposter, or a special forest-placement shape beyond filename/path clues.
- Phase 2 static verification does not establish materials, LOD transitions, pivot, scale, rendering or performance in BeamNG.

## Next review sequence

1. Resolve the birch/aspen naming conflict and the generic Italy assets using DAE thumbnails or in-game screenshots.
2. Separate ordinary canopy trees from group meshes, distance variants, wall/overhang forms and map-specific support assets.
3. Build an evidence-backed taxon table for unambiguous common-name groups, using authoritative botanical references for scientific names and native ranges.
4. Only then populate ecological fields and confidence/source records. Leave unresolved identities unknown.

No generator, flora, biome, game asset or runtime files were modified.
