# First In-Game Build: Foundation-First Plan

**Status:** Active working plan, 2026-12-17  
**Branch:** `feature/earthng-1.3-radar`  
**Relationship to Phase 6/7:** This plan narrows the immediate delivery target. It does not replace the Phase 6 architecture or cancel the broader Phase 7 roadmap. The existing roadmap remains the long-term expansion plan; this document defines the shortest responsible route to the first user-run BeamNG build.

## Goal

Produce an installable, conservative first build that answers one question: does the existing EarthNG vegetation foundation work end to end in the game?

The first build is not intended to prove global ecological accuracy or ship all regional palettes. It must prove that the current map/region selection, zone/context handling, asset availability checks, existing vegetation selectors, placement paths and rendering can cooperate without breaking world generation.

## Working rules

1. **Prefer existing systems.** Audit and reuse the author's current zone, flora, placement and fallback logic. Do not build a parallel river/forest/habitat rule system where an existing path already handles the concern.
2. **Small runtime changes only.** No broad generator rewrite, no global model substitution, no generic `static()` interception, and no speculative changes to density or species weights.
3. **Preserve the known-good path.** New behavior must be opt-in or guarded at a narrow selector boundary, with the old selector/fallback retained.
4. **Do not fake readiness.** A registry entry, resolver result, static asset validation or source-data artifact is not proof of an in-game spawn. Report each layer separately.
5. **Keep the expansion modules.** Retain completed, isolated modules and their contracts. Do not force unfinished evidence pipelines into the first build. They can be connected after the runtime baseline is proven.
6. **No unnecessary infrastructure.** No new global datasets, source downloads, classifiers, broad asset re-inventories or extra builders unless a concrete blocker in the first-build path requires one.
7. **No automated test/CI/benchmark runs in this phase.** Tests may be authored or updated when useful, but remain unrun under the current user policy. Do not launch BeamNG; the user performs the game test.
8. **One change, one reason, one rollback.** Keep commits narrow and describe the exact runtime path affected.

## Immediate delivery sequence

### 0. Freeze the scope

- Stop expanding regional palettes and source-evidence tooling for the moment.
- Keep the Phase 6 design, Phase 7 registry, context resolver, dataset readers, bootstrap and source builders intact.
- Mark modules as one of: isolated/contract-ready, data-input-blocked, runtime-integrated, or user-validated. Do not call an isolated module production-ready.
- Select the smallest useful first-build target from the existing supported map/region path. Prefer the already-supported baseline rather than inventing a new region-specific path.

**Exit condition:** A short, code-backed list of the exact existing runtime modules and spawn routes that must work for the first build.

### 1. Audit the current runtime foundation

Read the active implementations before changing them:

- `generator.lua`: build lifecycle, tile/region inputs, selector calls and spawn dispatch.
- `flora.lua`: current climate/world-zone selection, Flora Pack availability, stock fallback and existing regional rules.
- Existing forest/tree, shrub, groundcover/turf, detail, OSM, roadside and managed-placement paths, as applicable to the selected baseline.
- `VEG.have/use/warm`, asset/VFS checks, material/model paths and existing failure handling.
- Existing tile/streaming and near/far ownership only where the selected spawn route uses them.

Explicitly record which behavior is already implemented by the original mod. In particular, do not add another river-adjacency or riparian suppression rule until the existing water/forest checks have been traced through their actual callers.

**Exit condition:** The baseline call graph is understood; known-good selectors and fallback behavior are identified; no unresolved question about where the first test vegetation is spawned.

### 2. Make the smallest safe runtime connection

- Reuse the current selector and spawn functions.
- Connect only the minimum context/profile information required for one bounded pilot, if the audited path can consume it safely.
- If the context resolver or registry cannot be supplied with real, explicit inputs for the selected map, leave it isolated and use the existing selector. Do not invent habitat keys just to make the new modules appear connected.
- Use only models already confirmed by the current runtime availability checks. Keep the existing fallback ladder and role boundaries.
- Avoid changing global density, all regional species pools, OSM ownership, editor-authored statics or unrelated renderers.
- Keep any experimental branch behind a narrow feature gate and preserve the old path.

**Exit condition:** There is a concrete path from the existing map/zone selection to at least one ordinary vegetation spawn route, with fallback and rollback understood. The code review can point to the exact selector and spawn call, not merely a registry or JSON file.

### 3. Check package and load-time integrity by inspection

- Confirm every newly required Lua module is at a valid VFS path and loaded in the correct lifecycle.
- Confirm module APIs and constructor arguments match their actual implementations.
- Confirm optional data files and Flora Pack assets fail safely when absent.
- Confirm no runtime network dependency, large source-file parsing, unbounded cache or mandatory external artifact has slipped into startup.
- Review LuaJIT upvalue risk in `generator.lua`; do not solve it by adding many locals to the large build function.
- Confirm install paths and packaging include only files actually required by the first build.

This is a focused code/package review, not a substitute for running the game.

**Exit condition:** No known missing module, required artifact, invalid path or unhandled optional-pack dependency blocks startup on paper.

### 4. Freeze and hand off the first in-game build

- Commit the minimal runtime slice and update the worklog with exact changed files, active call path, feature-gate/default behavior and known limitations.
- Package the mod using the repository's existing packaging convention; do not add a new installer framework.
- Hand the user the installable build and a short test checklist.
- The user launches BeamNG, chooses the agreed supported map/location and captures a fresh `beamng.log` if anything fails.

**Exit condition:** The user can install the build and perform the first real game launch without running Python scripts or manual developer commands.

## User's first game check

Keep the first test deliberately narrow:

1. Does the mod load and does the selected map/world generation complete?
2. Does the existing vegetation spawn at all?
3. Do spawned models and materials render, rather than appearing missing, invisible or as broken placeholders?
4. Do the relevant zone/region changes select the expected existing vegetation path?
5. Does streaming/re-entry remain stable in the tested area?
6. Are there obvious empty patches, runaway density, duplicate placements or severe near/far mismatches?

If a failure occurs, stop feature expansion. Use the fresh log and the observed symptom to isolate the failing layer. Do not respond to one runtime error with a broad rewrite.

## After the first game test

### If the foundation fails

1. Fix the earliest failing layer only: load/bootstrap, zone/context, asset availability, selector, spawn, or renderer/streaming.
2. Keep the last known-good selector available.
3. Repackage and return for a focused user retest.
4. Do not add regional diversity until the baseline launch and spawn path are stable.

### If the foundation works

1. Record the tested map, location, observed spawn paths and limitations as the first verified baseline.
2. Add diversity incrementally by role and region, starting with the best-supported existing profile (the Pacific Northwest partial Flora-zone link is a candidate, not an automatic approval).
3. Review visual/material suitability and actual installed model availability before assigning new assets.
4. Connect the context resolver, registry and evidence dataset only when the selected map has real, explicit context inputs and a complete artifact path.
5. Expand groundcover, shrubs, canopy and wetland/riparian behavior in separate, reversible slices. Preserve near/far and turf/detail consistency.
6. Add Amazon/Bali and other regional palettes only after the relevant habitat evidence and asset review gates are met. Do not infer Amazon floodplain type from river proximity or use cultivated tropical pack plants as wild defaults.

## Existing modules: keep, but do not over-integrate

The following work remains useful and should be preserved:

- Phase 6 two-stage context/community architecture and role-specific fallback contract.
- Phase 7 isolated `vegetation_context.lua` resolver and schema-v2 registry.
- Evidence-gated dataset reader/runtime adapter and one-shot bootstrap.
- RESOLVE-to-game-tile geometry join and source-provenance checks.
- WorldCover per-tile and per-intersection summaries.
- Copernicus DEM per-intersection summaries.
- Existing asset inventory, technical validation and regional research/crosswalks.

Their current status is not interchangeable:

- **Reusable isolated modules:** can be retained and connected later after their inputs and lifecycle are available.
- **Evidence builders/readers:** useful offline tooling, but not required for the first game launch unless the chosen runtime path explicitly depends on their output.
- **Candidate palettes:** research candidates only until model availability, visual suitability, habitat fit and spawn route are confirmed.
- **Runtime-integrated:** only code called by the active generator/placement lifecycle qualifies.
- **In-game verified:** only behavior actually observed by the user in BeamNG qualifies.

## Explicit non-goals for the first build

- Global native-species accuracy.
- Completing all 11 community profiles.
- Finishing Amazon várzea/igapó/campinarana or Bali habitat classification.
- Building more raster/vector acquisition pipelines.
- Replacing the original zone or water-placement logic.
- Reworking all tree, shrub, grass, OSM, park, garden, roadside, turf and detail systems at once.
- Claiming performance or visual quality without a game observation.

## Definition of first-build success

The first build is ready for user testing when:

- the mod package contains the required files;
- startup and map generation have no known code-level blocker;
- the active vegetation selector reaches a real spawn route;
- at least the existing baseline vegetation can be spawned through the normal placement path;
- missing optional packs/data fall back safely;
- the previous selector remains recoverable;
- the worklog clearly states what is and is not connected.

It is **not** declared successful until the user has launched BeamNG and confirmed the baseline vegetation renders.

## Relationship to the long-term roadmap

The Phase 6 architecture and broader Phase 7 regional/evidence roadmap remain in force. This first-build plan changes sequencing, not the destination:

**First prove startup → zone selection → asset resolution → spawn → render. Then expand ecological context and regional diversity.**

