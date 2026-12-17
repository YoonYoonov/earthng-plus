# Phase 7 — vegetation performance contract

Date: 2026-12-17  
Branch: `feature/earthng-1.3-radar`  
Status: engineering gate; no runtime integration authorized.

## Purpose

The ecological resolver and the offline ecoregion index must improve ecological correctness without making world loading or tile generation observably slower. Performance is a release constraint, not a cleanup task after integration.

The current runtime is already computationally busy: `generator.lua` builds climate answers in 100 m bins, uses vegetation stand answers on a 16 m grid, evaluates mapped-area coverage, and creates several terrain/vegetation layers. The new ecoregion lookup must not be added to any of those inner loops.

## Runtime cost rules

1. **No source parsing in game.** The 555 MB RESOLVE GeoJSON is build input only. Never ship it as the runtime database and never parse it during game startup.
2. **No network dependency.** Runtime lookup uses only a versioned local dataset. No HTTP, DNS, OSM, RESOLVE or remote fallback.
3. **No per-plant or per-vertex lookup.** Ecoregion context is resolved at tile/build-context granularity and reused. It must not be called from tree, shrub, grass, groundcover, terrain-vertex or scatter loops.
4. **No repeated registry construction.** The community registry is loaded once per Lua module lifecycle, not rebuilt for each tile or plant.
5. **Bounded cache only.** Any coordinate/tile cache has a fixed capacity and deterministic eviction. No unbounded cache keyed by arbitrary floating-point coordinates.
6. **Fast unresolved path.** Missing, invalid, ambiguous or boundary-crossing context returns a small reason-coded result. It must not trigger nearest-region scans or repeated geometry repair.
7. **No generator upvalue growth.** Keep provider references in existing module/table structures. Do not add captured locals to the large `build()` function, which is already constrained by LuaJIT upvalue limits.
8. **Feature-off equivalence.** Until the provider passes all gates, it remains isolated. The existing vegetation selector and diagnostic mixture remain unchanged.

## Intended lookup granularity

The preferred integration point is the existing per-tile build context, before vegetation layers are generated:

- Resolve the tile's geographic context once and store it on the existing context/bio table.
- If the tile is close to an ecoregion boundary or fixed probes disagree, mark the context boundary-ambiguous. Do not force a single ecoregion ID.
- Reuse the same result for every vegetation layer in that tile.
- Only if future evidence proves that a tile can contain ecologically distinct regions and the visual result requires it should a bounded sub-tile strategy be considered. It must be benchmarked separately.
- Never perform a full polygon scan for every lattice point. The spatial index must reduce candidate geometry work to a small bounded set.

The exact tile probe strategy is not frozen until the source audit and index benchmark are complete. An ecoregion identifier is geographic metadata, not a species or habitat selector.

## Baseline and comparison protocol

Before runtime activation, capture a baseline from the unchanged implementation on the same machine, game build, map coordinates, tile dimensions, seed, options and asset cache state.

Measure at least:

- game/mod startup time to a usable world;
- first tile build wall time and CPU time;
- warm repeated tile build median, p95 and worst observed time;
- total vegetation generation time per tile;
- peak Lua memory and total process memory where measurable;
- number of spatial lookups, candidate polygons and point-in-polygon tests;
- packaged runtime dataset size and decoded in-memory size.

Run identical measurements with the provider disabled and enabled. Repeat enough times to separate noise from a real regression. Record hardware, BeamNG version, map, coordinates, seed, settings and cache state with every result.

## Acceptance thresholds

- The existing baseline must remain available as a reproducible comparison.
- Provider initialization must not parse geometry or perform network activity.
- Warm tile-build median and p95 must not regress by more than 2% against baseline, unless a separately reviewed trade-off is approved.
- Overall time-to-usable-world must not regress by more than 2%.
- The provider must not increase per-plant/per-vertex work; lookup count must scale with tiles or explicitly bounded boundary probes, not vegetation object count.
- Peak memory and packaged data size must be reported before a budget is approved. No arbitrary memory allowance is granted in advance.
- If measurements exceed a threshold, optimize the representation or keep the provider disabled. Do not hide the cost by changing the baseline workload.

The 2% thresholds are engineering acceptance limits, not claims about measured performance. No performance result is claimed until it has been measured in BeamNG.

## Required benchmark stages

### A. Offline builder benchmark

For every candidate representation, report:

- build time and peak build memory;
- output bytes and compressed package bytes;
- vertex/cell counts and metadata size;
- deterministic checksum across repeated builds;
- boundary displacement and anchor agreement;
- candidate count distribution and ambiguity behavior.

### B. Lua lookup microbenchmark

Run under the same LuaJIT version as BeamNG where possible. Measure warm and cold lookups for:

- dense polygon regions;
- sparse regions;
- islands and coastlines;
- points near shared boundaries;
- ocean and no-coverage points;
- repeated queries and adversarial random coordinates.

Report median, p95 and worst-case latency, decoded memory and bounded-cache behavior.

### C. In-game A/B benchmark

Only after offline correctness and CI pass:

1. Capture the unchanged baseline.
2. Enable the provider behind a default-off feature gate.
3. Repeat identical tile loads and generation settings.
4. Compare startup, tile timing, vegetation timing and memory.
5. Repeat with network disconnected.
6. Confirm the existing output is unchanged when the feature gate is off.

## Rollback and release rule

The provider remains default-off until all correctness, CI, offline and in-game performance gates pass. If any gate fails, disable or revert only the isolated provider integration; do not alter the current working generator path or diagnostic vegetation mixture as a side effect.

No change to `generator.lua`, spawn weights, species assignments or current vegetation mixture is authorized by this performance contract.
