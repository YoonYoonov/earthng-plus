# EarthNG vegetation asset registry

- Registry schema: `1.0.0`
- Initial registry dataset: `0.1.0`
- Source branch: `feature/earthng-1.3-radar`
- Source commit: `553a472a2726ed7de897f8a46bae809768b829c5`

## Purpose and status semantics

This registry is the structured Phase 3 catalogue for BeamNG vegetation assets. It currently contains one record per CRC32 + uncompressed-size DAE content fingerprint. It is an evidence-backed inventory baseline, **not an approved ecological or visual asset list**.

- `technical_candidate`: static validator reported the model as verified. This is not in-game approval.
- `technical_warning`: static validator reported geometry warnings. Review evidence before use; do not auto-reject.
- `unreviewed`: ecological and visual classifications have not yet been assessed.
- `not_in_game_verified`: no runtime approval is claimed.

## Record fields

| Field | Meaning |
|---|---|
| `asset_id` | Stable ID derived from CRC32 and uncompressed byte size. |
| `model_path`, `source_archive` | Canonical VFS path and archive provenance. |
| `content_fingerprint` | CRC32 + uncompressed size; identifies byte-identical content for this inventory. |
| `duplicate_paths` | All indexed paths sharing the fingerprint. These are copies, not separate species. |
| `role` | Normalized role from the refined inventory heuristic. |
| `inventory_role_heuristic`, `variant_hint`, `family_hint` | Original heuristic/grouping evidence, not confirmed taxonomy. |
| `taxonomy` | Species/common-name fields. Null until supported by visual or authoritative evidence. |
| `ecology` | Native range, ecoregions, climate, habitat, moisture/elevation and evidence sources. Unknown values stay null/empty. |
| `intended_use` | Wild/agricultural/roadside/decorative role, canopy role and size class. Unreviewed values stay null. |
| `technical` | Phase 2 static validation, geometry counters, CDAE-pair and sidecar evidence. CDAE presence does not prove LOD correctness. |
| `references` | Metadata and forest-name reference counts from Phase 1. |
| `review` | Independent technical, ecological and visual review states. |

## Normalized role values

`tree`, `shrub`, `groundcover`, `vine`, `deadwood`, `specialized_plant`, `unclassified`.

## Required review workflow

1. Verify the model is genuinely vegetation and identify its visible form.
2. Separate species identification from visual-family identification; do not promote a filename hint into taxonomy.
3. Review DAE geometry warnings and dependencies. A scanner's unresolved-by-index result is not proof of a missing runtime dependency.
4. Check materials, textures, orientation, pivot, scale, ground contact, LOD/imposter and performance in BeamNG before runtime approval.
5. Assign geographic/ecological metadata only with a cited source and confidence level. Distinguish native/wild use from planted ornamental use.
6. Update `review.registry_status` only when the corresponding evidence exists. Do not label an asset `APPROVED` based on Phase 2 static validation alone.

## Validation rules for future tooling

- `asset_id` must be unique.
- `model_path` must be non-empty and unique per registry record.
- `content_fingerprint.crc32` and `size_bytes` are required.
- `duplicate_path_count` must equal the number of entries in `duplicate_paths`.
- Role must be one of the normalized values above.
- Unknown ecological/taxonomic fields must remain null or empty, never guessed.
- A `technical_warning` must not silently become rejected; retain warning counters and evidence.
- `runtime_status` must remain `not_in_game_verified` until a reproducible in-game check is documented.

## Known limitations

- The Phase 2 archive index reused cached results for all 176 archives; no archive was rechecked in that run.
- Static DAE checks do not prove material rendering, VFS overlay behavior, pivot/scale, LOD, collision, performance or in-game spawn compatibility.
- The 15 model warning rows include non-vegetation support candidates; warnings must be joined to the exact model path before interpretation.
- Material dependency resolution is incomplete because full BeamNG VFS overlays and `.link` semantics are not emulated.
- CRC32 + size is a practical deduplication fingerprint, not a cryptographic identity guarantee.

## Tree-family review extension (registry 0.2.0)

Tree-role records may include a `tree_review` object:

- `visual_family_hint`: conservative common-name or morphotype hint derived from path/basename; not a confirmed species.
- `source_of_hint`: evidence origin, currently `model_path_and_filename`.
- `identity_status`: review flag such as `FAMILY_HINT_ONLY`, `IDENTITY_CONFLICT`, `GENERIC_OR_AMBIGUOUS`, `TROPICAL_MORPHOTYPE`, `STRUCTURAL_OR_DISTANCE_VARIANT`, or `POSSIBLE_NON_INSTANCE`.
- `identity_note`: reason for the flag and outstanding ambiguity.
- `taxonomic_assignment`: remains null until supported by visual inspection and authoritative botanical evidence.

These fields deliberately separate a useful search/grouping label from an ecological or taxonomic conclusion.
