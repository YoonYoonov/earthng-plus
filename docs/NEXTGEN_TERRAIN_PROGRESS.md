

## 2026-12-26 — Add EGFT-to-ProceduralMesh conversion adapter

Added `mod/lua/ge/extensions/e2r/far_quadtree_runtime.lua` and `earthng/test_far_quadtree_runtime.py`.

The adapter converts validated EGFT FFI arrays into the mesh record shape already consumed by `far.lua:createMesh`: per-vertex position/normal/UV arrays and zero-based corner references for each triangle. It reconstructs local region XY from the manifest tile bounds and absolute elevation from `zOrigin`, with an explicit optional sink offset. Palette and planar UV channels are selectable, and material/FFI constructors can be injected by the future runtime owner.

The adapter intentionally does not create scene objects, select materials implicitly, read ZIP members, or switch the renderer. The correct material mapping and sink policy must be established against the existing far material setup and in-game visual tests before activation. Tests cover coordinate/elevation reconstruction, UV selection, face indexing and invalid metadata rejection.

GitHub Actions run `51987321168` (Tests) and `51987321129` (NextGen Windows app) were queued at the time of this update. No test result or in-game render is claimed. Stable `development` remains unchanged.
