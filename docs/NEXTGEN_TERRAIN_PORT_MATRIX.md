

## 13. EGFT mesh conversion boundary

Added `mod/lua/ge/extensions/e2r/far_quadtree_runtime.lua`. Its `toMesh(tile, record, opts)` function converts the decoded EGFT arrays into the existing `far.lua:createMesh` input contract, reconstructing projected local XY from manifest bounds and absolute Z from the stored `zOrigin`. It supports explicit palette/planar UV selection and injected point/corner/UV constructors so the eventual owner can reuse the engine-compatible FFI structs from `far.lua`.

This adapter is a pure conversion boundary only. It does not own ZIP access, tile scheduling, material selection, scene-object lifecycle, cache eviction or LOD swaps. The optional sink is applied only when explicitly supplied; its correct runtime policy still needs validation. Tests cover the conversion contract and malformed metadata. The active renderer remains unchanged.
