<a href=" target semantics still need a format-aware pass.
- Texture checks validate supported headers/dimensions, not full pixel decoding, color-space semantics, mip chains or renderer compatibility.
- The script does not validate pivots, scale, LOD transitions, normals/tangents quality, in-game appearance, runtime spawn compatibility or performance.
- Static self-intersection checks are limited to small polygons and use a projected 2D test; treat findings as review candidates.
- The cache fingerprint uses ZIP size and modification time. If an archive is replaced while preserving both values, remove the cache and run a forced recheck.

No generator Lua, biome rules, spawn logic, runtime behavior or game archives are changed by this tool.
"># Vegetation asset validator (Phase 2)

The validator is a read-only technical pass over the Phase 1 inventory. It reads ZIP members directly and does not extract, modify, or repack game archives.

## Requirements

- Python 3.10 or newer
- No third-party Python packages

## Run

From the repository root on Windows:

```powershell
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
- `forest_definitions_validation.csv`: JSON parsing and model references found in the selected forest definitions.
- `materials_validation.csv` and `dependencies_validation.csv`: text reference extraction and same-archive resolution evidence.
- `textures_validation.csv`: basic file/header validation and dimensions where supported.
- `validation_errors.csv`: unreadable archives and source errors.
- `validation_cache.json`: per-archive results keyed by archive size and modification time. Re-running against unchanged ZIPs reuses results. Delete this file to force a full recheck.

## Interpretation and limitations

- `verified` means the implemented static checks passed. It does not mean BeamNG rendered the asset correctly.
- DAE is parsed as Collada XML. The checks cover geometry presence, position/index bounds, finite positions, triangle degeneracy and a bounded self-intersection check for small polygons. This is not a full Collada conformance validator.
- CDAE is a compiled format. Unless the payload is directly XML or gzip/zlib-compressed XML, it is deliberately reported as opaque rather than guessed at.
- Forest definitions are parsed as JSON and references are extracted from string values. Format-specific placement semantics, transforms and spawn behavior are not inferred.
- Material references are compared against entries in the same archive only. BeamNG VFS resolution, cross-archive dependencies and </a>