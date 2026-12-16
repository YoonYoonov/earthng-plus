# Vegetation asset validator (Phase 2)

The validator is a read-only technical pass over the Phase 1 inventory. It reads ZIP members directly and does not extract, modify, or repack game archives. It enumerates every ZIP under `<game-root>/content` so shape-file references can be checked beyond the vegetation-only candidate shortlist; non-candidate archives are indexed for DAE/CDAE paths without parsing every model.

## Requirements

- Python 3.10 or newer
- No third-party Python packages

## Run

From the repository root on Windows:

```powershell
py -3 -m unittest discover -s earthng -p "test_vegetation_validator.py"
py -3 validate_beamng_vegetation_assets.py
```

If BeamNG.drive is installed somewhere other than the script's default path:

```powershell
py -3 validate_beamng_vegetation_assets.py --game-root "D:\\SteamLibrary\\steamapps\\common\\BeamNG.drive"
```

The script automatically selects the newest inventory folder containing `vegetation_models_reviewed.csv`. To pin a specific inventory:

```powershell
py -3 validate_beamng_vegetation_assets.py --inventory-dir ".\\BeamNG_Vegetation_Asset_DB\\20261216_111643"
```

By default, the worker count is the number of logical CPUs detected. To cap CPU and memory use, pass `--workers N`. For a small smoke test, `--limit-archives N` processes only the first N available archives; do not treat that run as a complete audit.

## Outputs

Reports are written to `<inventory-dir>/phase2_validation/`:

- `validation_summary.json`: counts, runtime, worker count and limitations.
- `models_validation.csv`: DAE XML structure, mesh/index bounds, non-finite position values, degenerate triangles and small-polygon self-intersections.
- `forest_definitions_validation.csv`: per-file placement totals, invalid-line counts and unresolved type/shape counts.
- `forest_type_references_validation.csv`: unique forest `type` references, instance counts, matching managed-item definition and resolved shape path. When no `internalName` matches, it also reports JSON-key/`name` candidates as diagnostics only; these candidates do not resolve the forest type.
- `managed_item_definitions_validation.csv`: parsed JSON key, `name`, `internalName` and `shapeFile` records from `managedItemData.json`, plus legacy `managedItemData.cs` datablocks when the JSON file is absent for that level.
- `forest_placement_errors.csv`: exact line numbers and reasons for malformed placement records.
- `materials_validation.csv` and `dependencies_validation.csv`: text reference extraction and same-archive resolution evidence.
- `textures_validation.csv`: basic file/header validation and dimensions where supported.
- `validation_errors.csv`: unreadable archives and source errors.
- `validation_cache.json`: per-archive results keyed by archive size, modification time and validator version. The version is incremented when validation semantics change, forcing affected archives to be rescanned. Re-running against unchanged ZIPs reuses results. Delete this file to force a full recheck.

## Interpretation and limitations

- `verified` means the implemented static checks passed. It does not mean BeamNG rendered the asset correctly.
- DAE is parsed as Collada XML. The checks cover geometry presence, position/index bounds, finite positions, triangle degeneracy and a bounded self-intersection check for small polygons. Individual degenerate triangles are also listed in `model_geometry_warnings.csv` with geometry/primitive/triangle indices, vertex indices and coordinates, cross-product magnitude, maximum edge length, relative area ratio, and a conservative classification. The existing absolute threshold and status semantics are unchanged; the relative ratio is diagnostic only. This is not a full Collada conformance validator.
- CDAE is a compiled format. Unless the payload is directly XML or gzip/zlib-compressed XML, it is deliberately reported as opaque rather than guessed at.
- `.forest4.json` files are parsed as line-delimited JSON, one object per non-empty line. Each placement is checked for a non-empty `type`, a three-number finite `pos`, a nine-number finite `rotationMatrix` and a positive finite `scale`.
- The validator discovers `managedItemData.json` files in scanned archives, matches placement `type` values to `internalName` within the same level namespace (case-insensitively), then checks whether the normalized `shapeFile` path exists in any scanned DAE/CDAE archive entry across all ZIPs under the game's `content` directory. Standard `ForestItemData` and `TSForestItemData` class names are accepted; case-only variants such as `forestItemData` are retained as parsed definitions with a class-case warning rather than incorrectly rejected. If the stored path is relative rather than VFS-rooted, it also tests the path relative to that level's root. If a level has no `managedItemData.json`, the validator parses legacy `ForestItemData` datablocks from `managedItemData.cs`, matching BeamNG's documented fallback behavior.
- JSON top-level keys and the optional `name` property are retained for diagnosis, but are **not** accepted as substitutes for `internalName`. If a forest `type` matches only a JSON key or `name`, it remains `unresolved_type`; the report records the candidate definition, its actual `internalName`, and whether its shape path exists. This follows BeamNG's documented contract that forest placement `type` must match a managed item's `internalName`.
- This is static archive-level resolution, not a complete BeamNG VFS simulation: archive priority/overlays, external mods outside the scanned `content` directory, and `.link` target semantics are not fully emulated. Legacy `managedItemData.cs` fallback is parsed for `ForestItemData` datablocks, but the TorqueScript parser is intentionally limited to the common datablock/property syntax.
- Material references are compared against entries in the same archive only.
- Texture checks validate supported headers/dimensions, not full pixel decoding, color-space semantics, mip chains or renderer compatibility.
- The script does not validate pivots, LOD transitions, normals/tangents quality, in-game appearance, runtime spawn compatibility or performance.
- Static self-intersection checks are limited to small polygons and use a projected 2D test; treat findings as review candidates.
- The cache fingerprint uses ZIP size, modification time and validator version. If an archive is replaced while preserving both file metadata values, remove the cache and run a forced recheck.

No generator Lua, biome rules, spawn logic, runtime behavior or game archives are changed by this tool.
