# EarthNG vegetation replacement: work log and roadmap

> This file is the hand-off note for future work on vegetation in EarthNG. Read it before
> changing tree generation. It records the current working state, the failed approach that
> must not be repeated, and the agreed next steps.

## Project and working context

- Repository: `Yoooooon666/earthng-plus`
- Active branch: `feature/earthng-1.3-radar`
- Game: BeamNG.drive
- Local repository (user's Windows PC):
  `C:\Users\alexey\Documents\GitHub\earthng-plus`
- BeamNG installation:
  `E:\SteamLibrary\steamapps\common\BeamNG.drive`
- BeamNG user data:
  `C:\Users\alexey\AppData\Local\BeamNG\BeamNG.drive\current`
- Install/update from PowerShell 5.1:

  ```powershell
  cd "$env:USERPROFILE\Documents\GitHub\earthng-plus"
  git switch feature/earthng-1.3-radar
  git pull origin feature/earthng-1.3-radar
  python install.py
  ```

## Current verified state (2026-12-16)

**The temporary one-tree diagnostic works in-game.** The user has installed it and confirmed:

- all tested trees are rendered as the same Douglas Fir model;
- the world/location loads normally;
- streaming/loading subsequent locations also works;
- the map did not regress to the previously observed empty-square failure.

This is the first successful end-to-end confirmation of a controlled global tree-model replacement. Keep this known-good state intact until the user explicitly agrees to move to the next phase.

### Current diagnostic model

The model used by the stock generator is:

`/levels/east_coast_usa/art/shapes/trees/trees_douglasfir/tree_douglasfir_large_b.dae`

The same stock asset is used by the flora diagnostic through `STOCK.spruce[1]`. In `flora.lua`, `STOCK.spruce[1]` resolves to the same East Coast USA Douglas Fir `large_b` model.

### Current implementation locations

1. **`mod/lua/ge/extensions/e2r/generator.lua`**
   - The main non-Flora-Pack vegetation generator owns model sets such as `VEG.forest`,
     `VEG.town`, `VEG.park`, `VEG.garden`, `VEG.pine`, `VEG.fir`, and climate-specific sets.
   - `VEG.have(name)` checks the availability of each shape through BeamNG's virtual file
     system (`FS:fileExists`), filters unavailable shapes, and falls back to another set when
     a set is empty.
   - The temporary diagnostic is applied **inside `VEG.have()`, after normal availability
     filtering/fallback**, for the configured tree sets. It returns the verified Douglas Fir
     shape instead of each set's canopy tree models.
   - The diagnostic checks the Douglas Fir asset with `FS:fileExists` before using it.
   - `garden` preserves entries identified as bushes/shrubs while replacing its tree model.
   - The separate OSM single-tree selection uses the same diagnostic model.
   - The override deliberately does not rewrite the generic `static()` scene-object creation
     function.

2. **`mod/lua/ge/extensions/e2r/flora.lua`**
   - This is the regional/species vegetation system and optional Flora Pack integration.
   - The diagnostic flag is enabled in-game only when the stock spruce/Douglas Fir model is
     available through `have()`.
   - During `load()`, canopy tree species use `STOCK.spruce[1]` rather than the optional
     Flora Pack species model or the species-specific stock fallback.
   - `M.plant()` redirects canopy tree species to `spruce` while the diagnostic is enabled.
   - Shrubs, herbs and deadwood are excluded.
   - `M.on()` allows this diagnostic globally rather than limiting it to the normal regional
     coverage. This is intentional for the current visual test.

### Relevant commits

- `b2167ab67c9e2031b57348cb759bba52195a7e70`
  - Reverted the earlier unsafe generator-wide shape substitution. This is the recovery point
    before the successful diagnostic implementation.
- `7cf3432f89b2e952b8fbd666f87afde7e236e784`
  - Last known branch head at the time this note was written; enabled the Douglas Fir
    diagnostic only when the stock model exists.
- Earlier diagnostic implementation commits are in the history of
  `feature/earthng-1.3-radar`. Inspect the current branch rather than assuming old commit
  snippets still match the source.

## What we tried and what must not be repeated

### Flora-only attempts

Earlier attempts changed `flora.lua` species/model selection and enabled the flora path
globally. They did not change all visible trees, because a substantial amount of the world
vegetation is created by the main `generator.lua` path rather than by `flora.lua`.

Lesson: when investigating a vegetation issue, trace both the generator's vegetation sets and
the Flora Pack/species system. Do not assume every tree passes through `M.plant()`.

### Unsafe global substitution in `static()`

A previous attempt added a `debugTreeShape()` helper and rewrote every object whose name began
with `tree_` inside the generic `static()` function and its far/distant wrapper. It forced a
Douglas Fir path directly at object-creation time.

After installation, the location-selection map became an empty square and the generated world
failed to build correctly. The exact runtime exception was not established, so do not claim a
proven root cause. The likely class of problem was bypassing the normal asset selection/
availability checks and applying a shape path indiscriminately to scene objects.

That change was reverted in commit `b2167ab`.

**Never repeat this approach:** do not replace all tree shapes in the generic `static()`
function, its far wrapper, or the final scene-spawn function. Do not bypass `VEG.have()`,
model validation, or the normal asset fallback.

## What has been investigated

- `flora.lua` and `biome.lua`: species definitions, stock stand-ins, optional manifest
  loading, regional coverage and plant selection.
- `generator.lua`: vegetation model tables, availability filtering, fallback sets, near-tree
  selection, OSM tree selection, and far/distant billboard-related paths.
- `world.lua`: world generation and object spawning. In particular, `spawnItem` checks mesh
  availability and can report a missing mesh; generation errors are surfaced through the
  world's error handling.
- The mod contains many unrelated Lua/UI/asset files. Vegetation creation paths identified so
  far are concentrated in the modules above; revisit the whole tree only if later evidence
  shows another creation path.

## Roadmap

The user explicitly asked to make only this hand-off file in the current task. Do not start
the following implementation work until the user asks to continue.

### Phase 0 — Preserve the known-good diagnostic (current)

- [x] One Douglas Fir model replaces ordinary tree models in the non-Flora-Pack generator.
- [x] Flora/species path also uses the same stock Douglas Fir model for canopy trees.
- [x] Model existence is checked through BeamNG's virtual filesystem before enabling the
      diagnostic.
- [x] Generic `static()` scene creation was left untouched.
- [x] User confirmed the world and subsequent streamed locations load and display correctly.
- [ ] Keep this diagnostic in place until the user approves moving on.

### Phase 1 — Map and document every tree source

When work resumes:

1. Inventory all tree-producing paths, including:
   - normal forest lattice/near trees;
   - towns, parks, gardens, roadside rows and OSM single trees;
   - climate/biome-specific sets (temperate, taiga, tropical, savanna, desert,
     Mediterranean, palms, etc.);
   - Flora Pack species and the no-pack stock fallback;
   - far-tree cards/imposters and any speed/detail transition path.
2. For each path, record which selector supplies the model and whether it goes through
   `VEG.have()`, `VEG.use()`, `flora.lua`, or a separate selector.
3. Identify which sets represent canopy trees versus bushes, ground cover, deadwood, palms,
   or other non-target vegetation.
4. Add or update tests for the selection logic where practical. Do not infer coverage from a
   function name alone; trace the caller and the actual model list.

### Phase 2 — Decide the desired permanent vegetation design

Before changing the diagnostic, agree with the user on the target:

- Which real-world region/biome is the first target?
- Which species should be used in that region?
- Which stock BeamNG models are acceptable fallbacks when Flora Pack is missing?
- What should happen when Flora Pack is present?
- Which vegetation categories must remain distinct (shrubs, palms, orchard trees, roadside
  plantings, undergrowth, ground cover, deadwood)?

The current Douglas Fir replacement is a **temporary diagnostic**, not the intended final
ecological model. Do not leave a global Douglas Fir override as the permanent solution unless
the user explicitly requests it.

### Phase 3 — Implement region-aware model selection

1. Preserve the existing validated availability/fallback flow.
2. Select species/models by region and biome before scene creation, not by rewriting scene
   objects after selection.
3. Use only assets verified to exist in the target game installation or supplied pack.
4. Preserve separate paths for near trees, far billboards/imposters and streaming transitions.
5. Keep Flora Pack-present and Flora Pack-absent behavior coherent.
6. Keep non-tree vegetation untouched unless explicitly included in the design.
7. Make changes small and isolated; avoid broad refactors during vegetation validation.

### Phase 4 — Validate incrementally in BeamNG

For every change:

1. Run relevant Python unit tests and repository checks.
2. Inspect the diff and verify only intended files changed.
3. Build/install the mod from the active feature branch.
4. Test initial map/location load.
5. Test driving/streaming into several new locations and returning to earlier locations.
6. Test with Flora Pack absent and present, if both configurations are supported.
7. Inspect `beamng.log` after any failure. Pay attention to vegetation/model errors,
   `missing mesh`, generator exceptions, `e2r_world`, and spawn failures.
8. Do not make another vegetation patch until a broken world has been restored and the exact
   failing path is understood.

### Phase 5 — Remove the temporary diagnostic

Only after region-aware selection is implemented and tested:

- remove the temporary global Douglas Fir switches from `generator.lua` and `flora.lua`;
- retain the verified asset checks and proper fallback behavior;
- confirm no code path still depends on the diagnostic flag;
- repeat the same world-load and streaming regression tests.

## Debugging notes

- The user's current `beamng.log` is normally:
  `%LOCALAPPDATA%\BeamNG\BeamNG.drive\current\beamng.log`
- If the map/world becomes empty again, first verify that the installed
  `mods\earthng_planet.zip` contains the current `generator.lua` and does not contain the
  old `DEBUG_FORCE_ONE_TREE` implementation. Then inspect a fresh log before editing code.
- In `world.lua`, `spawnItem` checks mesh presence and can throw
  `missing mesh: <shape>`; `S.lastError` is populated from the protected world tick.
- Do not use the old generic `static()` override as a quick fix.
- Do not claim an in-game result is verified until the user has tested it or a reproducible
  game test has been run.

## Working rules for the next chat

1. Read this file first, then inspect the current branch head and the relevant source files.
2. Treat the user's report that the current Douglas Fir diagnostic works as the current
   verified baseline.
3. Do not reapply the failed `static()` substitution.
4. Do not change any files beyond the user's explicitly requested scope.
5. Keep the user informed of exact files, commits, tests and what remains unverified.
6. If context is missing, prefer inspecting GitHub history and the current source over guessing.
