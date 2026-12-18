# Ground-cover stability and biome diversity plan

Status: in progress (Phase 1 implemented; runtime validation pending)
Target branch: `stable/0.2`
Scope: the short grass / GroundCover system in BeamNG. Do not change draw distance or density as a workaround for disappearing grass.

## Goals

1. Keep the base short-grass layer continuously visible during driving, stopping, and terrain-block updates.
2. Avoid unnecessary full GroundCover recreation and global grid flushes.
3. Make the short-grass appearance appropriate to the active climate, with green, lush, mixed, and dry variants rather than one globally dominant yellow-green look.
4. Keep performance predictable and preserve existing road, bare-ground, forest-floor, and crop masks.

## Current implementation map

- `mod/lua/ge/extensions/e2r/turf.lua`
  - Builds a hidden `TerrainBlock` whose material layers control where GroundCover grows.
  - `M.DEFS` / `M.SETS` select GroundCover definitions by climate.
  - `M.setPlace()` changes climate definitions and currently removes/recreates the complete cover set, then calls `flushGroundCoverGrids()`.
  - `ensureCovers()` currently wraps the whole definition loop in one `pcall`; a single creation error records an error and calls `removeCovers()`, deleting every cover.
  - `commit()` moves/replaces the TerrainBlock and uses a diff-based refresh path for changed nearby chunks rather than a global flush.
  - `patchStep()` updates individual chunks using `updateGrid()`.
  - `M.set()` also removes/recreates all covers for quality changes.
  - `M.STILL` controls extra definitions that are only populated while the vehicle is stopped/slow.
- `world.lua:LIMIT.turfPlace()` asks for the local climate every five seconds.
- `generator.lua` / `detail.lua` create the turf masks and fallback tufts.

## Confirmed findings

- The base temperate set uses Hirochi's `small_grass_close` and `long_grass_distant`; the climate sets contain different combinations, including explicitly green and dry models.
- The common grass material is tinted with a fixed multiplier (`M.TINT`) and only two material names are tinted. The dry variants keep their stock material.
- Climate changes are destructive today: old covers are deleted before the replacement set is made, and a global GroundCover flush follows.
- A single exception while creating any wanted cover currently deletes all existing covers. This is a direct code path capable of making the whole grass layer disappear until a later successful rebuild.
- Quality changes also remove and recreate all covers, then flush.
- A terrain-block move deliberately avoids the expensive global flush and refreshes changed chunks around the vehicle. This path must be checked for gaps at the moving block's leading edge and for still-only definitions.
- The `defsCache` is reset by `M.setPlace()`, so its filtering by the current definition set is not, by itself, evidence of a stale cross-climate cache bug.

## Work plan

### Phase 1 - Stabilize failure handling
- [x] Make cover creation fault-isolated per definition. A failed definition must not delete unrelated working covers.
- [x] Preserve successful covers and report the failed definition/source clearly.
- [x] Retry failed creation after a cooldown rather than on every frame.
- [x] Treat a missing optional stock definition as an isolated omission.
- [ ] Validate in BeamNG that one bad definition no longer removes the remaining grass.

### Phase 2 - Remove destructive rebuilds
- Audit every call to `removeCovers()`, `flushGroundCoverGrids()`, `M.set()`, and `M.setPlace()`.
- Separate unchanged definitions from definitions that genuinely need replacement.
- For climate transitions, stage replacement covers before retiring old covers where the engine permits it; use a single controlled refresh only if necessary.
- For quality changes, avoid rebuilding object identity when only element counts/radii change; retain a safe path if BeamNG requires recreation.
- Keep global flushes out of ordinary terrain-block movement.

### Phase 3 - Make terrain-block movement gap-safe
- Trace the order of block position, terrain file, `postApply()`, and GroundCover grid updates.
- Check overlap between old/new block bounds, the move-ahead lead, and the chunks refreshed by `moveDiff()`.
- Ensure the new leading area is populated before the player reaches it; preserve old coverage until replacement coverage is ready.
- Check the `still` definitions separately: they do not populate newly visited cells like moving definitions and must not be confused with the base grass.
- Add counters/timing for pending refresh chunks and near-player uncovered updates if existing telemetry is insufficient.

### Phase 4 - Climate and colour diversity
- Validate that `native.placeAt()` returns stable `group/class/west` values and that `M.setOf()` selects the expected set.
- Audit each set's base short-grass definitions and source material availability.
- Reduce the global dependence on the same Hirochi short-grass model where suitable regional stock models exist.
- Use material variants and restrained tinting for lush green, temperate green, dry/steppe, Mediterranean mixed grass, and tropical grass.
- Avoid applying one tint to materials whose source colour already encodes a biome.
- Keep the dry layer genuinely dry; do not make all regions green merely to hide the yellow base.

### Phase 5 - Validation
- Run static checks and repository tests for the changed Lua and data logic.
- In BeamNG, test stationary visibility, repeated stop/start, normal driving, high-speed driving, terrain-block moves, and climate boundaries.
- Confirm that no full disappearance occurs under the player's feet and that there are no repeated global flushes during a normal drive.
- Compare frame-time / turf telemetry before and after.
- Mark a phase complete only when code checks pass and the in-game test is confirmed. Runtime appearance cannot be certified from static code alone.

## Constraints and working rules

- Work only on `stable/0.2`; leave `stable/0.1` and `experiment/0.1` untouched.
- Do not increase grass draw distance or density to mask the issue.
- Do not claim in-game success without a BeamNG runtime test.
- Prefer small, reversible commits and inspect each diff.
- Do not create `stable/0.3` until `stable/0.2` is explicitly declared ready.
