# EarthNG+ vegetation inventory — Phase 1 audit

Date: 2026-12-16  
Branch: `feature/earthng-1.3-radar`  
Starting HEAD for this audit: `df7760968216f5d2dd21bd70c75fdc81bf820c98`

## Scope and safeguards

This checkpoint refines the existing archive inventory only. It does not change generator Lua, biome rules, spawn logic, runtime behavior, the active three-species diagnostic, or game archives. Source files and models inside the BeamNG archives were not extracted by the inventory scanner, so this is a file/path/reference audit, not a geometry or in-game validation.

## Model candidate cleanup

The first-pass model file contained 974 DAE paths: 78 already excluded as non-vegetation props, 59 technical blocker/filler helpers, 31 grouped vegetation meshes, and 806 provisional plant candidates.

A second pass found 137 false positives among those 806:
- 61 rock/landform models under rock paths whose parent folder includes `desert_moss`; the path heuristic mistook the word “moss” for vegetation.
- 5 planter/batching-plant props whose names contain the substring “plant”.

The refined inventory therefore retains **740 plant-model paths** and separates **492 CRC32+uncompressed-size content fingerprints**. There are 161 repeated fingerprint groups and 248 extra paths beyond one representative per fingerprint. Same fingerprint means same indexed CRC32 and uncompressed size; it is a strong duplicate candidate, not a mathematical proof against CRC collision. CRC32 values found with different uncompressed sizes: 0.

Retained model roles by path/name heuristic:
- shrub_or_bush: 202
- deadwood_or_dead_tree: 80
- tree_candidate: 322
- groundcover: 67
- vine: 52
- specialized_plant: 17

Every retained DAE has a same-archive CDAE pair in the inventory (740/740). 539 also have an exact same-archive `.dae.asset.json` sidecar. A sidecar's presence does not mean its contents were inspected.

580 retained model paths are referenced exactly by scanned metadata entries, with 1333 reference rows from 41 distinct source files. Sources include level managed-item data and level item metadata. 160 candidate paths do not appear in the scanned metadata-reference table; that is not proof they are unused because not every forest-definition format was parsed.

Filename families: 292 distinct retained basenames; 156 basenames appear at multiple paths, and 130 of those families contain more than one CRC32+size fingerprint. Different fingerprints are retained as variants, not collapsed.

## Forest placement definitions

The inventory contains 1283 vegetation-path-hit `.forest4.json` definition candidates. Name/path heuristics classify them as:
- plant_name: 570
- obvious_nonplant_name: 644
- ambiguous: 69

There are 533 same-archive basename matches to retained model paths and 537 matches somewhere in the retained model inventory. These are name correlations only. The `.forest4.json` contents were not parsed, and those files do not appear as sources in the scanner's metadata-reference table. Do not treat name matches as proof of the actual mesh referenced by a forest definition.

## Materials and texture references

There are 103 candidate material files:
- wood_or_deadwood: 11
- vegetation_directory: 83
- ambiguous: 1
- nonvegetation_or_decor: 8

Those materials produce 2425 dependency-reference rows. The scanner statuses are:
- UNRESOLVED: 2380
- BASENAME_CANDIDATE: 35
- EXACT_SAME_ARCHIVE: 10

The additional audit finds 136 rows where a sibling `.link` file exists. The link file's target content was not available from the index. Therefore unresolved references are **unresolved by the current scanner**, not confirmed missing textures. Exact path matches, basename-only matches and link-sibling hints are kept distinct in the dependency CSV.

There are 2925 candidate texture files and 2324 CRC32+size fingerprints, with 450 repeated fingerprint groups. Texture path/name categories:
- wood_or_deadwood: 251
- particles_or_effects: 194
- winter_decor: 18
- moss_or_surface: 46
- groundcover: 549
- woody_vegetation: 1734
- ambiguous_or_false_positive: 133

The texture list is also broad: particle effects, winter decoration and surface/wood textures are separated rather than automatically treated as vegetation foliage maps.

## Output files

- `vegetation_models_reviewed.csv`: all 974 DAE rows, refined classes, model role, duplicate count, CDAE/sidecar/forest-name checks and exact metadata-reference evidence.
- `vegetation_models_unique.csv`: one representative per retained CRC32+size fingerprint, with every source archive/path preserved.
- `vegetation_forest_definitions_reviewed.csv`: forest-definition candidates, name heuristic and model-basename correlations.
- `vegetation_materials_reviewed.csv`: material candidates, classification and dependency-resolution counts.
- `vegetation_textures_reviewed.csv`: texture candidates, broad role classification and duplicate fingerprint counts.
- `vegetation_material_dependencies_reviewed.csv`: row-level material texture references, scanner resolution and `.link` sibling evidence.

## What remains unverified

1. DAE/CDAE geometry, mesh bounds, pivot, scale, LOD transitions and actual visual appearance.
2. The contents of `.dae.asset.json`, `.forest4.json` and `.link` files.
3. The actual texture targets reached through VFS links and whether all materials render correctly.
4. Runtime spawn compatibility, performance and in-game appearance.

These are Phase 2 technical-validation tasks. No species or ecological suitability should be inferred solely from a filename. Do not modify the generator until Phases 2–6 are completed and the user separately approves implementation.
