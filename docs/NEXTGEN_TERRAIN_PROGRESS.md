

## 2026-12-26 — Add EGFT-to-ProceduralMesh conversion adapter

Added `mod/lua/ge/extensions/e2r/far_quadtree_runtime.lua` and `earthng/test_far_quadtree_runtime.py`.

The adapter converts validated EGFT FFI arrays into the mesh record shape already consumed by `far.lua:createMesh`: per-vertex position/normal/UV arrays and zero-based corner references for each triangle. It reconstructs local region XY from the manifest tile bounds and absolute elevation from `zOrigin`, with an explicit optional sink offset. Palette and planar UV channels are selectable, and material/FFI constructors can be injected by the future runtime owner.

The adapter intentionally does not create scene objects, select materials implicitly, read ZIP members, or switch the renderer. The correct material mapping and sink policy must be established against the existing far material setup and in-game visual tests before activation. Tests cover coordinate/elevation reconstruction, UV selection, face indexing and invalid metadata rejection.

GitHub Actions run `51987321168` (Tests) and `51987321129` (NextGen Windows app) were queued at the time of this update. No test result or in-game render is claimed. Stable `development` remains unchanged.


## 2026-12-26 — Add manifest-backed fixed-LOD streaming planner

Added `mod/lua/ge/extensions/e2r/far_quadtree_stream.lua` and `earthng/test_far_quadtree_stream.py`. The module validates a region's EGFT manifest against its country-scoped tile namespace, builds a deterministic key index, maps region-local camera coordinates into the shared projected-world lattice using `gridAnchor`, and selects only the single LOD level actually exported for that region. Missing manifest entries are counted and skipped rather than requested from disk.

The module also produces bounded create/remove queue proposals, prioritizes nearer missing tiles, and excludes cached or already-pending creations. It does not mutate engine objects or cache state: callers must commit those changes only after object lifecycle operations succeed. This is a safe planning boundary, not yet the active renderer.

The integration audit also found and fixed a country namespace mismatch in the region's `farQuadtree.manifest` pointer: it now names `earthng/countries/{country}/far/v1/regions/{region}/manifest.json`, matching the actual archive members and Lua reader path. Tests cover coordinate mapping, single-level selection, namespace validation, queue budgets and pending/cache handling. GitHub Actions has been triggered by the feature-branch commits; results are not yet claimed. Stable `development` remains unchanged.
