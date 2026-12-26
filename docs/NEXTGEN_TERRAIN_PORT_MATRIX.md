

## 13. EGFT mesh conversion boundary

Added `mod/lua/ge/extensions/e2r/far_quadtree_runtime.lua`. Its `toMesh(tile, record, opts)` function converts the decoded EGFT arrays into the existing `far.lua:createMesh` input contract, reconstructing projected local XY from manifest bounds and absolute Z from the stored `zOrigin`. It supports explicit palette/planar UV selection and injected point/corner/UV constructors so the eventual owner can reuse the engine-compatible FFI structs from `far.lua`.

This adapter is a pure conversion boundary only. It does not own ZIP access, tile scheduling, material selection, scene-object lifecycle, cache eviction or LOD swaps. The optional sink is applied only when explicitly supplied; its correct runtime policy still needs validation. Tests cover the conversion contract and malformed metadata. The active renderer remains unchanged.


## 14. Manifest-backed streaming planner

Added `mod/lua/ge/extensions/e2r/far_quadtree_stream.lua`. It validates the EGFT manifest records against the country-scoped path contract, indexes records by deterministic `level_x_y` keys, maps the region-local camera position to projected-world coordinates using `farQuadtree.gridAnchor`, and invokes the quadtree selector constrained to the one LOD level currently exported for that region. This constraint is deliberate: the exporter does not yet produce a complete L0-L9 hierarchy, so the runtime must not request absent levels.

`planQueue` returns bounded, distance-prioritized create proposals and bounded stale-cache removal proposals. It excludes already-cached and pending tiles and leaves all engine/cache mutations to the caller after successful object operations. Tests cover manifest validation, coordinate transforms, fixed-LOD selection, missing records and queue budgets. No active renderer switch is made.
