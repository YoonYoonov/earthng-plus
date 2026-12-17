# EarthNG vegetation replacement: work log and roadmap

## Current working policy (2026-12-17)

**This policy supersedes every older forward-looking test/verification instruction in this file.**

- Do not run repository-wide tests, CI suites, long validators, benchmarks or other test jobs during implementation.
- Do not trigger GitHub Actions merely to verify code changes.
- The only permitted check is a genuinely targeted check expected to finish in at most 60 seconds; skip it if its runtime is uncertain.
- Continue implementation, code review and documentation without test runs. The user will launch BeamNG at the end; fix issues from the actual in-game result/log.
- Historical test results and past test-run notes below are retained as history only. They are not instructions to repeat those runs.
- Final hand-off is based on the implemented code and a clear list of known limitations, not on another CI/test cycle.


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

## Historical in-game diagnostic state (2026-12-16; superseded)

**Historical record only.** The temporary Douglas Fir diagnostic described below was retired when the global override was removed. Its implementation details and the old current-implementation notes are not instructions for the present branch state. The active generator uses its regional selectors again; do not restore the diagnostic override.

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
- Do not claim an in-game result is verified until the user has tested it or a reproducible  game test has been run.

## Working rules for the next chat

1. Read this file first, then inspect the current branch head and the relevant source files.
2. Treat the user's report that the current Douglas Fir diagnostic works as the current
   verified baseline.
3. Do not reapply the failed `static()` substitution.
4. Do not change any files beyond the user's explicitly requested scope.
5. Keep the user informed of exact files, commits, tests and what remains unverified.
6. If context is missing, prefer inspecting GitHub history and the current source over guessing.

## Phase 1 visual mix diagnostic (2026-12-16)

The user approved moving from the single Douglas fir diagnostic to a global random mix
of northern Pacific Northwest trees, without regional placement rules yet.

### Current implementation

- `mod/lua/ge/extensions/e2r/generator.lua`
  - Replaces the old one-model diagnostic with validated Snowy Mountain model candidates:
    Douglas fir, western aspen and black cottonwood.
  - Checks both `.dae` and compiled `.cdae` availability through `FS:fileExists`.
  - Requires at least two species groups before enabling the mix; otherwise falls back
    to the previously tested East Coast Douglas fir.
  - `VEG.have()` supplies the mixed models to forest, town, park, garden, roadside,
    OSM and climate tree sets. Garden shrubs are retained.
  - Roadside/OSM selection varies by stable coordinate hash.
  - Adds Snowy Mountain tree-folder and parent material files to the normal stock warm-up.
  - Does not rewrite generic `static()` scene creation.
- `mod/lua/ge/extensions/e2r/flora.lua`
  - The Flora species diagnostic uses the same three stock species groups for canopy trees.
  - Shrubs, herbs and deadwood are not redirected.
  - The prior verified Douglas fir remains the fallback if fewer than two species groups exist.

### Commits

- Generator: `a1d3995439b0bdba9dec7fcd9cd84869f9d5c1aa`
- Flora: `d2fc3b1f4d26df960a3d08321e5802acf8a29328`
- Branch HEAD at time of this note: `d2fc3b1f4d26df960a3d08321e5802acf8a29328`

### Validation status

- Static source review completed; the old diagnostic flag is absent from both modified files.
- GitHub Actions `Tests` workflow was observed running for both code commits when this note
  was written. Re-check the workflow result before treating tests as passed.
- No BeamNG runtime test has yet been performed for the mixed set. The user must install
  the branch and verify initial load, tree variety, material appearance, and streaming.
- The previous single-Douglas-fir state remains the known in-game baseline, not a guarantee
  that the new mix has passed runtime testing.

### Next test

Install from `feature/earthng-1.3-radar`, check that all three species groups appear in the
same general mix across forest, town and roadside trees, then stream several locations.
If the world fails to load or any trees show missing materials, capture a fresh
`beamng.log` before making further code changes.

## Rollback after the mixed-tree attempt (2026-12-16)

The user reported that after installing the global Pacific Northwest mix, the location
selection screen regressed to the empty-square view with a vehicle and no generated world.
The newly uploaded `beamng.log` was not present in the accessible conversation files when
this rollback was performed, so the precise runtime exception/root cause is not yet known.

To restore the last in-game-confirmed state, both Lua files were restored byte-for-byte from
the known-good branch commit `2a41c5e3dad1f67c8215c1cea7d73575cf18219e`:

- Generator restore commit: `46cd757df53eb663b54d74ba3022948a12d8fcf7`
- Flora restore commit: `99e4e99e5e091ee7232608cdf9ac47d807d1415e`

The mixed-tree commits remain in Git history, but the active branch now restores the
single Douglas fir diagnostic. Do not retry the mixed replacement until a fresh log is
available and the failing runtime path is understood. After installing this rollback,
confirm that the location chooser and subsequent location streaming work again.

## Root cause and repair of the empty-world regression (2026-12-16)

The user's uploaded `beamng.log` is available in the repository root on `master`:
`beamng.log`, blob `bdf157cabfcbda8e1db38d33b14e0ef0bae0c08f`.

The decisive log entry is at 4.96693 seconds:

```
error loading module 'ge/extensions/e2r/generator' ...
generator.lua:26014: function at line 20604 has more than 60 upvalues
```

Immediately before it, `modScript.lua` fails to execute. The `e2r_world` extension therefore never loads its generator. BeamNG still opens the level and spawns the vehicle, but EarthNG does not generate the world, matching the empty-square symptom.

GitHub Actions run `49772342494` independently reproduced the same LuaJIT compile error. No `missing mesh` / tree material failure appears before this startup error. The mixed tree models are not being spawned when the failure occurs.

### Exact code cause

The large `build()` function in `generator.lua` already used the LuaJIT maximum of 60 upvalues. The mixed-tree patch added a direct reference to the new module-local `DEBUG_ALL_TREES_NORTHWEST` inside `build()`, making it the 61st captured upvalue. This caused LuaJIT to reject the whole module at compile time.

### Repair committed

- The three-species mixed diagnostic is restored and remains active.
- `VEG.debugNorthwest = DEBUG_ALL_TREES_NORTHWEST` stores the switch on the existing `VEG` table.
- The large `build()` function now reads `VEG.debugNorthwest`, reusing the `VEG` upvalue it already captures rather than adding a 61st local upvalue.
- No changes were made to generic `static()` scene creation.

Commits:
- Generator upvalue repair: `3451ddd7d33a3119c6b553f10de511cb99505fb0`
- Mixed Flora implementation restored: `38c7936f051c51e4c8397de8d2657da00bbce481`
- Branch HEAD after these changes: `38c7936f051c51e4c8397de8d2657da00bbce481`

### Verification

At the time this note was written, CI runs `49775018813` and `49775026513` were still in progress. Do not mark the fix as fully verified until the run for HEAD `38c7936f051c51e4c8397de8d2657da00bbce481` completes.

In-game verification is still required: reinstall the branch, confirm the location selector loads the generated EarthNG world, and stream several locations. No runtime test has yet been reported after this correction.

### Process note

The mixed-tree commits were restored after the diagnosis. Do not discard the feature or roll back the branch without the user's explicit approval.


## Agreed comprehensive vegetation roadmap (2026-12-16)

**This section is the current agreed plan and takes precedence over older roadmap/status notes above wherever they conflict.** Older entries are retained as historical records of earlier experiments and diagnoses.

### Current user-confirmed direction

- The user reports that the current in-game version works correctly.
- The current tree mix contains three stock species/models: Douglas fir, western aspen and black cottonwood. This is a temporary limited mix, not the intended final vegetation system.
- The long-term goal is to use as many suitable BeamNG stock vegetation assets as can be safely verified: trees, shrubs, grasses, ferns, flowers, branches, logs, stumps, deadwood and other useful natural props.
- Assets must be selected for technical suitability and ecological/geographical plausibility. Do not use every discovered path indiscriminately.
- Natural/wild vegetation must be distinguished from urban and decorative plantings.
- The user asked for planning and documentation only at this stage. **Do not begin implementation until the user explicitly says to start.**
- In particular, do not modify `generator.lua` during the inventory, validation, registry, geography-audit or design phases. The generator is first eligible for modification only in Phase 7 below, after the user has reviewed and approved the prepared design.
- Do not roll back, remove the mixed-tree feature, alter existing behavior, or change branch history without explicit user approval.

### Phase 0 — Preserve and document the working baseline

1. Inspect the active branch HEAD and working tree before any future work.
2. Confirm the current three-species mixed-tree implementation and its fallback behavior in `generator.lua` and `flora.lua`.
3. Record all current diagnostic switches, availability checks, fallbacks and excluded vegetation categories.
4. Preserve the current working in-game behavior as the regression baseline.
5. Keep historical worklog entries intact; append corrections/current status rather than silently rewriting history.

Deliverable: a concise baseline record with exact branch/commit and relevant implementation points.

### Phase 1 — Complete inventory of BeamNG vegetation assets

Use the existing `BeamNG_Vegetation_Asset_DB` inventory as the starting point. Reinspect its actual files and provenance rather than relying solely on previously quoted summary numbers. Cross-check candidate paths against the installed game's archives and VFS where needed.

Inventory all potentially useful categories:

- trees: conifers, broadleaf/deciduous, evergreen, palms, dryland and other distinctive forms;
- shrubs and bushes;
- grasses, ground cover, flowers, ferns and other low vegetation;
- branches, twigs, fallen logs, stumps, roots and other deadwood;
- moss, leaf litter, rocks and other natural ground/forest details;
- relevant variants, seasonal forms, size variants and LOD/imposter assets.

For each candidate, record model path, source archive/mod, associated materials and textures, dependencies, variants and known metadata. Distinguish unique models from duplicate files, LODs, material variants and supporting files.

Deliverable: a complete searchable candidate inventory, with counts clearly separating unique models from files/variants/supporting assets.

### Phase 2 — Technical validation of candidate assets

Determine which candidates can actually be used safely in the target BeamNG environment. Validate, as far as the available tooling permits:

- model/geometry presence and readability;
- material and texture references, including dependent files;
- VFS path and archive availability;
- scale, pivot, ground contact and orientation;
- LOD/imposter availability and transitions;
- visual quality and obvious rendering defects;
- expected cost when many instances are placed;
- compatibility with the actual spawning mechanism used by EarthNG.

Assign explicit statuses such as `verified`, `needs_in-game-test`, `unsupported/missing-dependency` and `rejected`. A path in an inventory is only a candidate, not proof that the model works in-game. Do not claim runtime verification unless it has actually been performed.

Deliverable: a technically assessed asset catalogue and a shortlist of models suitable for controlled in-game testing.

### Phase 3 — Create a unified vegetation asset registry

Create a structured registry that other modules can query, rather than scattering hundreds of hard-coded paths and assumptions across Lua files.

Potential fields include:

- stable asset ID and model path;
- vegetation type and subcategory;
- species/common name, or best-known visual/taxonomic grouping;
- coniferous/broadleaf/evergreen/deciduous characteristics where known;
- native geographic range and confidence/source;
- suitable climate groups and ecoregions;
- habitat/landform (forest, wetland, riparian, mountain, scrub, desert, urban, etc.);
- moisture and elevation preferences where supported by evidence;
- approximate size/height class and canopy role;
- wild, agricultural, roadside or decorative use;
- technical validation status, dependencies and LOD information;
- fallback group and any usage restrictions.

Unknown properties must remain unknown rather than being invented from a model name or appearance. Keep source/provenance notes so ecological assignments can be reviewed.

Deliverable: a versioned registry with schema documentation and validation checks.

### Phase 4 — Audit current geography rules and every vegetation spawn path

Read and map the existing logic in `biome.lua`, `flora.lua`, `generator.lua`, `world.lua` and any other actual caller discovered during the audit.

Trace all independent vegetation sources, including:

- main forest and near-tree generation;
- biome/climate-specific tree sets;
- Flora species and optional Flora Pack integration;
- towns, parks, gardens and decorative planting;
- roadside rows and individual OSM trees;
- water-edge/riparian vegetation;
- palms and tropical vegetation;
- shrubs, grasses, ground cover and deadwood;
- far trees, imposters and LOD/streaming transitions;
- any additional object-spawn path discovered in the repository.

For each path, document its selector, input data, availability checks, fallback behavior, and whether it is natural or decorative vegetation.
Audit geographical plausibility. In particular, inspect over-broad latitude/climate rules such as the current palm eligibility logic. Compare species assignments with authoritative range/ecoregion references where needed. Similar climate does not automatically mean the same native species. Distinguish native vegetation from deliberately planted urban ornamentals.

Deliverable: a spawn-path map and a geography/rules audit listing confirmed issues, uncertain cases and proposed corrections. Do not change the rules during this audit phase.

### Phase 5 — Design region-aware vegetation communities

Design the target selection model around multiple layers rather than climate alone:

1. geographic region / ecoregion and plausible species range;
2. climate and natural vegetation zone;
3. local habitat and landform (wetland, riverbank, slope, forest edge, dry scrub, etc.);
4. vegetation community composition and asset roles.

Define community profiles for forests, open woodland, forest edges, riparian zones, wetlands, mountain forests, scrub, grassland, desert, tropical vegetation and urban/decorative spaces.

A community should describe more than a list of canopy trees. Where appropriate it should define:
- dominant canopy species and weighted alternatives;
- secondary/small trees;
- shrubs and understory;
- grasses, ferns and ground cover;
- deadwood, fallen branches, stumps and other forest-floor details;
- density, spacing and relative proportions;
- exclusions and fallback choices.

Use weighted, constrained selection so a region has natural variation without becoming a random mixture of unrelated species. Preserve a clear distinction between naturally occurring species and planted ornamentals. Include confidence/coverage notes where the available stock assets cannot represent a real ecosystem accurately.

Deliverable: documented community definitions and a proposed selection contract, reviewed with the user before implementation.

### Phase 6 — Plan integration without changing the generator yet

Before touching the generator, decide the module boundaries and data flow. Prefer separate, testable registry/community/selection modules where practical. Define how selectors will provide validated model choices to existing spawn paths while preserving the current availability and fallback behavior.

Plan compatibility for:
- Flora Pack present and absent;
- near trees versus far imposters/LODs;
- normal forest, urban and roadside paths;
- missing or invalid assets;
- deterministic variation where stable world coordinates are available;
- performance limits and density controls.

Review LuaJIT constraints. The earlier `build()` upvalue-limit failure is a known regression risk: avoid adding captured locals to already-large functions and keep logic modular. Do not use a blanket shape substitution in generic `static()` or bypass normal validation/fallback paths.

Deliverable: an integration design, list of exact files expected to change, test plan and rollback/recovery plan. Obtain user approval before implementation.

### Phase 7 — Generator integration (first phase allowed to modify generator.lua)

Only begin this phase after Phases 0–6 are documented and the user explicitly approves implementation.

1. Add the registry/community selection path in small, reviewable increments.
2. Integrate one spawn path or vegetation category at a time.
3. Preserve existing validated asset checks and fallbacks.
4. Keep shrubs, ground cover, deadwood and decorative vegetation separate from canopy-tree selection.
5. Avoid broad refactors and generic `static()` overrides.
6. Keep functions below LuaJIT's upvalue limit; prefer module/table references or separate modules over extra captured locals in large functions.
7. Update tests and documentation alongside each change.

Deliverable: incremental commits with narrowly scoped diffs and explicit user-facing reports.

### Phase 8 — In-game validation and performance

Validate representative locations across continents, climates, elevations and habitats. Test both initial location selection/world generation and subsequent streaming.

Check:
- correct regional species and no obvious ecological mismatches;
- community diversity and believable proportions;
- canopy/understory/ground-layer composition;
- urban decorative exceptions;
- model, material, texture and LOD correctness;
- missing-asset fallback behavior;
- memory, draw calls and frame-time impact where measurable;
- stable generation and no regression to the empty location-selection screen.

Inspect fresh `beamng.log` after any failure before attempting a fix. Run repository tests and Lua/LuaJIT compile checks. Do not describe a change as in-game verified until the user has tested it or an actual reproducible game test has been performed.

Deliverable: test matrix, logs/results, performance observations and a list of remaining limitations.

### Phase 9 — Documentation and ongoing expansion

Update `docs/FLORA.md`, the asset-registry documentation and this worklog. Document how to add a model, validate it, assign ecological metadata and include it in a community. Keep an audit trail of asset provenance and rule changes.

The registry should make future expansion data-driven: adding a verified model or community should not require repeatedly rewriting the main generator.

### Execution order and stop conditions

The agreed order is:

0. Preserve baseline.
1. Inventory all assets.
2. Technically validate assets.
3. Build the unified registry.
4. Audit geography and all spawn paths.
5. Design ecological communities and rules.
6. Design integration and obtain approval.
7. Only then modify `generator.lua` and integrate incrementally.
8. Test in BeamNG and optimize.
9. Document and expand.

**Current authorization:** the user has explicitly authorized starting Phase 0 and Phase 1 research/inventory. This does not authorize implementation changes to the generator, vegetation rules or runtime behavior, and does not authorize rollbacks. Phase 7 generator integration and any other implementation changes require separate explicit approval.


## Phase 0–1 initial research notes (2026-12-16)

This is a research-only checkpoint. No Lua source, game asset, generator rule, or runtime behavior was modified.

### Branch and current implementation snapshot

- Branch: `feature/earthng-1.3-radar`
- Branch HEAD after adding the roadmap: `3db79b8540a600b104ec39aca142be9f4350e56f`
- `generator.lua` blob: `ea3611819f7bdebdf3701b3002578f118ef66a24`
- `flora.lua` blob: `e508b4bc08ddd14b7d709beccdf42ded4a3895e9`
- `biome.lua` blob: `248cd0a6925060a6c4563d845389af8c473bc8ed`

Source review confirms the current three-group diagnostic is still present:
- Douglas fir group;
- western aspen group;
- black cottonwood group.

In `generator.lua`, the diagnostic switch is stored on the existing `VEG` table as `VEG.debugNorthwest` to avoid adding another captured upvalue to the large `build()` function. The temporary override is applied through the model-set selection path (`VEG.have()`), not through generic `static()` scene creation. The relevant diagnostic sets include forest, town, park, garden, poplar, selected climate sets, palms and tropical sets. The Flora path redirects canopy-tree species while explicitly excluding shrubs, herbs and deadwood.

The user reports the current in-game version works correctly. That is recorded as the user's runtime confirmation; source inspection alone is not being presented as a fresh game test.

### Inventory source inspected

Primary current inventory:
`BeamNG_Vegetation_Asset_DB/20261216_111643/`

The checked `inventory_summary.json` reports:
- 176 ZIP archives indexed, 0 archive failures;
- 59,192 archive entries;
- 14,096 total model entries;
- 1,953 vegetation-model candidate entries;
- 6,911 vegetation-asset candidate entries;
- 2,360 forest-definition candidate entries;
- 2,925 vegetation-texture candidates;
- 103 vegetation-material candidates;
- 39,322 metadata-reference rows;
- 186 loose files;
- 0 recorded scan errors.

The vegetation asset CSV's 6,911 rows break down into:
- 1,953 model entries;
- 624 model sidecars;
- 1,306 forest-definition entries;
- 103 material entries;
- 2,925 texture entries.

The model candidate CSV contains 974 `.dae` paths and 979 `.cdae` paths. The 974 DAE paths have 677 distinct CRC32 signatures. Within `levels/*/art/shapes/trees/`, there are 677 DAE paths and 411 distinct CRC32 signatures. Identical CRCs reveal byte-identical copies across level archives; differing CRCs do not necessarily prove different underlying geometry. These are candidate/file counts, not counts of verified unique species or usable models.

### Important findings from the first inventory pass

1. The candidate scan is intentionally broad and produces false positives. For example, it includes dragstrip Christmas-tree start lights, decorated Christmas trees, and race props. A path/name match is not proof of a vegetation model.
2. There are two broad asset sources:
   - shared assets such as `assets/meshes/foliage/trees_library/`;
   - level-specific model libraries under `levels/<level>/art/shapes/trees/`.
3. The shared `trees_library` DAE paths currently show beech, birch/aspen, cork oak and oak groups. The larger range is in level-specific libraries.
4. Level-specific candidate folders include (path counts, including variants and non-canopy roles): Italy trees (96), aspen (85), Douglas fir (78), oak (75), beech (72), vines (49), birch (34), juniper (30), shrubs (27), palms (15), cork oak (14), tropical groups, conifers, coastal bushes, desert trees, poplar and eucalyptus.
5. The inventory includes more than canopy trees. Examples include:
   - shrub/bush forms and small-tree forms;
   - dead oak/beech trees and tropical dead branches;
   - tropical vines;
   - grass/groundcover assets;
   - white flower groundcover candidates;
   - fir/pine log piles and individual logs.
6. Some objects under tree folders are blockers, wall blockers, fillers, forest groups or collision/placement helpers. They must not be blindly treated as individual tree models.
7. The forest-definition CSV includes both `.forest4.json` entries and many prefabs/managed-item definitions. It is not safe to count all 2,360 rows as vegetation placements. The definitions need a separate content-level inspection to identify actual referenced objects and distinguish vegetation from unrelated props.
8. The inventory explicitly says it did not extract or parse DAE/CDAE geometry. It indexes paths and sizes. It therefore cannot validate geometry, materials, texture bindings, LOD behavior, pivot, scale or in-game rendering.
9. The scanner's own notes mark metadata references and cross-archive basename matches as heuristic candidates. They must be resolved against actual archive contents/VFS before being treated as dependencies.

### Consequence for the next inventory pass

Do not generate a final registry directly from `vegetation_models.csv`. First separate:
- actual plant meshes from false-positive path matches;
- unique model content from per-level copies and LOD variants;
- canopy trees from shrubs, fillers, blockers and forest-group assets;
- natural vegetation from decorative, race, winter and map-specific set dressing;
- individual meshes from forest placement definitions and prefabs.

Then inspect relevant forest-definition contents and dependency/material references, prioritizing the assets already used by the current generator and the major tree libraries. Geometry/material/runtime validation remains a later phase and requires access to the actual game assets or a reproducible BeamNG test.

### Files and code left untouched

No changes were made to:
- `mod/lua/ge/extensions/e2r/generator.lua`;
- `mod/lua/ge/extensions/e2r/flora.lua`;
- `mod/lua/ge/extensions/e2r/biome.lua`;
- any game archives or model assets;
- the active three-species diagnostic behavior.


## Phase 1 refined inventory and dependency audit (2026-12-16)

Starting HEAD: `df7760968216f5d2dd21bd70c75fdc81bf820c98`. This was a file-inventory-only pass. No Lua source, runtime behavior, biome rule, or game archive was changed.

### Corrected model candidate set

The first filtered file had 974 DAE rows and 806 provisional plant candidates. Further path review found 61 rock/landform DAE entries under `.../s_rocks_desert_moss/` and 5 planter/batching-plant props falsely classified as plants. Those 66 paths are now explicitly classified as non-vegetation false positives, with reasons preserved. The refined result contains 740 retained plant-model paths and 492 CRC32+uncompressed-size content fingerprints. 161 fingerprints have repeated paths, producing 248 extra copy paths. CRC32 values with multiple uncompressed sizes: 0. Different fingerprints under the same basename remain separate variants.

Retained model role counts (name/path heuristic): shrub_or_bush=202, deadwood_or_dead_tree=80, tree_candidate=322, groundcover=67, vine=52, specialized_plant=17. All 740 retained model paths have same-archive CDAE pairs. 539 have same-archive `.dae.asset.json` sidecars. 580 retained paths are exactly referenced by scanned metadata entries (from 41 source files); this is not a complete usage audit because forest4 contents were not parsed.

### Forest definitions, materials and textures

- 1283 vegetation-path-hit `.forest4.json` candidates; name heuristic: plant_name=570, obvious_nonplant_name=644, ambiguous=69. Same-archive basename matches: 533. Forest4 contents remain unparsed.
- 103 candidate material files; classification: wood_or_deadwood=11, vegetation_directory=83, ambiguous=1, nonvegetation_or_decor=8.
- 2425 material-reference rows; scanner resolution: UNRESOLVED=2380, BASENAME_CANDIDATE=35, EXACT_SAME_ARCHIVE=10. 136 rows have a same-path or sibling `.link` pointer in the inventory. Link targets were not read; unresolved-by-scanner must not be interpreted as confirmed missing.
- 2925 texture candidates; 2324 CRC32+size fingerprints; 450 duplicate groups. Winter decor, particles, groundcover, woody foliage, deadwood and ambiguous surface textures are separated in the reviewed file.

### New audit deliverables

All files are under `BeamNG_Vegetation_Asset_DB/20261216_111643/`:
- `vegetation_models_reviewed.csv` (refined all-DAE classification, DAE/CDAE, sidecar, forest-name and metadata reference checks)
- `vegetation_models_unique.csv` (deduplicated model content fingerprints and all source paths)
- `vegetation_forest_definitions_reviewed.csv` (forest-definition name heuristics and basename correlations)
- `vegetation_materials_reviewed.csv` (material classification and dependency counts)
- `vegetation_textures_reviewed.csv` (texture classification and duplicate fingerprint counts)
- `vegetation_material_dependencies_reviewed.csv` (row-level dependency and .link evidence)
- `vegetation_phase1_audit.md` (summary, methodology and limitations)

### Boundaries and next phase

This completes the path/name/reference cleanup portion of Phase 1. It does **not** complete Phase 2 technical validation. DAE/CDAE geometry, material contents, actual .link targets, forest4 placement payloads, pivot/scale/LOD behavior and in-game rendering remain unverified. Keep the currently working three-species diagnostic unchanged. Generator and runtime changes remain prohibited until Phases 2–6 are documented and the user separately approves Phase 7.

## Phase 2 validator implementation started (2026-12-16)

Added `validate_beamng_vegetation_assets.py` and `docs/VEGETATION_VALIDATOR.md` on this branch. This is the first read-only static validation tool; it has **not yet been run against the user's local BeamNG installation**, so no Phase 2 validation results are claimed.

### Implemented

- Process-based archive parallelism; default worker count is the detected logical CPU count, configurable with `--workers`.
- Reads candidate members directly from ZIP archives. It does not extract, modify or repack game files.
- Parses DAE Collada XML and checks mesh/geometry presence, position/index bounds, non-finite position values, degenerate triangles and projected self-intersections for bounded small polygons.
- Parses selected forest-definition JSON and extracts model references from string values.
- Reads material text and records extracted references plus same-archive matches.
- Performs basic DDS, PNG, JPEG, TIFF and TGA header checks; records dimensions where supported.
- Writes CSV and JSON reports and caches per-archive results using ZIP size and modification time. Remove `phase2_validation/validation_cache.json` to force a full recheck.

### Not yet implemented / cannot be claimed

- CDAE is only parsed if it is plain XML or gzip/zlib-compressed XML; other compiled payloads are explicitly marked opaque.
- Cross-archive BeamNG VFS resolution and actual `.link` target interpretation are not implemented.
- Material syntax/semantics, complete texture decoding/mip-chain checks, full Collada conformance, normals/tangents quality, pivot/scale, LOD transitions and runtime/in-game rendering are not validated.
- Forest JSON strings are scanned for references, but placement transforms and engine-specific spawn semantics are not interpreted.
- The script has been committed but not executed or benchmarked against the local game installation. CPU utilization and wall-clock performance therefore remain unmeasured.

This work does not change generator Lua, flora/biome rules, spawn behavior, runtime behavior or game archives. Phase 2 remains in progress.


## Phase 2 forest-format parser correction (2026-12-16)

The first full local run completed 71/71 archives and checked 639 selected forest definitions, but 627 were reported as `parse_error: JSONDecodeError: Extra data`. Inspection showed that the validator incorrectly treated `.forest4.json` as one JSON document. BeamNG documents this format as line-delimited JSON: each non-empty line is a separate placement object.

Corrected `validate_beamng_vegetation_assets.py`:

- Parses each non-empty `.forest4.json` line independently.
- Validates placement `type`, `pos[3]`, `rotationMatrix[9]` and positive finite `scale`.
- Records malformed line numbers and reasons instead of failing the entire file.
- Discovers `managedItemData.json` in every scanned archive and parses each item's `internalName` and `shapeFile`.
- Matches placement types to managed definitions within the same level namespace, avoiding false matches between different levels that reuse a type name.
- Checks exact normalized DAE/CDAE shape paths across the scanned archives.
- Adds `forest_type_references_validation.csv`, `managed_item_definitions_validation.csv` and `forest_placement_errors.csv`.
- Adds placement/type/shape-resolution counters to `validation_summary.json`.
- Bumps the per-archive cache fingerprint version so the next run rechecks archives using the new parser.

The validator documentation was updated. This remains a read-only static check; it does not emulate full VFS archive priority/overlays, parse legacy `managedItemData.cs`, or prove in-game rendering. The updated script has been committed, but still requires a fresh local run before its results can be considered verified. No Lua, biome, generator, runtime or game archive files were changed.


### Full archive path index refinement

A follow-up review identified that checking shape paths only in archives containing Phase 1 vegetation candidates could produce false missing-dependency warnings when a referenced model lived in another content archive. The validator now enumerates every ZIP under the configured game's `content/` directory and indexes DAE/CDAE member paths, while only parsing the selected vegetation models. This keeps geometry work targeted but makes exact shape-path resolution cover the complete content archive set. The cache version was bumped again to force a fresh index, and `--limit-archives` no longer misreports intentionally skipped archives as missing.


## Phase 2 validator follow-up (2026-12-16)

Further refined the corrected forest parser and dependency resolution:

- The scan now enumerates every ZIP under the game's `content` directory, not only the 71 archives represented by the vegetation candidate inventory. Non-candidate archives contribute DAE/CDAE path indexes so `shapeFile` references can resolve against shared game assets.
- Shape resolution first checks the normalized VFS-rooted path, then checks a level-root-relative candidate for definitions that store a relative path.
- Added unit coverage for line-delimited forest JSON, malformed placement lines, managed-item extraction and rooted/level-relative shape resolution.
- Bumped the archive cache validator version so the next run cannot silently reuse results generated by the previous validation logic.

The expanded scan and new tests are committed. GitHub Actions was still running the repository unit-test job when this note was written; no successful CI result or new full local validation run is claimed yet. This remains read-only static validation and does not change generator/runtime/game files.


## Phase 2 legacy forest-data fallback (2026-12-16)

Extended forest dependency validation to cover the documented legacy fallback:

- Parse `managedItemData.cs` `ForestItemData` datablocks and extract `internalName` / `shapeFile`.
- Use the legacy definitions only when that level has no `managedItemData.json`, matching the documented BeamNG preference/fallback behavior.
- Keep source format and datablock name in the managed-item report.
- Add a unit test for the legacy TorqueScript datablock parser.
- Bump the archive cache version again so results are rebuilt with the added parser.

The parser is intentionally limited to the common datablock/property syntax; it is not a full TorqueScript interpreter. Official BeamNG format documentation confirms the line-delimited `.forest4.json` structure, the `type` to `internalName` relationship, and the `managedItemData.cs` fallback when JSON is absent. See the validator documentation for scope and limitations.

## Phase 2 validator class/name matching correction (2026-12-16)

The uploaded full validation reports exposed false positives in managed-item matching:

- 32 definitions were marked invalid solely because their class string used the case variant `forestItemData` instead of `ForestItemData` / `TSForestItemData`.
- Three Italy fan-palm forest types (`fanpalm_short`, `fanpalm_slim`, `fanpalm_tall`) were unresolved as a consequence, despite each having a same-level managed-item definition and an existing DAE shape path.
- Glow City `Base_A` did not match `base_A` because the validator compared `type` and `internalName` case-sensitively.

Corrections committed to the static validator:

- Accept case-only variants of the two known forest item class names as parsed definitions, with a non-fatal `parsed_with_class_case_warning` status.
- Continue to reject genuinely different unsupported class names.
- Match forest `type` to managed-item `internalName` case-insensitively within the same level namespace.
- Count class-case warnings separately from invalid managed-item definitions.
- Bump the archive cache validator version to 7 so the next run rebuilds cached archive results under the corrected parsing rules.
- Add unit tests for class-case handling and case-insensitive type matching; update validator documentation.

The remaining East Coast USA unresolved types (`eca_bld_grocerystore`, `eca_bld_house_02_a`) have no corresponding names in the scanned level managed-item definitions and remain unresolved pending further investigation. This correction does not change any game assets, generator Lua, biome rules, or runtime behavior. The updated validator has not yet been rerun locally; updated counts and CI status are not claimed.


## Phase 2 managed-item name-candidate diagnostics (2026-12-16)

The East Coast USA follow-up inspected the original `managedItemData.json` records for `eca_bld_grocerystore` and `eca_bld_house_02_a`. In both records, the JSON key and `name` match the forest placement type, but `internalName` is `eca_bld_fence_a`. Their referenced building DAE paths are present in the scanned archive.

Checked the official BeamNG forest-format documentation: placement `type` is required to match `internalName`; JSON key/`name` are not documented aliases. Therefore the validator must not mark these as resolved merely because a key/name matches.

Updated the read-only validator to:
- Preserve JSON top-level key and optional `name` in managed-item rows.
- Keep exact/case-insensitive `internalName` matching as the only successful type-resolution path.
- For unresolved types, report matching JSON-key/`name` candidate definition paths, match method, actual `internalName`, and candidate shape-file status without changing the unresolved status.
- Add a summary count for unresolved forest types that have key/name candidates.
- Bump the archive cache validator version from 7 to 8.
- Add unit coverage proving that a key/name candidate is diagnostic only and does not resolve a mismatched `internalName`.

No game archives, managed-item JSON, generator Lua, biome rules, or runtime behavior are modified. A fresh local validator run is required before updated report counts can be claimed.


## Phase 2 degenerate-triangle diagnostics (2026-12-16)

The Phase 2 model report contained 15 DAE warning rows. All had non-zero degenerate_triangle_count while bad indices, non-finite positions, and self-intersection counts remained zero. The set includes non-vegetation support assets and is not 15 confirmed vegetation defects.

The read-only Collada parser now retains per-triangle evidence for every triangle counted by the existing threshold: geometry ID, primitive kind/index, triangle index, vertex indices and coordinates, squared cross-product magnitude, maximum edge length, dimensionless relative area ratio, and a conservative classification (repeated index, repeated position, zero-size, or near-collinear/tiny-area). The detailed rows are written to model_geometry_warnings.csv.

The existing absolute threshold and model status semantics are unchanged; the relative ratio is diagnostic only. Cache validator version is bumped to 9. Added unit coverage for collinear and repeated-index triangles. A fresh local scan and test run are required before drawing conclusions. No game assets, generator Lua, biome rules, or runtime behavior are changed.


## Phase 4 initial spawn-path and geography audit (2026-12-16)

Created `docs/vegetation/PHASE4_SPAWN_PATH_GEOGRAPHY_AUDIT.md`.

### Reviewed source paths

- `generator.lua`: natural forest/open-ground tree lattices, town/park/garden/orchard planting, mapped OSM single trees and tree rows, inferred street trees, wetland/riparian vegetation, beaches/palms, shrubs/grass/flowers/ferns/rocks, far-tree cards.
- `flora.lua`: Ukraine natural zones, climate-based world zones, stand composition, planted species, optional Flora Pack model loading and stock proxies.
- `biome.lua`: Köppen climate grid, broad climate groups, latitude/longitude heuristics, Pacific Northwest rectangle and palm eligibility.
- `world.lua`: ForestItemData/Forest spawning, TSStatic fallback, queued streaming and near/far representation.
- `turf.lua` and `detail.lua`: separate engine GroundCover definitions, climate set switching and near-camera grass/rock streaming.

### Confirmed findings

1. The temporary global Pacific Northwest diagnostic supersedes ecological canopy model selection while enabled. It remains untouched.
2. The `west` flag is longitude < -30, not a continent or ecoregion classification; it drives West Coast USA tree/shrub and Pacific ground-cover set selection.
3. Palm eligibility is broad climate/latitude logic and does not check the native range of the selected palm species.
4. The Pacific Northwest community is selected by a broad geographic rectangle plus temperate/boreal class, not by ecoregion.
5. Several runtime species labels are more specific than the Phase 3 asset identity evidence; some models are intentional visual proxies.
6. Mapped individual OSM tree points use one fixed VEG.tree model; tree rows have a separate selector.
7. Engine GroundCover in turf.lua is a separate geography/asset system and must be audited alongside DAE scatter assets.
8. Wetland layers, Flora Pack-only herbs, deadwood and far cards have distinct selectors or representations and need separate validation criteria.

### Boundaries

This was a static code audit and documentation-only commit. No generator, flora, biome, turf, world, detail, registry, model, archive, runtime behavior, diagnostic mix or branch history was changed. No in-game result is claimed.

Next: perform coordinate-based rule checks for the test regions in the Phase 4 report, reconcile species/proxy metadata, and prepare proposed region resolver and natural-vs-planted policy. Do not implement until the user separately approves the Phase 7 work.


## Phase 4 coordinate selector matrix (2026-12-16)

Created `docs/vegetation/PHASE4_COORDINATE_SELECTOR_MATRIX.md`.

### Coordinate-level results

- Sacramento, Reno, Las Vegas, Seattle, Vancouver, Spokane, Santiago, Cape Town, Perth, Riyadh, Denpasar and Manaus were evaluated against the source's exact longitude/latitude predicates and selector branches.
- Confirmed: the PNW rectangle alone does not activate the PNW flora community. `flora.worldZone()` also requires the climate group to be temperate or boreal; a Csb point such as Seattle follows the Mediterranean path despite lying inside the rectangle.
- Confirmed: the `west` boolean is simply longitude < -30 and is shared by California, central Chile, the Great Basin, Sonora and parts of tropical South America. Climate branches then choose very different sets from the same coarse flag.
- Confirmed: Perth's Australia rectangle changes the non-settled tree selector to eucalyptus and disables the global world zone, but shrubs and turf still use generic Mediterranean paths.
- Confirmed: Cape Town's Csb climate follows the same broad Mediterranean selector as Europe; there is no Cape Floristic Region key.
- Confirmed: palms use broad climate/latitude rules, not species native-range checks; settled-tree and tree-row rolls differ.
- Confirmed: Vancouver can select the PNW canopy zone while turf.lua independently selects the Atlantic GroundCover set.
- Santiago is explicitly flagged as a class-disagreement case: public point sources report both Csb and BSk. The exact in-game binary must decide which branch is correct.

### Data limitations and next action

- Runtime classes are read from generated `/earthng/planet/climate/<col>_<row>.bin` blocks, then dithered and sampled at 100 m bin centres. The source builder is `earthng/build_climate.py`; the generated binary blocks were not available in the repository snapshot.
- Public city climate classes are screening references only, not a substitute for reading the exact in-game binary cell.
- Next: sample raw/dithered/regional classes from the exact game blocks, add 5x5 neighbourhood sensitivity checks, query RESOLVE 2017 `ECO_ID/ECO_NAME/BIOME_NAME/REALM`, and run selector assertions with Flora Pack present/absent.
- Documentation only. No runtime, asset, climate binary, registry, diagnostic mix, branch or history changes.


## Phase 4 reproducible climate sampling tooling (2026-12-16)

Added:
- `earthng/vegetation_geo_audit.py`: offline EKG1 reader and biome.lua climate sampler.
- `earthng/test_vegetation_geo_audit.py`: synthetic-block unit tests.
- `docs/vegetation/PHASE4_CLIMATE_BLOCK_SAMPLER.md`: build/run instructions and limits.

The sampler reproduces EKG1 coordinate-to-block/pixel lookup, deterministic dither, regional ring sampling, class-to-group mapping and the west/PNW/Australia/palm/arid flags. Default output is a 5x5 neighbourhood at 1 km spacing around the 12 Phase 4 test locations (300 samples).

The project builder uses Figshare file `61012822`, the corrected January 2026 v2 Beck et al. climate archive, and extracts the same 1991–2020 1 km TIFF used to build the game's one-arc-minute EKG1 blocks. This corrects the earlier statement that the climate source was unavailable: the source URL and build procedure are in the repository, but the raster and generated binary blocks were not present in the assistant execution environment.

CI unit test workflow started on commit `70509cc6f9764f7874a33390c50543b43af23469`; its result must be checked before reporting test success. No runtime Lua, registry, model, archive, game data, diagnostic mix or branch history was changed.


## Phase 4 independent ecoregion lookup tooling (2026-12-16)

Added:
- `earthng/vegetation_ecoregion_audit.py`: read-only point-in-polygon query against RESOLVE 2017 ArcGIS FeatureServer.
- `earthng/test_vegetation_ecoregion_audit.py`: mocked response parsing and no-feature tests.

The tool queries the 12 Phase 4 test coordinate centres and records ECO_ID, ECO_NAME, BIOME_NAME, REALM and LICENSE. It preserves multiple intersecting polygons for points on shared boundaries. Usage is documented in `docs/vegetation/PHASE4_CLIMATE_BLOCK_SAMPLER.md`.

The public ArcGIS service and layer schema were confirmed; live point-in-polygon results were not available through this execution environment and are not claimed. Both climate and ecoregion sampling now have reproducible user-side tools. Climate EKG1 generation still requires the source archive/dependencies and local execution. CI for the preceding climate sampler test commit was still running when last checked; the new ecoregion tests are queued in the same repository workflow. No runtime Lua or game data changed.


## Phase 4 RESOLVE query reliability (2026-12-16)

The first live user-side run reached the public ArcGIS service but encountered its shared large-geometry request quota (HTTP/ArcGIS 429; service reported 60 requests per minute). The RESOLVE client was hardened without changing any game/runtime files:

- Retries HTTP 429 and ArcGIS JSON error code 429, honoring numeric `Retry-After` when supplied and otherwise using exponential waits starting at 65 seconds.
- Writes a checkpoint after each successful coordinate, so later failures do not discard completed lookups.
- Adds `--resume` to reuse completed sites from an existing CSV/JSON output and continue with remaining coordinates.
- Serializes the `matches` field as JSON inside CSV for reliable resume parsing.
- Adds mocked tests for ArcGIS 429 retry and CSV serialization.

Usage after updating the local branch:

```powershell
py -3 -m unittest discover -s earthng -p "test_vegetation_ecoregion_audit.py"
py -3 earthng/vegetation_ecoregion_audit.py --format csv --output out/vegetation-ecoregions.csv --resume
```

A live query can still be delayed by the service's shared quota; retries are bounded (5 by default). No live ecoregion assignments are claimed until the output is successfully produced and reviewed. No Lua, game data, assets, registry, diagnostic mix or runtime behavior was changed.

## Phase 4 RESOLVE live ecoregion results (2026-12-16)

Recorded in detail in [PHASE4_RESOLVE_ECOREGION_RESULTS.md](vegetation/PHASE4_RESOLVE_ECOREGION_RESULTS.md).

### User-verified execution

- Local unit command: `py -3 -m unittest discover -s earthng -p "test_vegetation_ecoregion_audit.py"` — **4 tests passed (OK)**.
- Live command: `py -3 .\\earthng\\vegetation_ecoregion_audit.py --format csv --output out/vegetation-ecoregions.csv --resume`.
- All **12/12** points completed; **0** points lacked a terrestrial polygon.
- Sacramento encountered ArcGIS 429 and succeeded after retries at 65s and 130s.
- CSV was read locally with Import-Csv and the following results were reported by the user.

### Result summary

| Site | ECO_ID | ECO_NAME | BIOME_NAME | REALM |
|---|---:|---|---|---|
| Sacramento_CA | 385 | California Central Valley grasslands | Temperate Grasslands, Savannas & Shrublands | Nearctic |
| Santiago_CL | 596 | Chilean Matorral | Mediterranean Forests, Woodlands & Scrub | Neotropic |
| Reno_NV | 430 | Great Basin shrub steppe | Deserts & Xeric Shrublands | Nearctic |
| Las_Vegas_NV | 433 | Mojave desert | Deserts & Xeric Shrublands | Nearctic |
| Seattle_WA | 364 | Puget lowland forests | Temperate Conifer Forests | Nearctic |
| Vancouver_BC | 364 | Puget lowland forests | Temperate Conifer Forests | Nearctic |
| Spokane_WA | 361 | Northern Rockies conifer forests | Temperate Conifer Forests | Nearctic |
| Cape_Town_ZA | 90 | Renosterveld shrubland | Mediterranean Forests, Woodlands & Scrub | Afrotropic |
| Perth_AU | 206 | Southwest Australia woodlands | Mediterranean Forests, Woodlands & Scrub | Australasia |
| Riyadh_SA | 809 | Arabian desert | Deserts & Xeric Shrublands | Palearctic |
| Denpasar_ID | 230 | Eastern Java-Bali rain forests | Tropical & Subtropical Moist Broadleaf Forests | Indomalayan |
| Manaus_BR | 473 | Japurá-Solimões-Negro moist forests | Tropical & Subtropical Moist Broadleaf Forests | Neotropic |

There are **11 unique ECO_IDs across 12 points**; Seattle and Vancouver share ECO_ID 364.

### Initial design implications (not implementation approval)

- Sacramento's sampled polygon is Central Valley grasslands; keep this distinct from climate classification and do not infer a species palette from the label alone.
- Reno (Great Basin shrub steppe) and Las Vegas (Mojave desert) are distinct ecoregions despite sharing the broad deserts/xeric-shrublands biome.
- Seattle/Vancouver share Puget lowland forests; Spokane maps to Northern Rockies conifer forests. Investigate coastal/interior distinctions, but do not generalize boundaries from one point each.
- Santiago, Cape Town and Perth share a broad Mediterranean biome category but have distinct ecoregions/realms; do not treat that biome as a shared species list.
- Denpasar and Manaus share a broad tropical moist-forest biome but have different ecoregions/realms; avoid a universal tropical species palette.
- Riyadh's Arabian desert should not inherit Mojave/Great Basin species assumptions by default.

RESOLVE is an ecoregion geography reference, not a species-range database. These 12 point samples are diagnostic, not global coverage. Exact climate-bin reconciliation, neighbourhood sensitivity, botanical evidence and registry matching remain outstanding. No Lua, game assets, registry contents, runtime behavior or generator rules were changed. No Phase 7 implementation is authorized.

### Next work

Build a comparison matrix combining these RESOLVE results, exact in-game EKG1 climate samples, and current selector outcomes; then perform neighbourhood sensitivity checks and prepare evidence-backed Phase 5 ecological community candidates. Preserve the current working vegetation diagnostic unchanged.


## Phase 4 RESOLVE-to-selector crosswalk (2026-12-16)

Completed a documentation-only crosswalk of the 12 user-run RESOLVE 2017 point results against the existing Phase 4 coordinate selector matrix and spawn-path audit.

- New report: `docs/vegetation/PHASE4_ECOREGION_SELECTOR_CROSSWALK.md`.
- Reviewed branch baseline: `c753714ba600de57084ed1585cc9980914c33bac`.
- The report records per-point ecoregion/biome/realm, current selector path, confirmed gaps, uncertainties and Phase 5 research priorities.
- Key cases: Sacramento grassland ecoregion vs. broad Mediterranean climate selector; Seattle/Vancouver shared ecoregion but different climate-gated paths; Spokane's conifer-forest ecoregion vs. BSk steppe selector; Perth's canopy-only Australia override; Cape Town/Chile and Bali/Amazon regional distinctions hidden by broad climate groups.
- These are design findings, not proof of exact in-game output or native species composition. Exact EKG1 samples, neighborhood review, elevation/landform, Flora Pack availability and botanical range evidence remain outstanding.
- No Lua source, runtime behavior, game asset/archive, climate data, Registry record, temporary diagnostic, branch history or existing selector was changed.
- Phase 5 may proceed as documentation/research only. Phase 6 integration design and explicit approval remain required before any Phase 7 generator implementation.



## Phase 4 EKG1 climate matrix results (2026-12-16)

Recorded the successful user-side climate block build and 300-sample neighbourhood audit in [PHASE4_EKG1_CLIMATE_MATRIX_RESULTS.md](vegetation/PHASE4_EKG1_CLIMATE_MATRIX_RESULTS.md).

- The user installed the missing Python raster dependency, then ran `earthng/build_climate.py`: source archive downloaded (one read timeout recovered by resume), 464 EKG1 blocks generated, total reported size 167,043 kB, and `index.txt` verified.
- The user ran `vegetation_geo_audit.py` for 12 centres, radius 2, 1 km spacing: 300 samples, 10 base pixels with class 0.
- Regional distributions: Sacramento Csa 25/25; Santiago BSk 18 + Csa 7; Reno BSk 18 + Csa 7; Las Vegas BWh 25/25; Seattle Csb 25/25; Vancouver Cfb 25/25; Spokane Dsa 25/25; Cape Town Csb 25/25; Perth Csa 25/25; Riyadh BWh 25/25; Denpasar Am 25/25; Manaus Af 25/25.
- The 10 base-class-zero samples occur in Seattle (6), Vancouver (2) and Cape Town (2). Base class zero is not equivalent to a missing final classification: dither/regional fallback can resolve a nearby nonzero class. A Seattle sample was directly verified as base 0 -> dithered/regional Csb (class 9).
- Python csv.DictReader verified the CSV structure: 25 Seattle rows, no blank offset values and one true centre row. The apparent blank y offsets were a PowerShell Import-Csv display/parsing issue; casting blank strings to [double] zero also caused the earlier false multi-centre result. No CSV source correction was needed.
- The report reconciles the neighbourhood screen with the 12 RESOLVE point labels and records selector implications, Phase 5 research priorities and methodological limits.
- The 5x5 samples are spatially correlated; EKG1 source cells are about 1.85 km. The utility does not reproduce the generator's 100 m cache-centre/map transform, all runtime spawn conditions, terrain/habitat or final model selection. No native species palette or in-game correctness is established.
- The earlier run against the absent climate directory (300 base zeros) is invalid and superseded by the successful build/run.
- Documentation only. No Lua, runtime, archives/assets, registry, temporary diagnostic mix, branch history or selector behavior changed. Phase 6 design and explicit approval remain prerequisites before Phase 7 implementation.


## Phase 5 PNW and Northern Rockies ecological communities (2026-12-16)

Added the first Phase 5 research note: [PHASE5_PNW_NORTHERN_ROCKIES_COMMUNITIES.md](vegetation/PHASE5_PNW_NORTHERN_ROCKIES_COMMUNITIES.md).

- Reviewed authoritative USFS, USGS/USNVC, USDA NRCS and Northern Rockies ecosystem references for coastal rainforest, inland dry mixed-conifer/ponderosa woodland, Northern Rockies montane wet mixed-conifer and subalpine spruce-fir communities.
- Reconciled the research with the Phase 4 Seattle (Puget lowland forests, Csb), Vancouver (same RESOLVE ECO_ID, Cfb) and Spokane (Northern Rockies conifer forests, Dsa) point/neighbourhood results.
- Compared candidate taxa with the 189 tree-role records in the Phase 3 registry. Douglas-fir, aspen, poplar, juniper and generic redwood family hints exist, but key regional taxa such as western hemlock, Sitka spruce, western redcedar, ponderosa pine, western larch, grand fir, Engelmann spruce and subalpine fir have no explicitly named tree-family group in the current registry.
- Registry family hints remain filename/path-derived. Aspen/birch naming conflict and redwood ambiguity remain unresolved; no taxonomic or ecological registry fields were populated.
- Main finding: keep maritime coastal, inland dry mixed-conifer/woodland and Northern Rockies montane/subalpine contexts distinct. Climate group and one ecoregion point are insufficient to select species or elevation communities.
- Documentation only. No Lua/runtime, selector, model/archive, registry record, temporary diagnostic mix or branch history changed. Phase 6 integration design and separate explicit approval remain prerequisites before Phase 7 implementation.


## Phase 5 California Central Valley ecological communities (2026-12-16)

Added `docs/vegetation/PHASE5_CALIFORNIA_CENTRAL_VALLEY_COMMUNITIES.md`.

- Reviewed the Sacramento Phase 4 point: RESOLVE ECO_ID 385 (California Central Valley grasslands), Temperate Grasslands, Savannas & Shrublands / Nearctic; EKG1 neighbourhood Csa 25/25.
- Cross-checked the existing selector crosswalk: current `west=true` + broad Mediterranean path selects western oak/pine/chaparral-oriented sets and Pacific turf. This does not resolve Central Valley grassland, riparian or vernal-pool communities.
- Researched six distinct candidate profiles: Central Valley grassland, valley-oak savanna, blue-oak/foothill-pine woodland, valley-foothill riparian forest, vernal pools/seasonal wetlands, and managed urban/agricultural planting.
- Distinguished native perennial grassland remnants from modern annual-grass-dominated valley grasslands; separated valley-floor communities from foothill woodland; described riparian terrace gradients and ephemeral vernal-pool hydrology.
- Cross-checked the 492-record Phase 3 registry. Generic oak records and three poplar tree records are only visual/name hints; no verified Valley Oak, Blue Oak or Fremont Cottonwood asset identity is established. No clearly named willow, sycamore, alder or ash tree family was identified in the reviewed registry. Generic grass/groundcover records do not establish native grass or vernal-pool taxa.
- Proposed a research-level selection contract using ecoregion, exact climate, habitat/landform, independent vegetation layers, technical/visual validation, explicit fallbacks and coordinate-seeded variation. No numeric weights were invented.
- No registry taxonomy/ecology fields, Lua, generator rules, runtime behavior, assets, climate data, temporary diagnostic mix or branch history were changed. No in-game result is claimed.
- Phase 6 integration design and separate explicit approval remain prerequisites before Phase 7 implementation.



## Phase 5 California Central Valley asset shortlist (2026-12-16)

Added `docs/vegetation/PHASE5_CALIFORNIA_CENTRAL_VALLEY_ASSET_REVIEW.md`.

- Cross-checked the 20261216_111643 asset inventory, unique model-path list, reviewed model roles and Phase 2 static model validation.
- Validation summary: 740 models checked, 725 verified, 15 warning. This is static DAE/index validation only, not a render/visual, material, LOD, scale, pivot, collision or runtime-performance approval.
- First visual-inspection queue: generic oak large variants and West Coast oak variants; three poplar models as riparian silhouette candidates only; generic long/short/dry grass; roadside grass assembly; generic shrub.
- Conditional candidates: Utah juniper forms for dry foothill contexts only; Eucalyptus tall only for managed/ornamental planting, not native wild communities.
- Explicitly excluded from automatic Central Valley native palette: cork oak and holm oak (Mediterranean), redwood forms (identity and habitat mismatch), aspen forms (birch/aspen path conflict and not a cottonwood substitute), plus group, forest, LOD, wall/overhang, deadwood and support geometry from normal single-instance pools.
- No visual approval is claimed because no mesh render or in-game screenshots were available in this pass. The new note defines a repeatable screenshot review protocol.
- No Lua, generator, flora, biome, runtime selector, spawn weight, registry taxonomy/ecology field, asset or diagnostic mix was changed.



## Phase 5 forest-placement evidence follow-up (2026-12-16)

Extended `docs/vegetation/PHASE5_CALIFORNIA_CENTRAL_VALLEY_ASSET_REVIEW.md` with Phase 2 forest-definition and managed-item evidence.

- Confirmed resolved `.forest4.json` references for `s_poplar_large_01/02/03` in Automation Test Track and Snowy Mountain; snapshot records 436 placements across those definitions. This confirms engine placement metadata, not Fremont cottonwood identity.
- Confirmed resolved managed-item/forest references for oak large and oak bush variants, generic bushes, Utah juniper forms, and West Coast USA eucalyptus.
- Found stale/unresolved managed-item references `tree_poplar_a/b` pointing to missing `poplar_a.dae` / `poplar_b.dae` paths in the scanned archive set. Do not select these IDs; the three `s_poplar_large_0x` paths are the resolved candidates.
- Clarified that forest-definition resolution is not species identification, ecological suitability, full material dependency resolution, or a valid EarthNG spawn weight.
- Material dependency review contains `UNRESOLVED_BY_INDEX` and `BASENAME_ONLY` statuses; these are scanner-level findings and do not prove runtime absence.
- Confirmed repository has no stock-vegetation preview renders. The scanner indexes DAE/CDAE paths without reading geometry; Phase 2 checks static mesh structure but does not render. Future ambiguous IDs need an in-game/model-viewer screenshot for visual identification.
- No Lua, generator, flora, runtime selector, spawn weight, registry taxonomy/ecology, asset, or diagnostic mix was modified.



## Phase 5 broader asset coverage follow-up (2026-12-16)

Extended `docs/vegetation/PHASE5_CALIFORNIA_CENTRAL_VALLEY_ASSET_REVIEW.md` after a second pass over the complete unique model-path inventory and forest-reference validation.

- No indexed willow, Fremont cottonwood, sycamore, alder or ash family was found in the scanned tree/shrub/groundcover inventory. Treat this as a snapshot coverage gap, not proof that no such asset exists anywhere in game content.
- Added West Coast USA oak variants as additional visual-review candidates; distant oak remains LOD-only.
- Identified radiata pine variants with resolved West Coast USA forest metadata, but kept them out of the Central Valley native palette; at most they are conditional managed/coastal planting assets.
- Kept Utah juniper restricted to conditional dry-foothill review, not valley-floor placement.
- Flagged `grassclump_large.dae` as a shape/placement-semantics question rather than assuming it is a normal grass tuft.
- Reconfirmed that indexed paths and forest definitions do not provide visual approval or species identity. No screenshots were available and no runtime or registry data was changed.



## Phase 5 candidate mesh-validation follow-up (2026-12-16)

Cross-checked the Central Valley visual shortlist against Phase 2 `models_validation.csv` and geometry warnings.

- Oak large A/C and oak bush A/B/C, the three resolved poplar variants, generic bushes, green/dry grass candidates, roadside grass, grassclump, juniper, radiata pine and eucalyptus are marked `verified` in the relevant static model-validation rows.
- Canonical oak large B is marked `warning` for two degenerate/repeated-vertex triangles; its level copies also contain repeated-vertex warnings. Kept it as a lower-priority visual candidate, not an assumed runtime failure.
- Clarified that static `verified` is not visual, material, scale, placement, performance or botanical approval.
- No runtime or registry data was modified.



## Phase 5 material dependency audit follow-up (2026-12-16)

Extended `docs/vegetation/PHASE5_CALIFORNIA_CENTRAL_VALLEY_ASSET_REVIEW.md` with a deeper comparison of reviewed material dependencies and raw archive texture inventory.

- Corrected the initial interpretation that candidate material textures were broadly missing. Material references commonly use `.png` paths while the scanned archive inventory stores corresponding same-stem `.dds` entries.
- For candidate-related dependency rows, 1,182 of 1,222 rows match a scanned archive texture after normalizing `.png` to `.dds`; these rows cover 285 distinct archived texture paths.
- 40 rows / 11 distinct references remain unmatched by that check, including a few West Coast oak/conifer-specific references and merged-foliage variants.
- Recorded the correct status as archive counterpart found, runtime mapping unverified. The static inventory cannot prove that BeamNG resolves the reference to the DDS file or that the material renders correctly.
- No code, runtime selector, spawn weights, registry taxonomy/ecology, assets or diagnostic mix changed.



## Phase 5 unmatched texture reference triage (2026-12-16)

Reviewed all 11 unique candidate-filtered texture references (40 repeated dependency rows) that remained unmatched after `.png` → `.dds` normalization. None has an exact basename match in the scanned texture inventory.

- 2 oak merged-foliage references occur in broad `trees_oak/main.materials.json` catalogs across several levels. The inventory does not tie them to the exact generic oak large DAE shortlist.
- 5 Italy merged-foliage / cork-oak references belong to Mediterranean library catalogs and are outside the Central Valley candidate shortlist.
- 4 West Coast oak-bark / Douglas-fir trunk references occur in the shared WCU `trees_conifer/main.materials.json` catalog. They cannot be attributed to radiata pine or separate oak DAE candidates without per-model material binding evidence.
- Clarified that the scanner associates dependencies with material catalog files, not individual DAE meshes. The unresolved references are catalog-level findings, not confirmed missing dependencies of the candidate models.
- Next evidence required: inspect DAE material bindings or rendered candidates, then verify the exact material/texture resolution in BeamNG VFS. No runtime or registry data changed.



## Phase 5 per-model material binding audit gap (2026-12-16)

Inspected the inventory scanner and Phase 2 validator source after triaging the 11 unmatched texture references.

- The scanner indexes DAE/CDAE paths but does not read model geometry.
- The Phase 2 validator parses DAE geometry/index streams only; it does not extract COLLADA `library_materials`, `instance_material`, `bind_material` or target bindings.
- Existing dependency CSVs map texture references to material catalog files, not individual DAE models.
- Concluded that the 11 remaining references cannot be assigned to specific shortlist models from current CSV evidence. Added a read-only follow-up specification for a per-model DAE material-binding index and exact material-entry texture resolution. CDAE remains opaque absent a supported decoder; runtime rendering still requires in-game verification.
- Documentation only; no scanner/validator or runtime code changed.



## Phase 5 DAE material-binding audit utility (2026-12-16)

- Added `audit_beamng_dae_material_bindings.py` as a separate read-only utility. It reads the Phase 1 reviewed model inventory, scans DAE XML and material catalogs in content ZIPs without extraction, extracts COLLADA material bindings, and matches exact case-insensitive identifiers against BeamNG `name` / `mapTo` fields.
- Outputs per-binding CSV and JSON summary; preserves unmatched/ambiguous results. CDAE is skipped and reported as a limitation.
- Added `earthng/test_dae_material_binding_audit.py` with unit tests for binding extraction, symbol-only fallback, no-material models, catalog texture collection and exact matching.
- Existing Phase 2 validator, scanner, Lua, generator, selector, spawn weights, registry and runtime behavior remain unchanged.
- GitHub Actions unit test run is the next verification gate; no local BeamNG archive scan has been run from this environment.


## Phase 5 DAE material audit matching correction (2026-12-16)

The user's local full-game archive search found material definitions that the first analyzer version had missed: keyed generibush_leaves entries, shared leaves_thin / leaves_strong entries, and the global ColorEffectR27G177B88 entry. The cause was limited catalog parsing and exact-only COLLADA identifier matching.

- Updated catalog parsing to recognize material-shaped JSON objects keyed by their material name.
- Added exact-first matching plus conservative terminal suffix normalization for -material, -effect and underscore equivalents, including stacked suffixes.
- Added a match-method field and ambiguity assessment that treats identical definitions repeated across level archives as one logical definition while retaining their source rows; conflicting definitions remain ambiguous.
- Added unit-test cases for keyed catalog objects, normalized identifiers, exact-match priority, repeated suffixes and repeated identical definitions.
- The user must pull the branch and rerun the audit to obtain corrected counts. Test execution has not yet been confirmed in this environment.
- Runtime VFS resolution and rendered appearance remain unverified. No generator, Lua, selector, spawn weights, registry, assets or diagnostic mix changed.


## Phase 5 Great Basin, Mojave and Arabian arid communities (2026-12-17)

Added `docs/vegetation/PHASE5_GREAT_BASIN_MOJAVE_ARABIAN_COMMUNITIES.md`.

- Combined the Phase 4 Reno, Las Vegas and Riyadh evidence: RESOLVE ECO_IDs 430, 433 and 809; EKG1 neighbourhoods BSk/Csa mixed for Reno, BWh uniform for Las Vegas and Riyadh.
- Designed separate candidate structures for Great Basin sagebrush steppe / salt-desert shrub / pinyon-juniper woodland; Mojave creosote-bursage scrub / Joshua-tree woodland / montane transitions; and Arabian gravel desert / wadis / sand desert.
- Explicitly separated wild vegetation from oasis, irrigated and urban date-palm planting. The current generic palm eligibility rule is not a native-range or species identity check.
- Cross-checked the existing registry evidence conservatively: Utah juniper, generic bush, dry-grass and palm forms remain visual/structural candidates only; key native arid forms such as sagebrush, pinyon, creosote, bursage, Joshua tree, acacia, tamarisk, saltbush and desert grasses remain unverified coverage gaps.
- Recorded the Reno neighbourhood mix as a boundary/context issue requiring more points and terrain/elevation evidence.
- This is documentation/research only. No registry taxonomy/ecology, Lua, generator, selectors, spawn weights, assets, runtime behavior, diagnostic mix or branch history changed. Phase 6 integration design and explicit approval remain prerequisites before Phase 7.



## Phase 5 Southwest Australia, Cape Floristic Region and Chilean Matorral (2026-12-17)

Added `docs/vegetation/PHASE5_SOUTHWEST_AUSTRALIA_CAPE_CHILE_COMMUNITIES.md`.

- Combined the Phase 4 RESOLVE/selector context with EKG1 neighbourhoods: Perth Csa 25/25, Cape Town Csb 25/25, and Santiago BSk 18 / Csa 7.
- Separated Southwest Australia into jarrah-marri forest/woodland, kwongan heath, mallee woodland/shrubland and saline woodland transitions. Recorded that the current eucalyptus canopy branch does not resolve shrub/groundcover composition or mallee growth form.
- Separated Cape fynbos, renosterveld, strandveld, succulent Karoo transitions and fire-protected indigenous forest pockets. Documented soil and structural differences; generic Mediterranean chaparral is not an ecological substitute.
- Separated Chilean sclerophyllous woodland, matorral scrub, espinal thorn savanna and higher-elevation transitions. Kept Santiago's exact runtime climate class unresolved pending sampling of the generated climate binary at generator cache-centre coordinates.
- Cross-checked the reviewed asset shortlist conservatively: eucalyptus, radiata pine, generic bush, grasses, oak/beech and palms remain structural/managed candidates only; no native species identity was promoted.
- This is documentation/research only. No registry ecology, Lua, generator, selectors, spawn weights, assets, runtime behavior or diagnostic mix changed. Phase 6 integration design and explicit approval remain prerequisites before Phase 7.



## Phase 5 Indomalayan and Neotropical tropical communities (2026-12-17)

Added `docs/vegetation/PHASE5_TROPICAL_INDOMALAYAN_NEOTROPICAL_COMMUNITIES.md`.

- Combined Phase 4 evidence for Denpasar (RESOLVE ECO_ID 230; Indomalayan; EKG1 Am 25/25) and Manaus (ECO_ID 473; Neotropical; EKG1 Af 25/25).
- Separated eastern Java-Bali seasonal moist-deciduous and semi-evergreen lowland forest, with limestone and montane transitions retained as habitat refinements. Explicitly avoided assuming a generic equatorial dipterocarp-dominated palette.
- Separated Central Amazon terra-firme upland forest, white-water várzea, black-water igapó and localized white-sand campina/campinarana.
- Recorded the key selector gaps: broad rainforest climate does not resolve biogeographic realm, Bali dry-season structure, Amazon flood-water type, white-sand soils or urban/managed planting.
- Kept all botanical names as literature-derived research candidates, not approved BeamNG model identities. Existing generic tropical, broadleaf, palm, shrub and grass assets require exact-path, forest-definition, material and visual checks before any assignment.
- Documentation/research only. No registry ecology, Lua, generator, selectors, spawn weights, assets, runtime behavior, diagnostic mix or branch history changed. Phase 6 integration design and separate explicit approval remain prerequisites before Phase 7.


## Phase 5 cross-region community matrix and asset coverage synthesis (2026-12-17)

Added `docs/vegetation/PHASE5_CROSS_REGION_COMMUNITY_MATRIX.md`.

- Consolidated all 12 Phase 4 reference points: Seattle, Vancouver, Spokane, Sacramento, Reno, Las Vegas, Cape Town, Perth, Santiago, Riyadh, Denpasar and Manaus.
- Joined RESOLVE ecoregion/realm, EKG1 5x5 climate evidence, Phase 5 candidate communities and the current selector gaps without treating any one layer as a species-range or habitat map.
- Added a cross-community structural matrix covering coastal/inland conifers, grassland/savanna, riparian/floodplain, seasonal wetlands, dry shrub-steppe, hot desert, Mediterranean sclerophyll/heath, tropical seasonal/evergreen forest, edaphic specialists and managed plantings.
- Consolidated the reviewed asset coverage gaps and introduced explicit evidence vocabulary: inventory candidate, static verified, metadata resolved, material-binding audited, visual proxy candidate/approved proxy, species verified and runtime verified.
- Recorded future-system design rules for habitat-first selection, separate wild/managed paths, independent vegetation layers, density/structure, conservative fallbacks, near/far consistency and optional Flora Pack behavior.
- Phase 5 synthesis is complete for the current 12-point research set, but asset visual review, tropical candidate audit, habitat layers and exact runtime climate/cache-centre validation remain open. This is documentation only; no registry ecology, Lua, generator, selectors, spawn weights, assets, runtime behavior or diagnostic mix changed. Phase 6 proposal and explicit approval remain prerequisites before Phase 7.


## Phase 6 integration design submitted (2026-12-17)

Created `docs/vegetation/PHASE6_VEGETATION_INTEGRATION_DESIGN.md`.

- Design commit: `c934f47c93c0db97030d0f9aba2cd096d93f6fc9`.
- Scope: documentation/design only. No runtime source, registry metadata, assets, archives, diagnostic mix or generation behavior changed.
- The design is grounded in the current branch implementations of `biome.lua`, `flora.lua`, `generator.lua`, `turf.lua`, `detail.lua` and `world.lua`, plus the Phase 4 spawn-path and selector audits and Phase 5 cross-region community matrix.
- Defines a two-stage place-context/community resolver, habitat and land-use dimensions, separate ecological identity vs visual proxy records, and layer-specific selection.
- Maps existing natural forest, Flora stand, climate sets, shrub/dry plants, wetland/riparian, town, park, garden/orchard, OSM point/row, roadside, turf, detail-cell, far/LOD and editor-authored paths.
- Lists exact stock VFS candidate paths currently referenced by the runtime source, with conservative evidence labels. It does not claim that every candidate is visually approved or species-verified; exact-path joins to the latest Phase 2 validator report remain required.
- Defines Flora Pack present/absent behavior and a role-safe fallback ladder.
- Specifies near/far/LOD and GroundCover/detail-cell consistency, deterministic placement identity, staged Phase 7 file plan, migration, automated/in-game tests and rollback.
- Records unresolved habitat-data, taxonomic, asset-coverage, registry-source-of-truth and far-representation questions.

### Phase 6 approval status

**Superseded by the approval record below.** The user explicitly approved the Phase 6 design on 2026-12-17 and authorized staged Phase 7 work. The current three-group diagnostic mix remains intact; runtime integration remains gated by the staged plan.



## Phase 6 approved; Phase 7 first isolated resolver slice (2026-12-17)

The user explicitly approved continuing with the Phase 6 integration proposal. Phase 7 is authorized in staged increments; this does not authorize an all-at-once generator rewrite.

Added:
- `mod/lua/ge/extensions/e2r/vegetation_context.lua` — isolated, data-source-agnostic context normalization and exact community/habitat resolver contract.
- `earthng/test_vegetation_context.py` — LuaJIT-backed contract tests for unknown context, missing habitat, exact match, ecoregion mismatch, wild/managed/OSM separation, authored overrides and no cross-role fallback.

Commits:
- Resolver: `81faeadb04d88f574be918cfab670a67e9df4ea8`.
- Tests: `077aecb3bc538850ef3f54b8a774cc67e8688f4e`.

Safety / implementation status:
- Resolver is not loaded by runtime modules and does not change any current spawn path.
- It deliberately does not infer a community from climate class, ecoregion ID or city/reference point alone. It requires explicit community and habitat keys, and checks optional ecoregion and land-use constraints.
- Layer lookup returns only an explicitly defined role; no tree/shrub/palm cross-role fallback.
- No edits to `generator.lua`, `flora.lua`, `biome.lua`, `turf.lua`, `detail.lua`, `world.lua`, runtime registry data or assets.
- The current three-group diagnostic mix remains untouched.
- GitHub Actions Tests workflows were observed starting for the resolver and test commits; results were still in progress at the time of this worklog entry. Do not claim a passing test run until the run for the final commit reports success.

Next: validate the new contract tests in CI, then add a conservative data registry with explicit evidence and resolver unit coverage. Only after that should a disabled-by-default context-generation seam be considered. Runtime spawn routing remains staged and must preserve the existing selector fallback.



## Phase 7 conservative community registry (2026-12-17)

Added the first static registry layer and its integrity tests.

Files:
- `mod/lua/ge/extensions/e2r/vegetation_registry.lua`
- `earthng/test_vegetation_registry.py`
- `docs/vegetation/PHASE7_COMMUNITY_REGISTRY.md`

Commits:
- Registry: `bd3a3d6002a276b4afc6d5281f342ca0ad24bb0b`.
- Tests: `8a9e73769dc1db5119dc806ae56b749b7c7003b3`.
- Phase 7 registry note: `8bb0b09a647ca9f23de1e22d97d2e0b0eabb4fd0`.

Registry contract:
- 11 distinct regional community profiles cover the 12 Phase 4 reference points; Seattle and Vancouver share Puget ECO_ID 364 while retaining explicit habitat and climate as separate inputs.
- Each profile has a realm, broad biome key, reference ecoregion constraint, explicit habitat allow-list and wild-only land-use scope.
- Layer records are policy-only role placeholders. No density, spawn weights, species, asset paths, visual proxy or taxon-to-mesh assignment is supplied.
- Managed planting is not routed through wild profiles. Towns, parks, gardens, orchards, roadsides and OSM-mapped vegetation remain separate origins.
- The registry is not imported by runtime modules and does not change any spawn path.

Tests cover profile count and metadata, wild-only scope, policy-only layer records, exact community/habitat resolution, ecoregion mismatch, no inference from climate/ecoregion alone and managed-origin rejection.

CI:
- GitHub Actions run `49955460309` for the registry test commit was observed in `in_progress`.
- Earlier resolver/test runs `49955034590` and `49955030090` also remained `in_progress` at the last status check.
- No passing CI claim is made. Wait for the final branch commit's workflow result before treating the slice as verified.

Safety:
- No edits to `generator.lua`, `flora.lua`, `biome.lua`, `turf.lua`, `detail.lua`, `world.lua`, existing runtime registry data, assets or archives.
- The current three-group diagnostic mix remains untouched.
- No automatic habitat classifier or disabled runtime seam has been added.

Next: inspect CI results, correct any test failures, then review the registry vocabulary and prepare a disabled-by-default caller seam only after the registry contract is stable. Preserve the existing selector fallback and do not assign stock models without exact-path evidence and visual review.


## Phase 7 dev-module manifest correction (2026-12-17)

GitHub Actions exposed one existing repository invariant after adding the two isolated Lua modules: every file under `mod/lua/ge/extensions/e2r` must be classified in `earthng/dev/modules.py` for the developer reload loop. The full suite completed 2476 tests with exactly one failure in `test_dev_modules.ManifestTests.test_every_file_has_an_entry_and_every_entry_a_file`; the assertion listed `vegetation_context` and `vegetation_registry` as missing manifest entries. The resolver and registry-specific tests did not report failures.

Fixed in commit `882ed64fd89f71272669100877995299b7b7b1a0`: `vegetation_context` is classified as a normal module-table reload (`A`); `vegetation_registry` is classified as data-only (`DATA`). No runtime imports, spawn routing, generator, selector, assets or diagnostic mix changed. The commit triggers a fresh CI run; do not claim the correction is verified until that run completes successfully.



## Phase 7 resolver hardening: fail-closed land-use scope (2026-12-17)

A focused review found that wild-only registry profiles rejected explicit managed/mapped land use but previously allowed a missing land-use key to pass through. That was too permissive: absence of provenance must not silently mean wild vegetation.

Changed:
- `vegetation_context.resolve()` now returns `unresolved / missing_land_use` whenever a profile declares a `landUses` scope and the caller supplies no land-use key.
- Explicit incompatible values still return `land_use_mismatch`; explicit wild origins continue to resolve normally.
- Added LuaJIT-backed resolver and registry regression tests for missing land-use context.
- Updated the Phase 7 registry contract documentation to state the fail-closed rule.

Commits:
- Resolver: `007d461f48c86d38d065e6c84280688caf3baa9f`.
- Resolver regression test: `b9273cf66ed185b8f7e7fd43fb421aae9decbdac`.
- Registry regression test: `b1eb125253c0934a75d5dc7748eff3e1b5ce0062`.
- Registry documentation: `9100c72aa14d3c0e801e39359f3fd81d79098f3d`.

No runtime module imports, generator/spawn paths, asset assignments, diagnostic mix or existing selectors changed. Full local test suite was not run; focused checks are covered by the new tests and CI.

## Phase 7 runtime context-provider source audit (2026-12-17)

Added `docs/vegetation/PHASE7_CONTEXT_PROVIDER_AUDIT.md` in commit `6e45ae90cd87f16e434e6413104941af4337101f`.

Read-only audit of `generator.lua`, `biome.lua`, `flora.lua`, `vegetation_context.lua` and `vegetation_registry.lua` established:
- Runtime already has local mapped-area evidence via `lists.areas` / `coverAt`, including area kinds, original OSM tags, some forest structure tags, wetland tags, water geometry and WorldCover-origin cover areas.
- DEM-derived elevation and normals provide elevation/slope/aspect proxies; EKG1 provides climate; water/wetland polygons provide limited proximity evidence.
- These sources can refine local habitat, but do not establish global community identity, soil/geology/substrate, fire history or reliable wild-vs-managed status everywhere.
- The runtime has no global RESOLVE/ecoregion polygon or raster lookup. The 12 Phase 4 reference-point results are not a spatial classifier.
- OSM forest labels and WorldCover classes must not be treated as proof of wild vegetation or species identity. Ambiguous mapped cover remains `mapped`, not `wild`.

No runtime modules, generator/spawn paths, asset assignments, diagnostic mix or tests were changed.

Next: evaluate a distributable, versioned ecoregion spatial dataset and a compact runtime lookup (licence, resolution, edge behaviour, size and provenance). Only then implement a pure injected-data provider that returns explicit context or `unresolved`. Do not infer community from climate, longitude, city anchors or generic forest tags.

### Phase 7 ecoregion source evaluation (2026-12-17)

Extended `docs/vegetation/PHASE7_CONTEXT_PROVIDER_AUDIT.md` in commit `5ddbc9afa5d5aa04bc3104d3224e396e1ff1a4f5`.

Candidate regional boundary source: RESOLVE Ecoregions 2017:
- 846 global terrestrial ecoregions, 14 biomes and 8 realms.
- Required `ECO_ID`, `ECO_NAME`, `BIOME_NAME`, `REALM` attributes.
- CC BY 4.0, with attribution/citation required.
- Official ArcGIS FeatureServer provides polygon geometry in EPSG:4326 and GeoJSON/PBF query formats.
- Source includes some extremely complex polygons; multipart/split geometry and small-island preservation must be handled.

Recommendation: use the official source for a reproducible offline preprocessing pipeline and evaluate a compact tiled vector index rather than a live service dependency or coarse global raster. Preserve ECO_ID and validate all 12 Phase 4 anchors against both source and derived data. No runtime extraction, data asset, generator integration or spawn change has been made yet.

References:
- https://developers.google.com/earth-engine/datasets/catalog/RESOLVE_ECOREGIONS_2017
- https://services.arcgis.com/P3ePLMYs2RVChkJx/ArcGIS/rest/services/Resolve_Ecoregions/FeatureServer/0
- Dinerstein et al. (2017), BioScience 67(6), 534–545, DOI: 10.1093/biosci/bix014.

## Phase 7 CI correction: registry must be a literal data module (2026-12-17)

The previously pending CI run `49961028331` completed with 2476 tests and one failure:
- `test_dev_reload.RealFilesTests.test_every_swappable_module_has_one_table_line`
- `vegetation_registry.lua` was correctly classified as data-only (`DATA`) in `earthng/dev/modules.py`, but its source used `local M = {...}; return M`. The data-module invariant requires a literal returned table and no reloadable module table.

Fixed in commit `27e643ee5386de42618cf62e06492e9aedabf7ba`: the registry now returns its table literal directly. Registry content and resolver semantics are unchanged. No generator, spawn path, assets or diagnostic mix changed.

Run `49961390874` was still in progress at the time of this note and was started before this fix, so it may still report the same stale failure. The corrected commit requires its own CI result before this slice is considered verified.

### Phase 7 offline RESOLVE source fetcher (2026-12-17)

Added:
- `earthng/build_ecoregions.py` — build-time-only source fetcher for the official RESOLVE 2017 ArcGIS FeatureServer. Fetches object IDs, downloads original GeoJSON polygons in bounded batches, retries 429s, validates source attributes and coordinate ranges, and writes a metadata manifest with CC BY 4.0 attribution, citation, CRS, source version and SHA-256.
- `earthng/test_build_ecoregions.py` — offline tests for batching, split feature IDs, retry handling, geometry/schema validation, output manifest and the Rock and Ice sentinel.

The source has 846 terrestrial ecoregions plus an unclassified Rock and Ice polygon. The latter uses `ECO_ID=0`, `ECO_NAME=Rock and Ice`, `BIOME_NAME=N/A`, and may have no realm; the validator accepts zero only for this exact sentinel. It is not a vegetation community.

No live source download has been run yet, and no runtime index or Lua integration exists. Source geometry is preserved unsimplified. Next: let the targeted/full CI results verify the builder, then run one source extraction and measure exact feature counts, size, geometry validity and extraction reliability before designing a compact tiled representation.

Commits:
- Builder: `c6cce8acbdadc0c6ef61a3818bae05edd61894d8`.
- Patchable network dependencies: `acbde540392d50d789adbc3a51891a795dee8204`.
- Rock and Ice sentinel handling: `fc364383a387b4585a8363ff8c9e85f4da809fb1`.
- Builder tests: `456926bb9bbc5acbe4b37951297369f45ab063b9`, `4645df1c715bee654dc40f55e94dbbf0df42148d`.
- Audit update: `842d990e7379ec930d4ec5e0827f05667b1dda1c`.

### Phase 7 RESOLVE downloader hardening and live-source audit workflow (2026-12-17)

The ArcGIS layer schema was checked against the live service metadata. It exposes lowercase source attributes (`eco_id`, `eco_name`, `biome_name`, `realm`, `license`), so the downloader now requests all fields and normalizes source casing into stable canonical keys. Per-feature LICENSE is optional; the dataset-level CC BY 4.0 attribution/citation remain in the manifest.

The official service reports 847 features: 846 terrestrial ecoregions plus the separate Rock and Ice sentinel. This is not 847 terrestrial ecoregions.

The builder now uses Shapely to report invalid/empty polygon counts, total vertices, maximum vertices in one feature and WGS84 bounds, alongside exact GeoJSON byte size and SHA-256.

Added `.github/workflows/resolve-source-audit.yml` to run the live source extraction separately from the long unit-test suite. First extraction run: `49963749101` (still in progress at the time of this note). No actual source file size, geometry validity result or vertex count is claimed until that workflow completes.

Commits:
- Normalize ArcGIS source attributes: `f0c3547dda805f08ca1307da2524615cdca29487`.
- Test lowercase field normalization: `e06918c81624ae16e58bcb7745258134e38dbb55`.
- Geometry quality metrics: `b6e025e4ea40e3cdc6cb51fea9ddcf9bda905c9a`.
- Geometry metrics test: `84f49a8a3843ad00f76e8a68a0e39e624eaf0c8f`.
- Dedicated source audit workflow: `d6df876cf8887f8e411ba3d6c0b1d15686954f78`.
- Audit documentation: `d9f901b36b3d8e28fcc4783c6dc9802a985c43e9`.

No Lua runtime, generator, vegetation spawn path, asset mapping or diagnostic mix was changed.


### Phase 7 RESOLVE downloader: truncated-response recovery (2026-12-17)

The first live source audit (`49963749101`) failed during HTTP body reading, before geometry validation: ArcGIS closed a large response after 25,165,824 bytes while 55,433,634 additional bytes were expected (`http.client.IncompleteRead`).

Hardened the build-only downloader:
- Retry truncated response bodies with a bounded short delay.
- If the retry budget is exhausted for a multi-feature request, recursively split the object-ID batch and fetch smaller responses. A single-feature truncation remains a hard failure rather than silently dropping geometry.
- Reduced the default request batch size from 25 to 5; callers can still override it.
- Added offline tests for successful retry after truncation and adaptive batch splitting.
- Updated the Phase 7 source audit with the observed failure and recovery strategy.

Commits:
- Downloader recovery: `0d3a74a9e08f31df24bc41e33b36d39afb683747`.
- Retry/split regression tests: `19c459a12785d7ee13beb0a383946712803ade96`.
- Source audit documentation: `c50fecef6b04036469165e2081e251ca4d90b624`.

CI status at the time of this entry:
- Unit Tests run `49963749090` (#341) passed.
- Unit Tests `49963789117` (#342) and `49963823975` (#343) were still running.
- The failed source extraction must be rerun against the recovery commit. No source geometry metrics, extracted file or runtime index are claimed yet.

No runtime Lua, generator, vegetation spawn path, asset mapping or diagnostic mix changed. The downloader remains build-time-only.


### Phase 7 RESOLVE source extraction completed; artifact and anchor audit added (2026-12-17)

Live source audit run `49965252330` completed successfully. It extracted 847 source features (846 terrestrial ecoregions plus Rock and Ice sentinel), 847 unique ECO_ID values, 15,149,590 coordinate vertices and a 555 MB GeoJSON. Shapely reports 281 invalid polygon geometries and zero empty geometries. These are source-topology findings, not downloader failures; the original geometry is preserved unchanged.

The first workflow did not upload its output, so the 555 MB source existed only on the ephemeral runner. Added:
- `earthng/audit_ecoregion_source.py`: diagnoses invalidity reasons and checks the 12 Phase 4 anchor points against an STRtree. Invalid polygons are repaired in memory with `make_valid` for diagnostics only; source geometry is never rewritten.
- Updated `.github/workflows/resolve-source-audit.yml` to publish the original GeoJSON, metadata manifest and anchor report as a 14-day Actions artifact.

One full Unit Tests run (`49965274129`) failed in the newly added batch-splitting test. The implementation correctly makes one retry of the original request, then splits the batch; therefore the expected sleep list is `[5.0]`, not `[5.0, 5.0]`. Corrected the assertion in commit `e97ec18d5f0f1a7f906df4f9217a9ee1f0b46bc4`. Fresh CI is required to verify the correction and new source-audit workflow.

No runtime Lua, generator, spawn path, asset mapping or diagnostic mixture changed.


Follow-up hardening:
- The source audit builds STRtree over original source geometries and applies `make_valid` only to invalid candidates returned for the 12 anchor-point queries. This avoids repairing all 281 invalid geometries when only point membership is needed.
- Added an offline regression test for source invalidity reporting and anchor membership.
- Expanded the source-audit workflow path filter to rerun when the audit script or its test changes.
- Commits: `085ba488ec0b0f6b60e6627573332fa430e9d1c9`, `996b5c7b7a54fcaf0313f24668910134bd9bfab7`, `52e742191b0aaa09dbab4c3b0f5d79bb179ca955`.


## Phase 7 — offline ecoregion spatial index design

- Added `docs/vegetation/PHASE7_ECOREGION_SPATIAL_INDEX_DESIGN.md` (commit `9601510fc53075e578365ec1bc019ab2191eb308`).
- The design compares simplified vector polygons with coarse spatial buckets, a tiled ECO_ID raster, and a hybrid boundary fallback.
- It defines a source-audit gate, 100/250/500/1,000 m vector simplification experiments, 1/2/5 km raster experiments, accuracy/size/memory/latency metrics, a fail-closed offline lookup contract, and an offline in-game validation gate.
- No runtime provider, generator, asset assignment, spawn rule or diagnostic mix was changed.


## Phase 7 — context compatibility hardening

A review of the isolated context resolver and 11-profile registry found that profile realm/biome metadata was recorded but not checked when callers supplied those fields. The resolver now fails closed on explicit realm or biome conflicts. The Central Amazon registry realm label was normalized from `Neotropical` to the canonical RESOLVE value `Neotropic`. Added regression tests for realm mismatch, biome mismatch and canonical realm vocabulary.

Commits: `fda6003ed2997ee61498d2af6b87f19ad3a59f93`, `da3e6a817c261b7704dc088d3706c4160e30e8e3`, `6c04ea8ad6d582f3c15c6017abce854c081d0556`, `c7695cc9a2bff79192b6fe24306cdcba31a9903a`, `d8a4025f075e7eec28a1c2c59612b3325f229964`.


## Phase 7 — runtime performance contract (2026-12-17)

Added `docs/vegetation/PHASE7_PERFORMANCE_CONTRACT.md` (commit `97d0641a9e7498e01bb2df0da3ee715418b7dedf`). This formalizes the performance release gate: no 555 MB source parsing at runtime, no network access, no per-plant/per-vertex ecoregion lookup, one reusable tile/build-context result, bounded caches, default-off integration until A/B benchmarks pass. It requires in-game baseline comparisons for startup, tile-build median/p95, vegetation generation and memory; proposed acceptance ceiling is 2% regression for warm tile median/p95 and time-to-usable-world. These are thresholds, not measured claims. No runtime or generator code changed.


## Phase 7 — offline spatial index study (2026-12-17)

Added `docs/vegetation/PHASE7_ECOREGION_INDEX_STUDY.md` to compare tiled categorical raster, packed/simplified vector index, and hybrid raster-plus-boundary refinement. No representation is selected before inspecting the preserved source audit report and benchmarking identical source checksums. Required measurements include build time/memory, package size, decoded runtime memory, cold/warm LuaJIT lookup latency, boundary/anchor accuracy, antimeridian/island handling and deterministic rebuilds. No runtime changes.


## Phase 7 — first executable spatial-index prototype (2026-12-17)

Added a build-time coarse tiled candidate index:
- `earthng/build_ecoregion_index.py` builds deterministic 5-degree WGS84 tile buckets with shared feature metadata and per-tile candidate IDs.
- It does not duplicate the 555 MB polygon coordinate payload, simplify or repair source geometry, infer habitat, or make runtime/network calls.
- Antimeridian-spanning/world-scale bounding boxes are conservatively placed in a global candidate list to avoid false negatives from ordinary longitude tiling.
- Invalid geometries are reported by feature index and retained as candidates; the builder does not silently repair them.
- `candidates_at()` provides the coarse candidate lookup. Exact point-in-polygon validation still requires the source geometry and is intentionally a separate stage.

Added offline tests for local tile lookup, antimeridian fallback, invalid-geometry retention, deterministic output, atomic write and invalid input rejection.

Commits:
- Index builder: `5d425784c96bf0c45f55bdefe3ff38b473833748`.
- Tests: `52e5ec1617d4028d75185b958fb21e7244f96900`.

This is the first executable index prototype, not yet a runtime-ready dataset. It has not been benchmarked against the real RESOLVE source because the source audit artifact is still pending. No Lua runtime, generator, vegetation spawn path, asset assignment or diagnostic mixture changed.


## Phase 7 — RESOLVE source audit and real-source index benchmark (2026-12-17)

Downloaded and inspected artifact `resolve-ecoregions-source-and-audit` from workflow run `49967388843`. The preserved source has 847 features, 15,149,590 vertices and 555,137,604 bytes (SHA256 `05911d6b9108354c5a25a8153bbacd77a3d852b16597148ebc5ba6580e62bbc3`). Geometry audit reports 281 invalid features (211 nested shells, 70 ring self-intersections), zero empty geometries. Original GeoJSON remains unchanged. All 12 Phase 4 anchors matched exactly one expected ECO_ID; six matching source features were invalid and were handled in-memory for the audit only.

Benchmarked the real-source coarse index at 1°, 2°, 5° and 10°. Output sizes: 715,052 B; 234,059 B; 96,041 B; 73,103 B respectively. All four indexes retained the expected ECO_ID as a candidate at all 12 anchors. Candidate counts ranged 10–15 (1°), 11–16 (2°), 13–22 (5°), and 14–28 (10°). Build times were 10.4–12.9 seconds. Peak Python process RSS was about 3.0 GiB, dominated by loading/parsing the 555 MB GeoJSON and GEOS geometry work; this is a build-time tooling concern, not runtime memory. Do not ask the user to run this locally without addressing the memory cost.

Added:
- `earthng/benchmark_ecoregion_index.py` (commits `bfc5edc8d284082468c0bbb43571af320af38bb4`, `d81f0d07f26766a6ca0f5f5fd8044650135bc47e`).
- `docs/vegetation/PHASE7_RESOLVE_SOURCE_AND_INDEX_BENCHMARK.md` (commit `2306bec9e095dfee54eed2396802880f8026a5f6`).

Preliminary direction: 1° candidate buckets are the leading option (under 0.7 MiB, lowest anchor candidate counts); 2° remains a smaller-map alternative. No runtime format is finalized. Candidate buckets are not exact point-in-polygon, and the 12 anchors are not global proof. Next: design a separate reproducible geometry-preparation artifact with explicit invalid-topology policy and streaming/CI build, then validate exact point queries including boundaries, antimeridian and islands. No Lua runtime, generator, spawn path, asset assignment or diagnostic mixture changed.


## Phase 7 progress — invalid source geometry diagnostics (2026-12-17)

- Re-read the exact preserved RESOLVE GeoJSON with a streaming feature decoder; no source rewrite was performed.
- Targeted the five distinct invalid features that intersect the six invalid anchor hits (Seattle/Vancouver share ECO_ID 364).
- GEOS `make_valid` returned valid MultiPolygons for all five targeted features, with 4–492 polygon components and no non-polygon remnants in this sample.
- Repair area deltas are not uniformly trivial: planar longitude/latitude area changes ranged from about -0.0038 to -6.0769 degrees². These are diagnostic planar values, not geodesic area measurements.
- This is not a full audit of all 281 invalid geometries. No global repair policy or runtime geometry format is approved by these results. Blanket silent `make_valid` is explicitly rejected pending per-feature diagnostics and policy.
- Detailed results and the next policy gate: `docs/vegetation/PHASE7_RESOLVE_SOURCE_AND_INDEX_BENCHMARK.md`.
- CI run #49971759515 is still running at the time of this update; no outcome is claimed yet.


## Phase 7 progress — full terrestrial invalid-geometry audit (2026-12-17)

- CI run #49971759515 completed successfully: the full `python -m unittest discover -s earthng -p "test_*.py"` job passed. [Run details](https://github.com/Yoooooon666/earthng-plus/actions/runs/49971759515).
- A streaming audit processed all 280 invalid **terrestrial** RESOLVE features without loading the complete 555 MB FeatureCollection into one Python object and without modifying the source.
- GEOS `make_valid` produced valid polygonal output for all 280: 275 MultiPolygons and 5 Polygons; 47,474 polygon components total; no non-polygon remnants. The maximum was 5,311 components in ECO_ID 127. Eleven features exceed 1,000 components.
- Coverage changes are material: 79 features have planar lon/lat area delta below -1 degree²; 12 below -10 degree²; largest reduction -110.219970 degree² (ECO_ID 714). These are not geodesic areas.
- The 281st invalid source feature is the non-terrestrial Rock and Ice sentinel (feature index 205, ECO_ID 0). Its repair remains unprocessed and it must be excluded from vegetation assignment by policy, not treated as an ecoregion.
- Blanket production `make_valid` remains rejected. Runtime must not repair polygons. Exact-query representation must account for high component counts and large coverage changes before any runtime integration.
- Full metrics and policy gate: `docs/vegetation/PHASE7_RESOLVE_SOURCE_AND_INDEX_BENCHMARK.md`.


## Phase 7 progress — exact geometry codec design (2026-12-17)

- Added `docs/vegetation/PHASE7_EXACT_QUERY_GEOMETRY_CODEC_DESIGN.md`.
- The design separates immutable source provenance, coarse candidate lookup and exact polygon payload. It specifies offline-only runtime, fail-closed ambiguity, sentinel exclusion, explicit holes/islands/antimeridian/boundary semantics, streaming build, bounded decoded-feature cache and required LuaJIT/in-game measurements.
- Proposed prototype: signed integer microdegree coordinates with deterministic delta encoding and a feature-offset directory. This is a hypothesis to benchmark, not an approved runtime format. No Lua runtime code was added.
- Corrected audit detail: among 280 terrestrial invalid features, maximum repaired component count is **5,311** (ECO_ID 127); the previously cited 4,561 was the second-largest case. Rock and Ice sentinel remains excluded/unrepaired.
- CI #49971759515 passed in full. Documentation commits since that run may trigger another workflow; check the latest run before reporting current branch CI status.
- Next: implement a standalone streaming build/codec prototype and Python reference decoder; compare exact results against GEOS before any Lua or vegetation integration.


## Phase 7 progress — higher-precision codec prototype (2026-12-17)

- The first integer codec used microdegree coordinates and was found to reject source rings whose short edges collapse at that scale. It was not approved for production.
- Revised the standalone prototype to picodegree scaling (1e-12 degree), with varint-encoded integer deltas and IEEE-754 double bounding boxes. Absolute coordinates and worst-case longitude deltas remain below 2^53, the exact integer limit for LuaJIT's double-number representation.
- The encoder still fails closed if any edge, ring closure or ring area collapses after quantization. This does not yet prove every source feature is encodable; the full source sweep and byte-size/precision benchmark remain pending.
- Updated the 14 focused codec tests for sub-microdegree preservation and the new record header. No local execution is claimed in this step; GitHub Actions is the verification gate.
- No runtime Lua provider or generator integration. Next: verify current CI, then add a streaming source encoder that reports any rejected feature and produces deterministic per-feature records without loading the complete GeoJSON into memory.


## Phase 7 progress — streaming geometry codec audit harness (2026-12-17)

- Added `earthng/build_ecoregion_geometry.py`, a build-time streaming diagnostic that reads one GeoJSON Feature at a time, computes source SHA256, excludes ECO_ID 0, checks source validity and attempts integer-codec encoding without repairing or writing a runtime payload.
- Added focused tests for the streaming FeatureCollection reader, including tiny input chunks, top-level member ordering, nested non-feature keys, empty arrays and malformed/trailing data.
- The harness reports per-feature encoding failures and aggregate encoded byte counts. It intentionally does not publish an artifact: invalid topology policy and exact point-in-polygon semantics are still unresolved.
- The codec was revised from microdegree to picodegree (1e-12 degree) scaling; bounding boxes are stored as doubles. This is a more precise prototype, not yet validated across all source geometries or LuaJIT.
- No local test result is claimed here. GitHub Actions is running the new commits. The data-analysis/Python execution capability is temporarily unavailable in this session, so no full-source benchmark is claimed until it is available again.


## Phase 7 implementation checkpoint — restore regional selectors (2026-12-17)

The user explicitly authorized proceeding with implementation through the remaining vegetation work and requested one final consolidated verification pass rather than repeated manual test cycles.

- Retired the automatic global Pacific Northwest / Douglas-fir diagnostic override from `generator.lua` and `flora.lua`.
- The main generator now uses its existing climate and regional model sets; the Flora path no longer rewrites every canopy species to spruce or scans the PNW diagnostic model groups at startup.
- Removed the diagnostic-only coordinate-hash branch for roadside/OSM selection. Normal set selection is restored.
- The generic `static()` scene creation path remains untouched.
- The standalone context registry and RESOLVE geometry prototype remain disconnected from runtime. They are not sufficiently complete to make them mandatory dependencies.
- Separately optimized `earthng/ecoregion_geometry_codec.py` so feature bounds are calculated by streaming over coordinates rather than allocating a second full coordinate list.
- No BeamNG in-game result is claimed. Do not schedule another consolidated GitHub Actions run. Continue implementation without test runs; final runtime validation will be performed by the user in BeamNG, with fixes based on observed errors/logs.

This is a return from the temporary visual diagnostic to the existing regional/climate selection logic, not a claim that every global ecoregion has a species-accurate palette. Regions without supported species/model coverage continue to use the generator's existing stock fallback sets.


## Phase 7 continuation — retire dormant diagnostic code and align implementation roadmap (2026-12-17)

The user resumed implementation and explicitly prohibited test runs during the remaining development work. Do not launch full CI, unit suites, long validators or benchmarks. Only a genuinely targeted check expected to finish within 60 seconds is permitted, and it should be skipped if its duration is uncertain. Final runtime validation belongs to the user's BeamNG launch.

### Code change

- `mod/lua/ge/extensions/e2r/flora.lua`: removed the dormant `DEBUG_ALL_TREES_NORTHWEST` / `DEBUG_NORTHWEST_TREE_MODELS` loading branch, which could still have replaced every canopy species if its flag were re-enabled.
- Removed the dormant species-to-spruce redirect in `M.plant()`.
- `M.on()` now explicitly reflects only the Ukraine coverage polygon; it no longer references a retired global diagnostic switch.
- Normal Flora Pack manifest loading and per-species stock fallback remain unchanged.
- `generator.lua` was inspected for the retired diagnostic symbols: no `DEBUG_ALL_TREES_NORTHWEST`, `DEBUG_TREE_SETS`, `debugNorthwest`, or global PNW diagnostic strings remain. Existing `bio.zone()` caches zone answers by 100 m bin, and the world-zone selector is called from that existing path.

Commit: `7e9ba6aec975e7cdc86dcd548cca50fdc38d3d10`.

### Documentation alignment

- Updated `docs/vegetation/PHASE6_VEGETATION_INTEGRATION_DESIGN.md` to reflect Phase 7 approval, the retired diagnostic, current selector state, and implementation status of the context resolver and 11-profile registry.
- Updated `docs/vegetation/PHASE7_COMMUNITY_REGISTRY.md` to remove the obsolete instruction to run tests before continuing.
- Commits: `6274efbf444ffb286ac38d5088654a91ff6d2788`, `6bf17d73dd780512c7f8a3d98ae35eefd088d899`.

### Remaining implementation work

1. Build a compact offline exact ecoregion/habitat context source. The 1-degree candidate index is not exact point-in-polygon, and the picodegree geometry codec has not been validated against the complete source. The 555 MB GeoJSON must never be parsed at runtime; invalid geometries must not be silently repaired.
2. Connect the context resolver only after that source can provide stable context. Until then, keep it isolated and retain current climate/regional selectors as the safe fallback.
3. Promote exact-path stock assets to role-specific proxy pools only where the archive evidence supports the role. Do not claim native species identity from folder names or broad resemblance.
4. Integrate groundcover, wetland, shrub, deadwood and canopy roles without changing generic `static()` scene creation, Forest batching, or streaming ownership.
5. Update the install/runtime hand-off so the user can launch BeamNG and report real errors. No in-game result is claimed by this implementation session.

No tests, CI jobs, validators or benchmarks were run for this continuation.


### Phase 7 continuation — Puget lowland climate-gate correction (2026-12-17)

The Phase 5 matrix documented a concrete selector mismatch: Seattle and Vancouver share RESOLVE ECO_ID 364, but Seattle's Csb climate was excluded by the PNW flora gate while Vancouver's Cfb passed.

- Updated `flora.lua` `M.worldZone()` so the existing geographic PNW zone accepts Mediterranean-classified cells as well as temperate and boreal cells. This keeps the stock-backed Puget flora selector available in Seattle's Csb climate.
- Steppe-classified inland locations remain outside this branch, so Spokane does not inherit the Puget selector through this climate exception.
- This is a narrow correction to the existing regional selector, not a new ecoregion lookup or habitat classifier.
- Updated `docs/vegetation/PHASE5_CROSS_REGION_COMMUNITY_MATRIX.md` to record the corrected state.

Commits:
- Runtime selector: `30f113de30c4b1a5a903df4eb087a480cd0b152e`.
- Research matrix: `5e60d1d41985dd0428e6e09907353dcf2e56cc98`.

No tests, CI jobs, validators or benchmarks were run.


### Phase 7 continuation — constrain the Australian eucalyptus proxy (2026-12-17)

A focused source review found that `bio.species()` returned eucalyptus immediately whenever the coarse `p.australia` rectangle was true. That rectangle spans southern temperate areas as well as tropical north and arid interior, so the override bypassed the climate branches and could place eucalyptus in desert, steppe, savanna and rainforest canopy candidates.

- Moved the Australia proxy behind a climate/elevation guard: non-needle candidates only, in temperate climates or lowland Mediterranean climates below the same elevation threshold already used by the Mediterranean conifer branch.
- Desert/steppe and tropical groups now continue through their existing climate-specific selection paths.
- The change does not claim species identity (jarrah/marri/karri/mallee), soil suitability or local habitat classification.
- Updated `docs/vegetation/PHASE5_SOUTHWEST_AUSTRALIA_CAPE_CHILE_COMMUNITIES.md` with the corrected behavior and its limits.

Commits:
- Runtime selector: `2c63946c023983fb131bec62ec85c07e2ccc7977`.
- Regional research note: `1aa4689c002506c280ab1f3684e42c6e6830820f`.

No tests, CI jobs, validators or benchmarks were run.


### Phase 7 continuation — climate-gated beach palms (2026-12-17)

A focused review of the climate species selector found that every `kind == 'beach'` candidate was assigned either coconut or fan palm, regardless of the climate's `p.palms` eligibility. This could place fan palms on cold-coast beaches.

- Beach candidates now use a palm only when the biome climate record marks palms as eligible; otherwise the species selector returns nil and leaves the caller's existing fallback path in control.
- Settled-place palm selection already used the same `p.palms` eligibility and remains unchanged.
- Warm-climate beach behavior remains; no new native palm-range claim is introduced.

Commit: `9a14df8072f3ea7b1bbab14ec13003c5272e4db5`.

### Phase 7 selector hardening summary

The following narrow selector corrections are now committed:
- Puget lowland PNW flora remains eligible in Csb as well as Cfb.
- Australian eucalyptus is climate/elevation constrained and no longer overrides tropical or arid biome groups.
- Beach palms respect the climate's existing palm eligibility flag.

These are targeted corrections to existing selectors, not a global habitat classifier or a species-accurate world palette. No tests, CI jobs, validators or benchmarks were run.


### Phase 7 continuation — hemisphere-safe western proxy selection (2026-12-17)

A source review found that `biome.lua` defines `west` as longitude < -30°, which includes South America. `generator.lua` used that flag to choose California / western North American proxy sets (`oakWest`, `pineWest`, `chaparralWest`) in southern South America as well.

- `bio.species()` now derives `westernNorthAmerica = p.west and not p.south` and uses it for all six western-specific shrub/canopy choices in that function.
- `flora.lua` now excludes southern-hemisphere deserts from the Sonoran saguaro world zone. They retain the conservative generator fallback instead of receiving a North American desert profile.
- Regional research documentation now records the scope and limitations of these guards.

Commits:
- Generator selector: `91655099a5a65bd3ac8aebd71fa95bb42595d7a4` (follow-up initialization correction: `0b008542b578eca7bdf15ea236ca5651ebe97a23`).
- Flora desert gate: `1c36610dc2b9e62ea4f52886f9e9e1c32fda28f4`.
- Regional research note: `2748d32a1b00819dbe1342558517e1cfee448e22`.

This prevents a known North American proxy from leaking across hemispheres; it does not supply a Chilean, Atacama, Namib or other southern desert species palette. No tests, CI jobs, validators or benchmarks were run.


Follow-up to the hemisphere-safe selector change: `bio.open()` also used the longitude-only `p.west` flag to apply the American dry-steppe shrub-density bias. It now uses the same `westernNorthAmerica = west and not south` condition, so southern South American steppe no longer inherits the sagebrush-style density rule. Commit: `8c86a2c92d6be7683ac76d188ada4d409b0dc0f1`. No tests or CI were run.


### Phase 7 continuation — withhold realm-specific tropical palettes from climate-only global routing (2026-12-17)

The Flora world-zone profiles for rainforest and savanna contain region-specific taxa but were eligible through broad climate groups. The rainforest list includes Indo-Pacific/cultivated species (coconut, breadfruit, mango, etc.) and the savanna list is an African-leaning acacia/date-palm profile. Those are not defensible global palettes for Manaus, the Cerrado or other western-hemisphere tropical communities.

- `flora.lua` now withholds the rainforest world-zone profile globally until realm/community context is available.
- It withholds the savanna world-zone profile in the western hemisphere.
- Those locations retain the generator's generic climate structural fallback instead of being assigned a wrong region-specific species list.
- Updated the Phase 5 Indomalayan/Neotropical community note with the selector status and the remaining habitat/soil/hydrology gaps.

Commit:
- Runtime guard: `cc156acd0178964e47972a2a03191a1dc185a860`.
- Research note: `746566161a935e0362183f973af12b091af96a5f`.

No tests, CI jobs, validators or benchmarks were run.


### Phase 7 continuation — withhold Old World Mediterranean Flora Pack zone in the Southern Hemisphere (2026-12-17)

A focused review of `flora.lua` showed that `M.worldZone()` mapped every Mediterranean climate to the Flora Pack's `mediterranean` zone. That zone is explicitly weighted toward olive, stone pine and cypress. The climate group alone cannot justify applying this Old World species pool to Cape fynbos or Chilean matorral.

- Southern-hemisphere Mediterranean places now return no Flora Pack world zone.
- They retain the conservative generator climate fallback until region-specific Cape and Chile communities and suitable assets are available.
- This is a guard against a known wrong species pool, not a claim that the fallback is locally accurate.
- Updated the Phase 5 Southwest Australia/Cape/Chile research note.

Commits:
- Runtime guard: `20eadd5b0d53b1ff0d02209011683fbc64722d9c`.
- Research note: `d47dcbc7456761370ec187c53b53f200124daabd`.

No tests, CI jobs, validators or benchmarks were run.


Follow-up to the Southern Hemisphere flora guard: the same northern-European species-pool problem affected the Flora Pack's generic `temperate` world zone (oak, beech, maple, ash, linden, hornbeam, etc.). `M.worldZone()` now withholds both `temperate` and `mediterranean` world profiles south of the equator. Southern temperate regions such as Patagonia, Tasmania, New Zealand and southern African uplands retain the generic generator structural fallback until their own community profiles exist. Australia remains excluded by its existing regional guard. Runtime commit: `a5c2ba79ee32ab961c306a9200294e933bf47fc8`; research note: `45eeb3e255dcd809d44b2418c8dbdfa4429f2d0f`. No tests or CI were run.


### Phase 7 continuation — installed flora asset-role catalog (2026-12-17)

Reviewed the existing flora model resolver and the generator's actual vegetation paths. The runtime already has separate paths for forest undergrowth, ground herbs, deadwood and shoreline bank plants; however, the community registry's layer records are still policy-only and there was no shared API to inventory which declared flora species have usable models in the current VFS / optional pack.

Added to `mod/lua/ge/extensions/e2r/flora.lua`:

- `M.roleOf(species)`: stable placement-form classification (`canopy`, `canopy_conifer`, `shrub`, `herb`, `grass`, `reed`, `aquatic`, `vine`, `deadwood`).
- `M.availableByRole()`: returns sorted species lists only where the existing model resolver finds at least one installed model. This respects stock stand-ins, the optional Flora Pack manifest and actual VFS availability.
- The result is cached against the current model table and invalidated by `M.setManifest()`.

The API intentionally does not claim regional suitability. Asset availability is not native-range evidence; role classification is not habitat classification. No species palettes were fabricated for the 11 reference profiles, and no new spawn path was activated. The catalog is the safe bridge needed before evidence-backed layer palettes can be authored.

Commits:
- `415c0e89a3f4ac85e2c643124fee002df65674b3` — add role catalog.
- `5f0019e09b19c54fc6ba20206df6aa7e32d84e4a` — classify water lily as aquatic.
- `11f255b12d76219410e52c2efb0144646e65ed5e` — document catalog.

No tests, CI, validators or benchmarks were run.


Small API-hardening follow-up: `M.availableByRole()` now returns defensive copies of its cached role lists. A caller can sort, filter or annotate its result without mutating the module's internal cache for later callers. Commit: `0a590e7678e073f967e62780e42e104a008968fd`. No tests or CI were run.

The asset-role taxonomy was refined during manual review: heather is a dwarf shrub, not a grass, so it now falls through to the existing shrub metadata classification. Commit: `c8765db72788151a4208387904cf8efc5181506b`. No tests were run.

The Phase 7 registry note now crosswalks the catalog roles to the generator's actual spawn paths: stand canopy, forest undergrowth, small plants, shoreline bank plants, deadwood and the currently unwired vine category. It also records that there is no distinct subcanopy model role in the current species metadata; young growth is currently represented through shrub/undergrowth. This avoids pretending the registry can populate a layer the runtime does not separately implement. Documentation commit: `13990704e8704dd0da4ea34834ebf5e2380a83ee`. No tests or CI were run.


### Phase 7 continuation — role-to-layer crosswalk and taxonomy fixes (2026-12-17)

Extended the installed asset-role catalog in `flora.lua` with `M.availableLayerEntriesByRole()`. It exposes the actual optional-pack `M.LAYERS` entries grouped by placement role, including source layer name and authored weight, and includes only species for which the current model resolver finds an installed model. Results are sorted, defensively copied and cached against the current model table.

Manual review caught and corrected two taxonomy mistakes in the role API:
- The generic dead-tree species now has `dead = true` metadata and maps to `deadwood`.
- Heather maps to `shrub` for asset-role reporting, while its existing `herb` metadata is retained for ground-layer behavior.

No ecological palettes or spawn behavior were changed. The new API is an inventory crosswalk only; regional habitat evidence remains a separate requirement.

Commits:
- `5cc1745dab620c4820d48fc0748c9b35a190dcda` — correct deadwood and heather roles.
- `4e08a2a5d448db310f6fc26be0ba8564a4d72176` — expose installed layer entries by role.
- `b7fef70ed62c424df015beb54b98d086a84ac316` — document crosswalk.

No tests, CI, validators or benchmarks were run.

A further taxonomy pass separated the mossy-boulder model from woody dead material. It remains in the existing `deadwood` scatter placement list, but its asset role is now `ground_debris`; explicit species role overrides are evaluated before generic dead-material metadata. This keeps placement-path identity separate from physical asset form. Runtime commit: `bfce704ba9426bdac02adb554782cce0cbd81e15`; registry note: `deeb558d8aac8a0b1ffa8b33a7218557ee721a6f`. No tests or CI were run.

### Phase 7 continuation — young-tree subcanopy role (2026-12-17)

A manual review of the registry's declared roles found that it already includes `subcanopy`, but the flora asset-role catalog had no way to report young-tree forms under that role. Updated `M.roleOf()`: species metadata with an explicit `of` parent (the `*_young` variants) is now classified as `subcanopy` before the broad shrub flag. This is a role-catalog change only; it does not reroute placement, add a new spawn path, or alter weights.

The registry documentation now lists the role and explains the distinction between an asset classification and an actual generator placement path.

Commits:
- `71c1ef4b951764988b45306c18bada60e0089267` — classify parent-linked young-tree assets as subcanopy.
- `bf2308154b57f216da22e0165dc024a51966847f` — document the role.

No tests, CI, validators or benchmarks were run.


## 2026-12-17 — Phase 7 palette crosswalk

- Updated `vegetation_registry.lua` to schema version 2 and added optional profile palette metadata.
- Linked only `puget_maritime_forest` to the existing `flora.lua:pacific_northwest` zone, marked `partial_existing_flora_zone`. The reference deliberately avoids duplicating weights or pretending the zone is a complete native coastal palette.
- Scope excludes inferred wetland classification and complete coastal hemlock/cedar/fir representation. Other ten regional profiles remain unassigned because Phase 5 documents major asset/taxonomy gaps.
- Runtime remains unchanged: registry is not imported by the generator; no spawn path, density, weight or species pool was activated.
- No tests, validators, benchmarks, CI or game runs were performed, per current working policy.


- Follow-up: every profile now defaults to an explicit `palette.status = withheld` unless a reviewed existing palette link is supplied. This prevents a missing field from being mistaken for an approved empty or generic palette.

- Added `vegetation_context.palette(resolution)`: fail-closed access to palette metadata, including exact habitat scope checks and rejection of withheld/unknown statuses. It returns only the partial existing Flora-zone reference; no model pool or runtime spawn integration was added.

- Manual code review follow-up: simplified the palette habitat-scope check to an explicit array scan; no tests or runtime checks were run.


## 2026-12-17 — Northern Rockies and Central Valley candidate queues

- Added `candidate_review_required` metadata to the Northern Rockies and Central Valley registry profiles.
- Northern Rockies review keys: Douglas-fir, pine, spruce, fir, larch, aspen and black cottonwood. These are existing Flora model keys only; local native suitability, elevation/aspect and species-level identity are not asserted.
- Central Valley review keys: oak, poplar, willow, alder and aspen. Oak/valley oak identity and poplar/Fremont cottonwood identity remain unverified; grassland and seasonal wetland flora remain uncovered.
- Both candidate statuses are rejected by the existing palette accessor, so neither can be consumed as a spawn-ready palette. Runtime generation remains unchanged.
- No tests, validators, benchmarks, CI or game runs were performed.
- Tightened `vegetation_context.palette()` to return the explicit `palette_candidate_review_required` reason for review-only candidates; they remain unavailable to consumers.



## 2026-12-17 — Great Basin candidate review queue

- Added a review-only candidate record to `great_basin_shrub_steppe`: path-derived Utah juniper, generic bush and dry-grass asset families.
- Restricted the candidate scope to explicitly supplied `pinyon_juniper_woodland`; sagebrush-steppe, salt-desert shrub and montane shrubland remain excluded.
- Recorded that Utah juniper model identity is not taxonomically verified and that no reviewed stock asset confirms sagebrush, bitterbrush, shadscale, greasewood or singleleaf pinyon.
- The profile uses `candidate_review_required`, which the existing palette accessor rejects. No runtime generator or spawn behavior changed.
- No tests, validators, benchmarks, CI or game runs were performed.

Commits:
- `7898485d767bb2109f8a779aaea142d448ff6180` — add Great Basin candidate review queue.
- `a93b78ecb5f25c4d1cfd6a0c98ddb096bc24142a` — document Great Basin candidate review limits.



## 2026-12-17 — Mojave candidate review queue

- Added a review-only candidate record to `mojave_desert_scrub`: generic bush and dry-grass forms for low-scrub structure, plus the path-derived juniper family for montane-transition visual review only.
- Kept saline basins and Joshua-tree woodland outside candidate scope. Explicitly excluded creosote/bursage identity, saltbush/halophyte identity, Joshua tree/Mojave yucca/cactus identity, Sonoran saguaro assignment and juniper as low-desert canopy.
- The profile uses `candidate_review_required`, which the existing palette accessor rejects. No runtime generator or spawn behavior changed.
- No tests, validators, benchmarks, CI or game runs were performed.

Commits:
- `6d1e8d92fee7471e833c20a033611500a55db795` — add Mojave candidate review queue.
- `9b7d331b2f5ff4cce5f9e2c76e98c353355dac17` — document Mojave candidate review limits.



## 2026-12-17 — Arabian desert candidate review queue

- Added a review-only candidate record to `arabian_desert_mosaic`: acacia, generic bush and dry-grass families for visual inspection in wadi/sand-desert contexts, plus date palm restricted to managed oasis/irrigated settlement.
- Explicitly withheld Vachellia/ghaf, Tamarix, Calligonum, Haloxylon and native desert-grass species identities; excluded date palm as wild desert canopy and fan palm as a date-palm substitute.
- Gravel/rock desert and southwest montane transition remain without candidate authorization. The profile uses `candidate_review_required`, which the existing palette accessor rejects.
- No runtime generator or spawn behavior changed. No tests, validators, benchmarks, CI or game runs were performed.

Commits:
- `27c21ab153e4eb9ddcd59625bb1b384ddc2b336c` — add Arabian desert candidate review queue.
- `1dbce6adc464e28b2071e92026fdbcdc9e393161` — document Arabian desert candidate review limits.



## 2026-12-17 — Cape Floristic candidate review queue

- Added a review-only candidate record to `cape_floristic_mosaic`: generic bush and dry-grass families for broad structure in fynbos, renosterveld and strandveld.
- Explicitly withheld Protea/Proteaceae, Erica, restio, renosterbos, Cape geophyte, strandveld succulent and Aizoaceae-rich succulent Karoo identities. Generic eucalyptus is excluded as a Cape native proxy.
- Succulent Karoo transition and indigenous forest pockets remain without candidate authorization. The profile uses `candidate_review_required`, which the existing palette accessor rejects.
- No runtime generator or spawn behavior changed. No tests, validators, benchmarks, CI or game runs were performed.

Commits:
- `8d9cca702e1b9e6b00564b96a5c3219eeb11cae8` — add Cape Floristic candidate review queue.
- `12c6a8c1d3e37162bc4e36ae730e56dda215f7c3` — document Cape Floristic candidate review limits.



## 2026-12-17 — Southwest Australia candidate review queue

- Added a restricted visual-review queue to `southwest_australia_mosaic`: generic eucalyptus for jarrah-marri canopy silhouette only; generic bush and dry-grass for kwongan structure only.
- Explicitly withheld jarrah/marri/karri, Banksia/Hakea/Grevillea, restioid, multi-stem mallee, Triodia and saline halophyte identities. Mallee and saline transition receive no candidate authorization; radiata pine is not native canopy.
- The profile is `candidate_review_required`, rejected by the current palette accessor. No generator, spawn weights or runtime assignments changed.
- No tests, validators, benchmarks, CI or game runs were performed.

Commits:
- `4023c85360400e69eb822981ba9ce0fb95d180fb` — add Southwest Australia candidate review queue.
- `3287ac3a1de1022d5196bf5e835080127117d24a` — document Southwest Australia candidate review limits.



## 2026-12-17 — Chilean Matorral candidate review queue

- Added a restricted visual-review queue to `chilean_matorral_mosaic`: generic bush and dry-grass for open matorral and espinal structure only.
- Withheld Chilean sclerophyllous canopy taxa, espino (*Vachellia caven*), native grasses, cacti/bromeliads and Andean Nothofagus identity. Sclerophyllous woodland and coastal/Andean transitions receive no candidate authorization.
- Explicitly rejected generic oak, beech and eucalyptus as native Chilean canopy substitutes; radiata pine remains managed/introduced.
- The profile is `candidate_review_required`, rejected by the current palette accessor. No generator or spawn behavior changed.
- No tests, validators, benchmarks, CI or game runs were performed.

Commits:
- `bb40ee85d5bc4c006ff21640fda047d37bd969ed` — add Chilean Matorral candidate review queue.
- `ebc55369f6eaaa0ccc39029e5509dfee38edb5ee` — document Chilean Matorral candidate review limits.



## 2026-12-17 — Eastern Java-Bali tropical candidate review queue

- Added a restricted review queue to `java_bali_tropical_mosaic` using existing Flora keys: tree fern, bamboo, pandan, liana forms, fern, monstera and alocasia. These are structural candidates only, not verified native taxa or confirmed installed models.
- Withheld native lowland canopy, seasonal-deciduous tree, limestone specialist and species-level claims. Coconut palm, mango, rubber tree, breadfruit and banana are excluded from wild native defaults; managed planting remains separate.
- The profile is `candidate_review_required`, rejected by the current palette accessor. No generator or spawn behavior changed.
- No tests, validators, benchmarks, CI or game runs were performed.

Commits:
- `a579443b37870f8a293c97ba9ffd7bafd07303fe` — add Java-Bali candidate review queue.
- `a5f6832e51ce15a47d7c39caabaf0acd5c03904e` — document Java-Bali candidate review limits.



## 2026-12-17 — Central Amazon candidate review queue

- Added a restricted `central_amazon_mosaic` review queue: tree fern, bamboo, liana forms and fern as broad structural candidates; reed/sedge only where independent wetland-margin context exists.
- Withheld canopy taxa across terra-firme, várzea, igapó and campinarana. White-sand campina/campinarana has no candidate authorization. Coconut palm is not a generic Amazon canopy proxy; cultivated tropical species remain managed-only.
- Documented that flood regime, river-water type and white-sand substrate require independent evidence. Profile is `candidate_review_required` and rejected by the palette accessor; no generator or spawn behavior changed.
- No tests, validators, benchmarks, CI or game runs were performed.

Commits:
- `30af1e47c3afcc3981de946c1549f5420ad7e1ee` — add Central Amazon candidate review queue.
- `4747218602c9b15c61b863b7ce7bf300232e6bd5` — document Central Amazon candidate review limits.



## 2026-12-17 — Phase 7 cross-region readiness audit

- Reviewed all 11 registry profiles against the context resolver, palette gate and Flora metadata boundaries.
- Recorded current status: one partial existing PNW zone link, ten candidate-review profiles, zero fully approved new regional palettes and zero registry-backed spawn-weight sets.
- Documented that candidateModelKeys/candidateFamilies are non-executable review metadata; Flora role inventory is not native-range or habitat evidence; no validated habitat-context provider is connected.
- Captured integration blockers for local habitat evidence, visual asset review, density/cover policy and near/far/OSM/turf/detail representation consistency.
- Clarified that the old Phase 5 recommendation to defer Phase 7 is historical and superseded by explicit Phase 7 approval. The Phase 5 ecological matrix remains valid as research baseline.
- No code/runtime behavior changed. No tests, validators, benchmarks, CI or game runs were performed.

Commits:
- `4a4aeb00b4edad6fc14b80900ca57a1ca9a2c674` — add Phase 7 cross-region readiness audit.
- `43aac0bf2a3c26005c9457147ded901d961cb7e1` — clarify current status in Phase 5 matrix.



## 2026-12-17 — Evidence-gated habitat context provider adapter

- Added `vegetation_context_provider.lua`, a data-source-agnostic validation boundary for explicit community/habitat/land-use values. Requires provider and dataset identity, feature IDs, matching evidence values, confidence >= 0.80 and declared source resolution.
- Added extra hydrology gates for floodplain/wetland/riparian/wadi habitats, substrate gates for white-sand/limestone/salt/gravel habitats, and elevation gates for montane/subalpine habitats.
- Adapter returns unresolved on missing/mismatched evidence. It performs no coordinate inference, climate inference, network access or dataset loading. It is not connected to the runtime spawn path; no generator behavior or palette approval changed.
- Added `docs/vegetation/PHASE7_HABITAT_CONTEXT_PROVIDER_CONTRACT.md` and updated the Phase 7 registry notes.
- No tests, validators, benchmarks, CI or game runs were performed.

Commits:
- `7a454a504147f1b7582428f698ba91bdcf5e82af` — initial adapter.
- `22e570d465d73262e1c4b0517d7aa5bad93365ab` — bind evidence to selected values.
- `21c82d3b002fb4529ab41425a3de813979a0a864` — provider contract.
- `22e60e759b8c8a2207910d73545fba2fd88edd21` — Phase 7 registry notes.



### Provider adapter follow-up

- Bound each evidence record's `value` to the exact selected community, habitat, land-use, hydrology, substrate or elevation value; mismatches now fail closed.
- Preserved the validated `hydrologyKey` through the provider output and normalized context contract so downstream context consumers do not lose the water-regime distinction.
- Follow-up commits: `c25f7df9939fda0c3140da2ba16663dd497adc1f` (context normalization), `a0e34dc079dd255e223394a4e09d6896337d550f` (provider output).


## Per-tile habitat context cache (2026-12-17)

- Added `mod/lua/ge/extensions/e2r/vegetation_context_cache.lua`.
- The cache is bounded (default 256, hard cap 4096), uses LRU eviction, caches explicit resolved and unresolved table results, guards re-entrant loads, and returns defensive deep copies.
- Resolver exceptions and malformed results fail closed and are not cached. Callers can invalidate one tile or clear the cache after a provider/data revision.
- Added `docs/vegetation/PHASE7_PER_TILE_CONTEXT_CACHE.md` with API, cache-key requirements, failure semantics and integration gates.
- Deliberately not connected to `generator.lua`: the build API exposes tile indices/size but the repository still has no production offline habitat dataset/provider or validated tile-context source. Wiring it now would cache ungrounded classifications.
- No vegetation selector, palette, species assignment, spawn weight or runtime behavior changed.
- No tests, validators, CI workflows or BeamNG runs were executed, per the current working policy.


## Compact offline habitat tile dataset reader (2026-12-17)

- Added `mod/lua/ge/extensions/e2r/vegetation_context_dataset.lua`, a reader for an already-loaded, versioned schema-v1 tile-index table.
- Header validation requires dataset identity/version, provider identity/version, positive tile size and an explicit tile index.
- Exact integer tile keys are `i_j`; missing/malformed records and tile-size mismatches return unresolved results. Valid records are passed through the existing evidence-gated provider adapter.
- Cache keys include dataset ID/version, provider ID/version, tile size and tile coordinates, preventing stale cache reuse across source revisions when callers use the generated key.
- Added `docs/vegetation/PHASE7_OFFLINE_TILE_DATASET.md` defining the compact shard schema, API, artifact production requirements and boundary/no-data policy.
- This is a reader/contract only. No production habitat shard or validated source-to-vocabulary mapping exists in the repository; no sample classification is treated as real data.
- No filesystem/JSON loading was added because the GE loader API and packaging location for the future shard have not been established. The caller supplies an already-loaded table.
- No runtime integration, selector change, palette approval, spawn weights or generator behavior change.
- No tests, validators, CI workflows or BeamNG runs were executed, per the current working policy.


## Streaming RESOLVE geometry and candidate-index artifact builders (2026-12-17)

- Extended `earthng/build_ecoregion_geometry.py` with `--output-dir` to stream original RESOLVE features into a versioned `EGR1` binary artifact and a provenance/offset manifest.
- The artifact header carries magic, format version, terrestrial record count and source SHA-256. Per-feature manifest rows carry source FeatureCollection index, ECO_ID, bounds, byte offset/length, original validity and queryability.
- ECO_ID 0 / Rock and Ice is excluded. Original invalid terrestrial geometries are retained without repair but marked non-queryable; a future resolver must skip them. This avoids silently converting GEOS diagnostic repairs into ecological truth.
- The builder records Shapely version, source attribution/license, coordinate scale and artifact checksum, and re-hashes the source after the stream to detect source mutation during the build.
- Updated `earthng/build_ecoregion_index.py` so its existing API accepts either a FeatureCollection or an iterable. The CLI now consumes the shared streaming FeatureCollection reader and no longer materializes the full source JSON object. Sentinel ECO_ID 0 remains in feature metadata for index alignment but is not included in candidate buckets.
- Updated `docs/vegetation/PHASE7_EXACT_QUERY_GEOMETRY_CODEC_DESIGN.md` with the artifact layout, CLI sequence, invalid-topology policy and remaining gates.
- No source download or artifact build was run. No Lua decoder, exact point-in-polygon runtime or generator integration was added. No tests, benchmarks, CI workflows or BeamNG runs were executed.

- Terminology hardening: the geometry manifest now uses `topologyAccepted`, not `queryable`. Passing source-topology validation is not a claim that Lua/runtime point-in-polygon is implemented or validated.


## Standalone LuaJIT EGR1 reader prototype (2026-12-17)

- Added `mod/lua/ge/extensions/e2r/ecoregion_geometry.lua`, a standalone reader for the EGR1 artifact and manifest. It uses arithmetic binary64 decoding and varint/zig-zag parsing; no Lua 5.3 `string.unpack`, zlib or GIS dependency is assumed.
- The constructor requires a caller-supplied SHA-256 callback and validates artifact digest, byte length, EGR1 header/version, source fingerprint, manifest count and directory ranges. Candidate records are checked against record identity, bounds and payload length before decoding.
- Exact candidate query supports Polygon/MultiPolygon outer rings and holes, returns resolved/no_match/ambiguous/unresolved, rejects boundary and multi-feature matches as ambiguous, and considers only `topologyAccepted` records.
- Candidate lists are mandatory, keeping the query bounded by the existing coarse index. Antimeridian-crossing rings explicitly return unresolved rather than risking a false planar assignment.
- Updated `docs/vegetation/PHASE7_EXACT_QUERY_GEOMETRY_CODEC_DESIGN.md` with the reader API and constraints.
- Not integrated with context provider or generator. A supported BeamNG SHA-256 provider, file-loading adapter, antimeridian/polar semantics, bounded decoded-feature cache and GEOS parity remain open. No tests, benchmarks, artifact builds, CI workflows or BeamNG runs were executed.


## Lua coarse index + exact RESOLVE query composition (2026-12-17)

- Added `mod/lua/ge/extensions/e2r/ecoregion_index.lua`: validates schema-v1 coarse index metadata, feature rows, WGS84 bounds, grid dimensions, tile keys and zero-based candidate indices; reproduces the Python tile convention including the upper world edges; merges global fallback candidates and returns a stable sorted unique list.
- Added `mod/lua/ge/extensions/e2r/ecoregion_resolver.lua`: composes candidate lookup with the EGR1 exact geometry reader and verifies the returned ECO_ID against the corresponding coarse feature row before returning resolved.
- Updated `docs/vegetation/PHASE7_EXACT_QUERY_GEOMETRY_CODEC_DESIGN.md` with the combined API and remaining integration gates.
- This remains a caller-fed module layer: no filesystem loader, JSON parser, SHA-256 implementation, artifact packaging or generator/context-provider connection has been added. No runtime classifications/spawn behavior changed.
- No tests, benchmarks, artifact builds, CI workflows or BeamNG runs were executed.


## Source-snapshot integrity binding for RESOLVE artifacts (2026-12-17)

- Updated `earthng/build_ecoregion_index.py` to hash the source GeoJSON before and after the streaming index pass, embed that source digest in the index, and write a sidecar manifest containing index byte length/hash, source hash, tile size and feature count.
- Updated `ecoregion_index.lua` to require raw JSON bytes, parsed sidecar manifest and a SHA-256 callback; it verifies the index bytes and source fingerprint before exposing candidates.
- The exact geometry reader now exposes its verified source digest. `ecoregion_resolver.lua` refuses to compose the coarse and exact readers if they were built from different source snapshots.
- Updated the exact-query design doc with the new manifest and API.
- No loader, JSON parser, SHA-256 implementation, artifact package or generator integration was added. No tests, benchmarks, artifact builds, CI workflows or BeamNG runs were executed.


## Random-access EGR1 geometry source (2026-12-17)

- Extended `ecoregion_geometry.lua` to accept a source object exposing `size` and zero-based `readAt(offset, length)`, in addition to the earlier in-memory string path.
- Header validation reads only the 42-byte header. Exact candidate lookup reads only each candidate record. The SHA-256 callback receives the source object so an adapter can hash incrementally rather than copying the full geometry artifact into a LuaJIT string.
- Documented the immutable-source requirement: artifact bytes must not change between full-file digest verification and later candidate reads.
- Updated the exact-query design doc with the preferred random-access adapter contract. No BeamNG filesystem/hash adapter was invented because the supported API and semantics have not yet been confirmed.
- No tests, benchmarks, artifact builds, CI workflows or BeamNG runs were executed.


## Coordinate-bounded decoded RESOLVE geometry cache (2026-12-17)

- Added a per-reader LRU cache to `ecoregion_geometry.lua` for successfully decoded candidate geometries.
- Default budget: 64 feature records and 250,000 coordinate entries. Hard configuration ceilings: 128 records and 500,000 coordinate entries. A feature larger than the coordinate budget is evaluated but not retained.
- Cache exposes `cacheStats()` and `clearCache()`; cache limits are constructor options and can be set to zero.
- Failed decodes and currently unsupported antimeridian geometries are not cached. Cache memory is bounded by coordinate count as well as entry count; temporary peak allocation for one huge feature is not bounded by this cache.
- Updated the exact-query design doc with API and memory limitation.
- No tests, benchmarks, artifact builds, CI workflows or BeamNG runs were executed.


## BeamNG artifact loader and streaming SHA-256 prototype (2026-12-17)

- Added `sha256.lua`: incremental SHA-256 implementation using LuaJIT's 32-bit bit operations, suitable for chunked file hashing without materializing the full geometry artifact. It fails closed if the bit operations are unavailable.
- Added `ecoregion_asset_loader.lua`: checks BeamNG VFS file existence and real-path resolution, reads bounded JSON files, accepts an injected JSON decoder, opens the geometry artifact as a binary file handle, and exposes zero-based seek/read access to the EGR1 reader.
- Geometry SHA-256 is streamed in 1 MiB chunks through the same random-access source. The loader keeps the file handle open until `bundle:close()`.
- API basis: BeamNG's Lua Console/VFS documentation lists `FS:fileExists` and `FS:getFileRealPath`; its v0.23 notes deprecate the older `openFile()` API. The generic `FS:hashFile` algorithm is unspecified in the docs and `FS:hashFileSHA1` is SHA-1, so neither is mislabeled as SHA-256.
- Important packaging blocker: current `install.py` installs the planet as `earthng_planet.zip` and does not install generated RESOLVE artifacts as unpacked files. The loader deliberately requires a real seekable local file and does not assume ZIP-entry seek semantics. A separate unpacked artifact package/install step remains necessary before this loader can be used in the installed game.
- Updated the exact-query design doc with API evidence, usage shape, and this blocker. No tests, benchmarks, artifact builds, CI workflows or BeamNG runs were executed.


## Optional unpacked RESOLVE artifact installation (2026-12-17)

- Updated `install.py` with an optional artifact package step. When all four generated files exist under `out/ecoregions/`, it copies the coarse index, index sidecar, EGR1 binary and geometry manifest into `mods/unpacked/earthng_plus_ecoregions/earthng_plus_ecoregions/ecoregions/`.
- The package is separate from `earthng_planet.zip`, so the large geometry binary is not forced into the planet archive. Runtime VFS paths are rooted at `/earthng_plus_ecoregions/ecoregions/`.
- If no artifact files exist, installation skips the optional package. A partial set fails explicitly rather than installing an incomplete package.
- Updated the exact-query design doc and loader example paths.
- This is packaging plumbing only. It does not generate the RESOLVE source/artifacts, activate the resolver, or connect it to vegetation generation. The loader's VFS real-path and binary file-handle behavior remains unverified in BeamNG. No tests, benchmarks, artifact builds, CI workflows or BeamNG runs were executed.


## Loader lifecycle and packaging review (2026-12-17)

- The artifact bundle now clears its decoded-geometry LRU before closing the retained file handle.
- Reviewed the generated artifact names against the builders: index sidecar is `index.json.manifest.json`; geometry manifest is `resolve_2017.geometry.json`. The loader/installer paths match those outputs.
- Clarified that when build artifacts are absent, the installer leaves any previously installed unpacked package untouched; it does not silently delete user data.
- Updated the exact-query roadmap: next validation step is a targeted in-game smoke check of VFS path resolution, binary seek/read, and SHA-256 against a known digest. This remains blocked on the user's eventual BeamNG run and does not authorize generator integration.
- No tests, benchmarks, artifact builds, CI workflows or BeamNG runs were executed.


## RESOLVE geometry precision and decode-budget hardening (2026-12-17)

- Added `quantized_geometry_bounds()` to the shared offline geometry codec. It derives bounds from the exact picodegree integer coordinates used by EGR1.
- Updated both the coarse index builder and EGR1 manifest builder to use those quantized bounds. This removes a source-vs-encoded bbox mismatch that could otherwise reject an edge point before exact point-in-polygon evaluation. Existing artifacts must be rebuilt because the index/manifest bounds semantics changed.
- Added pre-allocation Lua gates: maximum 2,000,000 decoded coordinate entries per feature and maximum 128 MiB record read by default (hard configurable ceilings 2,000,000 points / 256 MiB). Oversized features return unresolved before coordinate-table allocation.
- Documented that actual source maximum feature size must be checked against the decode cap before runtime enablement. No tests, artifact builds, benchmarks, CI workflows or BeamNG runs were executed.


- Added explicit `earthng-picodegree-v1` bounds-encoding compatibility markers to the coarse index payload/sidecar and geometry manifest. Lua readers reject artifacts that lack the marker, preventing old source-bounds artifacts from being mixed with quantized-bounds artifacts sharing the same source hash.
- Tightened EGR1 record-header/manifest bounds validation from a 1e-9-degree tolerance to exact binary64 equality; both are emitted from the same quantized bounds helper and JSON serialization is round-trip safe.
- All generated index and geometry artifacts must be rebuilt together before use.


- Added a final resolver-level cross-artifact guard: for a resolved feature, ECO_ID and all four bounds must agree exactly between the coarse index and EGR1 directory. A disagreement returns unresolved.


## GEOS reference corpus and Lua parity runner (2026-12-17)

- Added `earthng/ecoregion_query_oracle.py`: verifies EGR1 artifact digest/record metadata, decodes quantized records, and emits deterministic Shapely/GEOS query cases for each polygon part, sampled outer vertices/edges, hole interiors/boundaries, near-edge offsets, global random points and random points within feature bounds.
- Each case records coarse candidates, candidate-limited GEOS expectation and full-dataset GEOS expectation. The exporter reports every boundary/interior hit missing from the coarse candidate list, including boundary-only misses.
- The oracle models known Lua fail-closed conditions: antimeridian edges, records above 128 MiB, and features above 2,000,000 decoded points. Those cases are expected unresolved until their handling is deliberately changed.
- Added `mod/lua/ge/extensions/e2r/ecoregion_query_oracle.lua`, a bounded in-game runner that compares the actual Lua resolver result against a precomputed corpus and returns pass/fail counts plus up to 100 mismatch samples.
- Documented exact artifact identity requirements, corpus-generation command, Lua invocation, and the next validation gate.
- No tests, corpus generation, artifact builds, benchmarks, CI workflows or BeamNG runs were executed. The oracle and comparator are implementation only; no parity result is claimed.


- Added all 12 established Phase 4 coordinate anchors and expected ECO_IDs to the GEOS corpus; export reports anchor mismatches, and the Lua runner independently checks anchor IDs.
- Exposed verified resolver artifact identity and made the Lua runner reject a corpus whose source SHA-256 or bounds encoding differs from the loaded bundle.
- Lua parity report now counts anchor mismatches and unresolved-reason mismatches explicitly.

- Hardened the corpus exporter to verify the raw coarse-index bytes against `index.json.manifest.json` (SHA-256 and byte length), require the explicit bounds-encoding marker in both manifests, and require source fingerprints to match across index payload, index sidecar and geometry manifest.

- Extended boundary coverage to sampled hole-ring vertices, edge midpoints and points offset to both sides of hole edges. The corpus now verifies both exterior and interior ring boundary behavior, in addition to one interior point per MultiPolygon part.

- Converted the Lua comparator to an incremental runner: default 250 queries per `step`, hard cap 1,000. It accumulates results across calls, avoiding an unbounded synchronous full-corpus loop on BeamNG's game thread. Documentation now shows the bounded invocation.


- Tightened the boundary predicate to use perpendicular distance to the segment rather than a segment-length-scaled cross-product threshold. The declared tolerance is now a true (10^{-12})-degree distance (plus the existing coordinate bbox expansion).
- GEOS oracle now uses the same boundary-distance tolerance and generates exterior/hole edge offsets on both sides at 0.5e-12, 2e-12 and 1e-9 degrees to exercise inside-tolerance and outside-tolerance behavior.


- Identified that globally indexed antimeridian features could make unrelated queries unresolved because the Lua reader intentionally refuses to evaluate their planar longitude edges.
- Geometry builder now records antimeridianCrossing and excludes those records from topologyAccepted while retaining their binary geometry and audit metadata. Invalid and antimeridian counts are tracked separately; topology accepted/rejected totals use a non-overlapping rejection counter.
- Added required geometry-manifest marker source-valid-non-antimeridian-v1; Lua reader and GEOS oracle reject older geometry manifests. All four artifacts must be rebuilt together.


- Changed GEOS oracle artifact verification to stream the binary SHA-256 and seek/read one EGR1 record at a time instead of materializing the full binary artifact in a Python bytes object. The decoded Shapely feature set remains resident for full-dataset reference evaluation, so this is a controlled build-environment operation, not a low-memory runtime task.

## GEOS oracle input-integrity hardening (2026-12-17)

- Hardened earthng/ecoregion_query_oracle.py to independently validate the EGR1 header (magic, version, record count, embedded source digest) against the manifest after streaming artifact-hash verification.
- The exporter now rejects malformed record rows, duplicate feature indices, missing explicit topology decisions, antimeridian metadata disagreement, and antimeridian records incorrectly marked topology-accepted.
- Hardened ecoregion_query_oracle.lua before execution: validates dense case arrays/counts, finite WGS84 coordinates, dense unique candidate-index lists, supported expected-result schemas, and valid anchor ECO_IDs.
- This closes input-integrity and malformed-corpus handling gaps only. It does not claim Lua/GEOS parity or runtime compatibility.
- No tests, corpus generation, CI workflows, benchmarks, artifact builds, or BeamNG runs were executed, per the implementation policy.
## Finite-segment boundary predicate correction (2026-12-17)

- Replaced the line-cross-product boundary check in ecoregion_geometry.lua with squared Euclidean distance to the closest point on the finite segment; projection is clamped to endpoints.
- Degenerate segments use direct point distance. This better matches GEOS boundary-distance semantics and avoids classifying points near an extension of the supporting line as boundary solely from perpendicular distance.
- No parity corpus, tests, benchmarks, artifact builds, CI, or BeamNG runs were executed.
## EGR1 directory and coarse-index semantic audit hardening (2026-12-17)

- GEOS exporter now requires EGR1 records to form a contiguous, ordered directory from byte 42 through exact EOF; rejects gaps, overlaps, reordering and trailing unreferenced bytes.
- Coarse-index candidate audit now compares candidate-limited expected status/reason/result against the full-dataset GEOS outcome, not only hit feature IDs. This detects omitted bbox candidates that suppress fail-closed conditions such as record/point budget errors.
- This improves artifact structural integrity and candidate-index audit coverage. No corpus generation, tests, CI, benchmarks, artifact builds or BeamNG runs were performed.
## Post-quantization topology validation (2026-12-17)

- GEOS oracle now requires explicit sourceValid metadata and checks topologyAccepted == sourceValid and not antimeridianCrossing.
- The antimeridian manifest flag is mandatory and must match the geometry decoded from EGR1.
- Crucially, every topology-accepted decoded/quantized geometry must itself pass Shapely/GEOS validity. This catches topology changes introduced by coordinate quantization even when the original source geometry was valid.
- The exporter rejects an artifact containing a falsely accepted quantized geometry rather than silently treating it as queryable. No artifact build, corpus generation, tests, CI, benchmarks or BeamNG run was performed.
## Quantization-invalid geometry quarantine (2026-12-17)

- Added opt-in `allow_quantized_degeneracy` to the geometry codec. Default encoding remains strict; artifact construction can preserve repeated quantized vertices and collapsed rings/areas in the EGR1 record for audit.
- Geometry builder now decodes each newly encoded record and validates the actual quantized geometry with Shapely/GEOS. Manifest rows record `quantizedTopologyValid` and `quantizedTopologyReason`.
- `topologyAccepted` now requires source validity, quantized non-empty validity, and no antimeridian crossing. Non-queryable records remain present in the binary and manifest rather than aborting the whole build.
- Added separate `quantizedTopologyInvalidCount` and `quantizationTopologyRegressionCount` statistics. The latter counts source-valid geometry made invalid by quantization.
- Updated topology-policy marker to `source-and-quantized-valid-non-antimeridian-v1`; Lua reader and GEOS oracle enforce the new metadata and reject stale/contradictory artifacts. Rebuild index and geometry artifacts together.
- Structurally unrepresentable source geometry still fails explicitly; the quarantine applies to representable geometry that fails topology after quantization.
- No tests, corpus generation, CI, benchmarks, artifact builds, or BeamNG runs were executed.
- Follow-up: quantization-to-empty cases receive the explicit `quantization_collapsed_to_empty_geometry` reason instead of GEOS's generic empty-geometry validity wording.

## Hole-boundary epsilon parity review (2026-12-17)

- Found a Lua/GEOS semantic gap: Lua only checked a hole ring when the query was already inside its exterior ring, while the GEOS oracle measures distance to the complete geometry boundary.
- Updated `geometryRelation()` to check every hole boundary for epsilon proximity regardless of the exterior-ring relation, and to finish checking all holes before deciding component containment.
- The containment rule remains independent per MultiPolygon part: points in a hole are excluded from that part, while a distinct polygon component inside that hole can still resolve as an interior.
- No tests, parity corpus, artifact builds, CI, benchmarks, or BeamNG runtime checks were run.
- Follow-up manifest audit: the GEOS loader now also checks that `quantizedTopologyReason`, `invalidityReason`, and `topologyReason` agree with the recorded source validity, decoded quantized validity, and antimeridian flag. This catches stale or contradictory audit metadata before corpus generation.

- EGR1 reader parity hardening: Lua and the GEOS loader now both require the record directory to be contiguous from byte 42 through EOF and feature indices to increase strictly in source order. Gaps, overlaps, reordered rows, and trailing unreferenced bytes are rejected consistently.

- Antimeridian flag consistency: the builder now stores source-edge and decoded-EGR1 edge checks separately (`sourceAntimeridianCrossing`, `antimeridianCrossing`). Query acceptance requires both to be false. GEOS verifies the encoded flag against the decoded geometry; Lua and GEOS enforce the same combined acceptance rule. This avoids source-versus-quantized threshold disagreement near 180 degrees.

- Runtime query input hardening: `ecoregion_geometry.resolve()` now rejects sparse/non-array candidate tables and non-finite, negative, fractional, or out-of-uint32 feature indices instead of silently truncating traversal through `ipairs`. Empty dense candidate arrays remain valid and resolve to `no_match`.

## Vegetation context contract hardening (2026-12-17)

- `vegetation_context.normalize()` now rejects a supplied `ecoregionId` unless it is a finite integer in the terrestrial uint16 range 1–65535. This prevents NaN table indexing and rejects the ECO_ID 0 sentinel as ecological context.
- `vegetation_context_cache` now caches only valid `resolved` results with a context table or `unresolved` results with a non-empty reason. Unknown statuses and malformed tables are returned as failures and are not cached.
- `vegetation_context.palette()` now requires a non-empty, dense, unique, string-only habitat scope for every `partial_existing_flora_zone` palette. Missing or malformed scope can no longer bypass the habitat gate.
- Generator integration remains intentionally unchanged; no tests, artifact builds, CI, or BeamNG runs were performed.

- Provider provenance hardening: every optional dimension supplied in context values (`hydrologyKey`, `substrateKey`, `elevationBand`, or `wetnessClass`) must now have a matching valid evidence record. Required habitat dimensions remain mandatory. Evidence supplied without its corresponding value is also rejected; no optional classifier output is passed through unproven.
- Partial palette links must also identify a non-empty source module and source zone. A habitat scope alone is not enough to authorize a palette without a concrete, traceable existing selector.
- Context dataset cache keys now encode every component with a length prefix before joining, eliminating delimiter-based collisions between dataset IDs, versions, provider IDs, tile size, and tile coordinates.

## Evidence dimension matrix hardening (2026-12-17)

- Expanded habitat-specific provider requirements: hydrology is mandatory for floodplain, wetland, riparian, wadi and vernal-pool habitats; substrate is mandatory for white-sand, limestone, saline, dune/rock, fynbos/renosterveld/strandveld, succulent-Karoo, kwongan and selected Mediterranean woodland/scrub habitats; elevation is mandatory for montane, subalpine, coastal-mountain and Andean transitions.
- Optional values supplied by the tile (hydrology, substrate, elevation, wetness) also require exact matching evidence. Missing data remains unresolved; no climate/ecoregion shortcut is introduced.
- Deep-copy nested provenance during context normalization so validated evidence cannot be mutated through aliases after resolution.
- Cross-region readiness counts remain unchanged: 1 partial existing PNW link, 10 candidate-review profiles, 0 fully approved new regional palettes. No production context dataset has been authored or connected.
- Coarse-index boundary coverage: tile assignment now expands each quantized feature bbox by the exact resolver epsilon (`1e-12` degrees), so a near-boundary query in an adjacent tile remains a candidate whenever the exact bbox filter would still consider it.

- Source identifier integrity: both geometry and coarse-index builders now require ECO_ID to be a numeric, finite, integral, non-boolean value in the uint16 range. Fractional, string, non-finite, negative and oversized identifiers are rejected instead of truncated/coerced; ECO_ID 0 remains the excluded sentinel.
- Palette scope validation now uses an explicit maximum-index versus entry-count check rather than Lua's `#` operator, whose result is undefined for sparse arrays. `vegetation_context.resolve()`, `palette()`, and `layer()` return detached deep copies of registry profile/policy tables, preventing callers from mutating shared registry state.

- Lua coarse-index input hardening: feature metadata must be a dense array in source order; tile/global candidate lists must be dense, unique, in-range and strictly increasing. This closes the same sparse-array truncation issue fixed in the exact geometry query API.

- Dense-array hardening extended to geometry and index manifests: EGR1 records, feature/record bounds and candidate arrays must contain only dense numeric indices. Lua no longer relies on undefined sparse-table `#` behavior for manifest directories or bbox tuples; coarse tile keys are restricted to canonical nonnegative grid coordinates.
- Evidence `confidence` and `resolutionM` fields must now be actual finite Lua numbers; numeric strings are no longer coerced with `tonumber()`. This keeps the provider contract's types explicit and prevents loosely typed payloads from entering provenance.
- Palette metadata validation now also requires every declared habitat-scope entry to exist in the community profile's supported habitat map; unknown scope entries invalidate the palette link.
- Dataset reader now requires actual numeric tile indices and tile-size values; it no longer coerces numeric strings. The dataset remains a lazy reader over immutable caller-loaded shard data.
- Context `ecoregionId` and offline dataset tile coordinates/tile sizes now require actual numeric values (not numeric strings). Partial palette scope validation no longer consults Lua `#` for empty/sparse tables; it counts keys and checks the maximum numeric index explicitly.

- GEOS oracle now validates coarse index/sidecar schema, canonical grid keys and candidate-list order/range, and forbids ECO_ID 0 sentinel rows in global/tile candidates. Before corpus generation it cross-checks full feature coverage, ECO_ID and exact quantized bbox between every index row and EGR1 record. Same source SHA alone is not considered sufficient proof of a matched artifact pair.
- Strict manifest numeric helpers now treat arbitrary Python integers safely without `math.isfinite()` overflow, reject bool-as-int for JSON integer fields, and validate both geometry and index artifact SHA formats/lengths.
- Lua exact geometry query now requires dense sorted unique candidates and rejects candidate IDs with no corresponding EGR1 geometry row instead of silently turning an index/geometry mismatch into `no_match`.
- Offline dataset tile coordinates are now limited to exact LuaJIT integer range (`±(2^53−1)`) and negative zero is canonicalized, so the same logical tile cannot produce two different lookup/cache keys.
- Provenance correction: the EGR1 manifest now correctly states `geometryModified: true`, with the exact 1e-12-degree coordinate quantization named, and explicitly records `geometrySimplified: false` and `geometryRepaired: false`. The source topology is not repaired or simplified, but stored coordinates are quantized; the prior `geometryModified: false` field was misleading.
- GEOS and Lua EGR1 readers now validate the source transformation provenance fields (`crs`, `geometryModified`, exact quantization description, `geometrySimplified`, `geometryRepaired`) and reject missing/contradictory claims. The codec docstring now explicitly warns that coordinate quantization may alter topology and decoded geometry must be checked before use.
- Lua EGR1 manifest loading now validates the same rejection-reason relationships as the GEOS oracle: source-invalid reasons, quantized-invalid reasons, antimeridian precedence, and absence of spurious reasons for valid geometries. Queryability flags and their audit explanations can no longer contradict each other in one reader while passing the other.
- The geometry source-audit mode now uses the same strict ECO_ID parser as artifact construction; invalid/fractional/string/bool/oversized IDs are recorded as source audit failures rather than truncated or coerced.
- Both RESOLVE builders now require each streamed `features` entry to be a GeoJSON `Feature` object with an object-valued `properties` field. The source audit reports these as explicit per-feature failures; the builders stop with the feature index and schema issue rather than leaking an attribute-access exception.
- Coarse-index reader now copies validated feature rows/bounds and tile/global candidate arrays into private closure state. `feature()` returns a fresh row/bounds copy; callers cannot mutate the index's internal candidate and feature tables through the parsed input or a returned row.
- EGR1 reader no longer exposes its manifest, directory or random-access source handle as public mutable fields. The asset loader likewise keeps the file handle private; bundle `close()` uses captured reader/handle references and a private idempotence flag.
- The EGR1 coordinate codec now requires actual finite JSON numbers and exactly two ordinates per position. Boolean/string values, NaN/Infinity, and extra dimensions are rejected instead of coerced or silently dropped; the manifest's transformation description now explicitly identifies 2D longitude/latitude.
- Offline dataset reader now captures tile map, provider identity and tile-size metadata in private closure state; public fields expose only scalar metadata. The large caller-loaded shard is not duplicated, so its owner must keep it immutable for the reader lifetime.
- Resolver facade now canonicalizes and validates exact-reader statuses; `resolved` requires integer ECO_ID/feature IDs and matching finite WGS84 bounds from both coarse and exact readers. Unknown statuses or malformed ambiguous/unresolved results become explicit unresolved outcomes.
- Cache internals (`entries`, counters, LRU clock and configured limit) are now private closure state; public callers can interact only through resolve/invalidate/clear/stats and cannot mutate cached values directly.

## RESOLVE and habitat-context runtime bridge (2026-12-17)

- Added `mod/lua/ge/extensions/e2r/vegetation_context_runtime.lua` as an opt-in composition layer for the exact RESOLVE resolver, evidence-gated tile dataset, bounded context cache and explicit community registry.
- The bridge accepts the caller's existing deterministic game-tile indices; it does not invent a coordinate-to-tile mapping.
- Exact ECO_ID and source feature index are included in the cache key in addition to the dataset/provider revision. This prevents reuse across an ecoregion boundary that passes through one game tile.
- RESOLVE contributes only a geographic registry constraint. Habitat/community still come from the explicit evidence-backed tile record; climate, longitude and ECO_ID are not used to infer local habitat.
- Missing, ambiguous, invalid or insufficiently evidenced inputs fail closed as unresolved. No nearby-tile fallback is attempted.
- Added `docs/vegetation/PHASE7_RUNTIME_CONTEXT_BRIDGE.md` documenting the API, failure behavior and integration gates.
- The bridge is not loaded by `generator.lua` or any current spawn path. No selector, palette, species assignment, density, spawn weight or in-game behavior changed.
- The repository still has no production habitat-context shard or validated source-to-vocabulary mapping. This bridge is plumbing, not production ecological data.
- No tests, validators, CI workflows, artifact builds, benchmarks or BeamNG runs were executed, per the current working policy.

## Final static contract review (2026-12-17)

- Removed an obsolete duplicated tail after `return M` in `ecoregion_index.lua`; the active module now contains one implementation and terminates cleanly. The remaining modified Lua modules were also inspected for trailing duplicate fragments; none were found.
- Checked that the topology policy marker and exact 2D coordinate transformation description match across the geometry builder, GEOS oracle, Lua EGR1 reader and design document.
- Added resolver-facade validation for the exact reader's result status, numeric identity ranges and matching WGS84 bounds. Only `resolved`, `no_match`, `ambiguous`, and `unresolved` are forwarded in canonical shapes.
- No test runner, parser, artifact build, corpus generation, benchmark, CI workflow or BeamNG runtime was invoked. This was source inspection and file editing only; Lua syntax, Python behavior and runtime parity remain unverified.

## Habitat source-stack selection (2026-12-17)

- Added `docs/vegetation/PHASE7_HABITAT_SOURCE_STACK.md` defining a conservative source stack and data-production policy for the existing provider/dataset/cache/runtime contracts.
- Candidate sources: existing RESOLVE 2017 ecoregions as broad geographic constraints only; ESA WorldCover 2021 v200 for land-cover fractions; Copernicus DEM GLO-30 for elevation context with explicit DSM semantics; product-specific HydroSHEDS layers for broad hydrology; ISRIC SoilGrids for supported soil properties, subject to stable bulk/OGC access; region-specific geology/geomorphology inventories remain to be selected.
- WorldCover class fractions are not mapped directly to named plant communities. Tree cover is not automatically wild forest; grassland is not automatically natural grassland; herbaceous wetland is not proof of flood regime.
- The source policy records known limits: WorldCover 2021 v200 global overall accuracy 76.7% is not per-tile confidence; HydroSHEDS product licenses vary and global layers may be unsuitable for small local catchments; Copernicus GLO-30 is a DSM; SoilGrids REST API is currently paused and its 250 m soil properties do not identify bedrock lithology or landform.
- Confidence >= 0.80 in the provider remains a software gate, not a calibrated probability. No synthetic confidence values may be assigned to force records through the adapter.
- Proposed first slice is a bounded pilot producing source summaries only, with unresolved output for unsupported dimensions. No production source-to-vocabulary mapping, habitat classifications, shard, palettes or generator integration were created.
- No source datasets were downloaded, no data artifacts were built, and no tests, validators, CI workflows, benchmarks or BeamNG runs were executed.

## Region-bound habitat tile schema v2 (2026-12-17)

- Upgraded `vegetation_context_dataset.lua` from one context record per game tile (schema v1) to schema v2 records keyed by exact game tile plus RESOLVE ECO_ID and source feature index.
- Schema v2 requires the exact 64-character RESOLVE source SHA-256 at dataset level and repeats ECO_ID, feature index and source fingerprint in each region record. The reader rejects mismatched source snapshots and malformed region identities.
- Updated `vegetation_context_runtime.lua` to require the dataset's RESOLVE fingerprint to match the exact resolver source and to request the matching tile-region record. The cache key now includes dataset/provider versions, tile size, RESOLVE source fingerprint, tile indices and region identity.
- This closes a correctness gap in schema v1: a single 500 m tile may straddle an ecoregion boundary, so one tile-wide community record cannot safely represent both sides. Missing tile-region records remain unresolved; no neighboring region or tile fallback is allowed.
- Updated `docs/vegetation/PHASE7_OFFLINE_TILE_DATASET.md` and `docs/vegetation/PHASE7_HABITAT_SOURCE_STACK.md` to specify schema v2.
- The tile-region record still requires one reviewed habitat context. Mixed incompatible habitats inside the same tile-region intersection remain unresolved; finer segmentation requires a future schema revision.
- No production shard, source-to-vocabulary mapping, source downloads or data artifacts were created. No tests, validators, CI workflows, benchmarks or BeamNG runs were executed.

## Schema-v2 dataset packager (2026-12-17)

- Upgraded `earthng/package_vegetation_context_dataset.py` from schema v1 tile-wide records to schema v2 tile-region records.
- The packager now requires a valid RESOLVE source SHA-256, canonical tile keys, non-empty per-tile region maps, canonical ECO_ID/feature-index keys, repeated region identity matching the key, and an exact source-fingerprint match.
- Preserved strict duplicate-key rejection, strict evidence/value matching, habitat-specific evidence requirements, confidence/resolution numeric checks, deterministic serialization and artifact/manifest SHA-256 output.
- The manifest now records the RESOLVE source fingerprint and both tile and tile-region counts.
- This remains a packager for already-classified input only. It does not acquire or classify ESA WorldCover, Copernicus DEM, HydroSHEDS, SoilGrids or geological data.
- No tests or packager runs were executed, per the current working policy.

- Follow-up hardening: the schema-v2 packager requires `schemaVersion`, `ecoId` and `featureIndex` to be actual JSON integers (not booleans or integral-looking floats), matching the repository's strict source identity policy.

- Geospatial preprocessing prerequisite: before any raster-to-tile aggregation, locate and document the generator's authoritative transform from tile indices and tile size to WGS84 tile footprints. The runtime bridge intentionally does not invent this transform. Do not assume Web Mercator or another projection until confirmed from the generator's source.

- Added `vegetation_context_asset_loader.lua`: opt-in BeamNG VFS adapter for the schema-v2 shard/sidecar. It reads the manifest under a 1 MiB cap, the raw shard under a configurable 256 MiB default / 512 MiB hard cap, checks the requested artifact basename, and invokes the verified dataset loader with the installed SHA-256 module. It retains no file handle. BeamNG VFS and memory behavior remain unverified.

## Schema-v2 verified habitat shard loading and runtime guard (2026-12-17)

- Added `vegetation_context_dataset.loadVerified()`: injected JSON decoder/SHA-256 callback, exact sidecar schema, byte-length and raw-byte digest validation, optional expected tile-size pin, mandatory expected RESOLVE source fingerprint, schema-v2 dataset/provider metadata matching, canonical tile and region keys, exact tile/region counts, repeated region identity checks, strict known field sets and provider evidence validation for every region record.
- Added `vegetation_context_asset_loader.lua`: bounded local VFS file reads (1 MiB sidecar cap; 256 MiB shard default with 512 MiB hard cap), requested artifact basename check, and delegation to the verified reader. It retains no file handle. Real BeamNG file/VFS/memory behavior remains unverified.
- Normalized ecological contexts now retain exact `ecoregionFeatureIndex` and `ecoregionSourceSha256` together with `ecoregionId`; partial or malformed exact-region identity is rejected.
- Provider now fails closed on unknown value/evidence fields, unknown evidence dimensions and evidence records with missing or additional fields.
- Runtime bridge validates tile size before cache lookup, captures its RESOLVE source fingerprint and snapshots the small registry table at construction, preventing wrong-size cache poisoning and post-construction configuration mutation.
- No dataset packager run, generated shard, test/validator, benchmark, CI job or BeamNG run was performed.


## Phase 7 — authoritative game-tile georeferencing and footprint exporter (2026-12-17)

Inspected the active branch's native runtime and authoring pipeline. The previously open tile-index-to-WGS84 prerequisite is resolved:

- native.lua validates a 500 m tile size and uses the exact local rectangle [i*500, j*500, (i+1)*500, (j+1)*500].
- generator.lua builds the same rectangle from i, j and options.tileSize.
- Current schema-v2 region manifests contain frame.crs and frame.origin. build_country.py writes these from fast_sources.Frame.spec(). The frame is UTM projected metres minus a region-specific origin; the inverse mapping adds the origin and transforms to EPSG:4326.
- native.lua delegates to coordinates.lua's UTM frame transform. fast_sources.Frame.geographic() is the matching authoring-side transform.
- Legacy manifests without frame use the runtime's eight-value geo affine; this is approximate and is supported only as a legacy compatibility path.

Implemented:
- earthng/vegetation_tile_grid.py: strict region-manifest reader and explicit tile-footprint exporter. It accepts known integer tile indices, uses the exact UTM frame where available, preserves the legacy affine fallback, densifies tile edges and emits WGS84 GeoJSON with frame/tile provenance.
- earthng/test_vegetation_tile_grid.py: contract coverage for UTM frame equivalence, legacy affine behavior, invalid frame/tile inputs and the fixed 500 m native grid.
- docs/vegetation/PHASE7_GAME_TILE_GEOREFERENCING.md: runtime coordinate contract, source references, exporter usage and next aggregation requirements.
- Updated docs/vegetation/PHASE7_HABITAT_SOURCE_STACK.md to replace the unresolved georeferencing prerequisite with the confirmed transform.

Important limits:
- The exporter requires explicit tile indices known to exist in the region. It does not infer a tile list from coarse geographic coverage.
- No WorldCover/DEM/HydroSHEDS/SoilGrids source was downloaded or aggregated.
- No tile-to-ECO_ID or habitat/community classification was produced. A tile may cross an ecoregion boundary and must retain multiple region intersections.
- No Lua runtime, generator, spawn path, density, weights, species pool, assets or diagnostic vegetation state changed.
- Tests were authored but not executed. No CI, benchmark, artifact build or BeamNG run was triggered, in accordance with the active working policy.

Commits:
- Tile footprint exporter: 171c4229de1d8732a6f8e818f1b6b2d6a363d40a
- Contract tests: e2f1a52bf9608c45d768b786f5a491f391c316bc
- Georeferencing design note: 568085502e86a6e82ffc2f9fa48da3817e1490f1
- Source-stack update: 1d379184b22ebf82fa7bee197482a12fc65f3d6f


### Georeferencing follow-up: existing WorldCover path and review correction (2026-12-17)

- Confirmed an existing authoring-side WorldCover reader in earthng/landcover.py. It records source hashes/metadata and nearest-neighbour warps WorldCover classes to a 25 m region-aligned grid for the existing 1 km source-cell area fallback.
- This is not the missing 500 m tile evidence-summary product: it does not emit per-class tile fractions or per-tile valid/nodata coverage and does not classify habitat/community. The distinction is documented in PHASE7_GAME_TILE_GEOREFERENCING.md and PHASE7_HABITAT_SOURCE_STACK.md.
- Tightened the UTM contract test to use a coordinate inside the declared EPSG:32636 zone and replaced a weak fixed area expectation with positive/bounded footprint checks.
- Removed an unused import from the footprint exporter.
- No tests were run. No source rasters, CI, benchmark, artifact build or BeamNG run were triggered.

Follow-up commits:
- Exporter cleanup: 100d6e92a2c02d37c273fe85aa8e74d1277ab5c7
- UTM test correction: ef99d98f00cdc9c0d4e26d4a96adc4e72dbbad0f
- Existing WorldCover path note: 75e21113cd8ee33eefa011b2bb19b5a29f9f4079
- Source-stack follow-up: 03b1628e845a710ac6f0e8af399434ba90ab52cc


## Phase 7 — WorldCover game-tile source-summary builder (2026-12-17)

Implemented the first source-summary producer, without ecological classification or generator integration.

Added:
- `earthng/build_worldcover_tile_summaries.py`: reads a region-level schema-v2 manifest, requires the authoritative projected UTM frame and native 500 m tile size, and processes explicitly supplied known game tile indices.
- Each tile is sampled on a bounded 10 m UTM grid (50 x 50 samples) using nearest-neighbour categorical reprojection.
- Recognized WorldCover 2021 v200 classes are summarized as pixel counts, fraction of full tile, and fraction of recognized/valid pixels.
- Reports valid coverage, uncovered/NoData coverage, unrecognized nonzero pixels, and per-source assigned-pixel contributions.
- Source GeoTIFFs are SHA-256 hashed; output preserves release, license, attribution, CRS, bounds, pixel size, dimensions, dtype and NoData metadata.
- Deterministic mosaic rule: first recognized class wins in ascending resolved source-path order. This is recorded in output.
- Legacy affine region manifests are rejected for this raster aggregation path because they do not provide an authoritative projected target CRS.
- `earthng/test_worldcover_tile_summaries.py`: authored contract tests for class fractions, coverage, required projected frame and duplicate tile indices. Not run.
- `docs/vegetation/PHASE7_WORLDCOVER_TILE_SUMMARIES.md`: documents input contract, invocation, sampling, output semantics and limits.

Important boundaries:
- No WorldCover source files were downloaded; no production summary artifact was generated.
- Tile indices must be explicitly supplied from a known region grid; the builder does not guess tile enumeration.
- Output is source observations only. It assigns no habitat/community labels, ECO_ID, evidence confidence or species palettes.
- It is not yet the final schema-v2 vegetation context dataset. RESOLVE feature-level intersections and evidence-gated ecological crosswalk remain separate required work.
- No tests, CI, benchmarks, artifact builds, source downloads or BeamNG runs were performed.
- No Lua runtime, generator, spawn path, density, weights, species pool, assets or diagnostic vegetation state changed.

Commits:
- WorldCover summary builder: 17eace526ce9fcbffd328368da51a1831b1a594e
- Pixel accounting correction: cf8b08b14a5a5a2eba294dd06f486a9feb0f1b9a
- Contract tests: f9d317c4f15b9d07b88efc7f06c02497617e3405
- Test fixture correction: 168fc25b0d7fc460e02a2fda0e82158c7340b44e
- Pipeline documentation: 60968d52cb8fe6f41d1d5eb2e9b928859fd6aa4d


### WorldCover summary builder hardening (2026-12-17)

- Mosaic precedence now sorts by case-folded source filename, independent of the absolute directory used to supply the files; duplicate filenames are rejected to avoid ambiguous precedence.
- Source raster bounds and pixel dimensions are checked as finite numeric metadata; non-finite NoData metadata is rejected so output remains strict JSON.
- Updated the source-summary document to state the exact filename ordering rule.
- No tests or source processing were run.
- Commit: e9414be7b7782dc2016290915481a93d5a97c162

## Runtime bridge method ownership and schema-v2 parity review (2026-12-17)

- Runtime bridge captures validated method references for the ecoregion resolver, dataset reader and context cache at construction. `cache.resolve` is mandatory and a supplied registry override must be a table. Tile-size validation remains before cache lookup.
- Re-read the current Python `package_vegetation_context_dataset.py` and confirmed it already targets schema v2; no packager migration was needed. Its root, tile and region shapes, `ECO_ID + featureIndex` identity, `ecoregionSourceSha256`, counts, and evidence field/gate sets align with Lua `loadVerified()`.
- Removed a duplicated stale tail after `return M` in `vegetation_context_asset_loader.lua`; the active loader now has exactly one module terminator.
- These are manual source/documentation checks only. No tests, packager invocation, data shard generation, validators, CI, benchmark, or BeamNG run occurred.
- Ecoregion resolver now captures `candidatesAt`, `feature`, `resolve` and `featureBounds` methods once and validates all required methods plus a lowercase 64-hex source fingerprint at construction. All request-time calls use the captured methods; no dynamic `coarseIndex:` or `exactGeometry:` method lookup remains.


## One-shot in-game vegetation context bootstrap (2026-12-17)

- Added `mod/lua/ge/extensions/e2r/vegetation_context_bootstrap.lua` as a single composition point for the existing RESOLVE artifact loader, schema-v2 vegetation artifact loader, exact source-fingerprint binding, bounded per-tile cache and evidence-gated runtime resolver.
- The bootstrap owns resource lifecycle: failed partial opens close the RESOLVE geometry source; successful bundles expose `resolve(longitude, latitude, tileI, tileJ)` and idempotent `close()`.
- Added `docs/vegetation/PHASE7_RUNTIME_BOOTSTRAP.md` with the API, failure semantics and explicit remaining integration work.
- This is not yet automatically called by the level lifecycle and does not alter generator selectors or spawn paths. No production vegetation shard, reviewed source-to-community crosswalk or per-map artifact path configuration currently exists, so connecting it to spawning now would create a false sense of completion.
- No tests, CI, benchmark, source download, artifact generation or BeamNG run was performed. No runtime generator, density, weights, species pools, assets or diagnostic vegetation state changed.

Commits:
- Bootstrap module: 588d85bfdc5f189c200349e5337a70fea5bf07a8
- Bootstrap cleanup: f7ca188a87572765897795ac3eb51228a3be959b
- Runtime bootstrap documentation: bf4cd8fe7ee810ff0343199369910ac9253c072d

## Final module-tail and cleanup ownership pass (2026-12-17)

- Removed repeated stale source after the first complete module terminator in `vegetation_context.lua`, `vegetation_context_asset_loader.lua`, and `ecoregion_resolver.lua`. Each now ends with one top-level `return M` and no appended duplicate implementation tail.
- Ecoregion resolver validates/captures all index and geometry reader methods (`candidatesAt`, `feature`, `resolve`, `featureBounds`) and no longer performs dynamic method lookup through dependency tables during a query.
- Ecoregion asset bundle captures both `clearCache` and file `close` methods in private locals; its idempotent close lifecycle does not depend on mutable public method fields.
- The current `sha256.lua` has multiple exact `return M` lines, but it was not truncated because indentation/control-flow context must be examined before deciding whether those are valid nested early returns or stale module fragments. The hash module remains unchanged in this pass.
- No parser, compiler, tests, builds, artifacts, CI, benchmark or BeamNG run was performed.



## Bootstrap contract coverage and API audit (2026-12-17)

- Re-read the active runtime, cache, dataset, bootstrap and both artifact-loader implementations. Confirmed the bootstrap constructor calls match the actual APIs: `cacheModule.new(maxEntries)`, `runtimeModule.new(ecoregionResolver, dataset, cache)`, and runtime resolution receives longitude, latitude, tile indices and the validated tile size.
- Confirmed the ecoregion loader returns the idempotently closable bundle expected by bootstrap. The dataset loader returns the validated dataset reader directly and owns no persistent file handle.
- Added `earthng/test_vegetation_context_bootstrap.py` with mocked LuaJIT contract coverage for exact source-hash propagation, tile-size and cache-limit forwarding, resolver argument forwarding, closed-bundle behavior, idempotent cleanup and failure cleanup after partial initialization.
- Updated `docs/vegetation/PHASE7_RUNTIME_BOOTSTRAP.md` to define precisely what these mocked tests cover and what they do not prove.
- Tests were authored but deliberately not run. No BeamNG/VFS runtime, actual artifact bundle, generator, spawn path, density, weights, species pool, assets, CI or benchmark was exercised or changed.

Commits:
- Bootstrap contract tests: c63bd31a17cdfb64d86a706b281e8011c91a443e
- Test state-access hardening: 95612caef6a193451b55dd6efc5dfa5aa30d5495
- Bootstrap test-scope documentation: e80310cb1678278952724183ae75e9795dd956da



## Bootstrap exception-safe cleanup hardening (2026-12-17)

- The API audit exposed one lifecycle gap: expected loader failures returned cleanly, but an unexpected Lua exception from the vegetation loader or runtime/cache constructor could bypass the bootstrap's normal cleanup path and leave the already-open RESOLVE geometry source alive.
- Wrapped the vegetation-loader and runtime/cache construction stages in protected calls. On either a returned failure or thrown exception, the bootstrap now closes the RESOLVE bundle before returning a stable error reason. Cleanup itself is protected so a secondary close exception does not mask the original failure.
- Added mocked contract cases for thrown vegetation-loader and runtime-constructor errors; retained cases for normal returned failures and idempotent close.
- The ecoregion loader is also called through a protected boundary. Its own internal partial-construction cleanup remains the loader's responsibility if it throws before returning a bundle.
- Tests remain authored but not executed. No BeamNG/VFS runtime, generator integration, data artifact, CI, benchmark or in-game behavior was exercised.

Commits:
- Exception-safe bootstrap: b69b797cb4658431eccc3f0b32e06c0ecc580a7e
- Thrown-failure contract cases: 066a6d6068e95fba538b424c85f42092d132764e
- Lifecycle documentation: 3bad3bd1401bf06f577cfb80ce2f606e210b8288


## Phase 7 RESOLVE-to-tile spatial join (2026-12-17)

Implemented `earthng/build_vegetation_resolve_tile_join.py` and contract tests in `earthng/test_vegetation_resolve_tile_join.py`.

- Joins explicit WGS84 tile footprints and original RESOLVE 2017 GeoJSON after transforming both to the region's authoritative UTM CRS.
- Uses an STRtree to limit candidate tile intersections; calculates positive-area polygon intersections rather than centroid assignments.
- Preserves every intersecting ECO_ID and the original zero-based RESOLVE FeatureCollection index, plus intersection area and fraction of tile area.
- Validates region ID, 500 m tile size, CRS and exact frame origin in the tile footprint input.
- Skips and counts invalid/non-polygon and antimeridian-crossing RESOLVE geometries; does not repair or simplify geometry.
- Preserves overlap evidence: summed fractions are not clamped, and may exceed 1 when source polygons overlap.
- Captures source SHA-256 digests and verifies the tile/RESOLVE inputs did not change during the build.
- Tests cover two ecoregions splitting one tile, zero-area boundary contact, sentinel exclusion and preservation of original feature index.

No tests, CI, benchmarks or BeamNG runs were performed. No RESOLVE source file or WorldCover raster was downloaded; no production tile join was generated. This output is a geographic linkage artifact only, not a local habitat classifier and not connected to runtime vegetation selection.


## Phase 7 combined tile evidence bundle (2026-12-17)

Implemented `earthng/build_vegetation_tile_evidence_bundle.py` and contract tests in `earthng/test_vegetation_tile_evidence_bundle.py`.

- Combines the source-only ESA WorldCover tile summary and area-based RESOLVE tile-intersection artifact.
- Requires exact region ID, CRS, origin, 500 m tile size and identical explicit tile-index sets.
- Validates supported schema/provider identities, source fingerprint shape, coverage fractions, unique tile keys, RESOLVE feature identities and area/fraction consistency.
- Captures SHA-256 digests of both input artifacts and checks for input mutation during packaging.
- Retains whole-tile WorldCover fractions beside all RESOLVE intersections without falsely attributing those fractions to individual ECO_IDs.
- Explicitly marks ecoregion-specific land-cover fractions, habitat/community classification, confidence and species palette as unavailable/unassigned.

This is a provenance-preserving intermediate evidence bundle, not the runtime schema-v2 habitat dataset. The next necessary spatial step is raster zonal statistics clipped to each actual tile/RESOLVE intersection geometry; tile-wide fractions cannot answer which side of an ecoregion boundary contains the observed cover.

Tests were authored but not run. No CI, benchmarks, source downloads, production artifact generation or BeamNG runs were performed.


## Phase 7 per-intersection WorldCover zonal statistics (2026-12-17)

Implemented `earthng/build_vegetation_resolve_zonal_stats.py` and tests in `earthng/test_vegetation_resolve_zonal_stats.py`.

- Extended the RESOLVE tile join to retain each positive-area clipped polygon in the authoritative region UTM CRS, with an explicit geometry CRS field.
- Samples each tile/RESOLVE intersection independently against local WorldCover v200 GeoTIFFs on the same 10 m region-aligned UTM grid as whole-tile summaries.
- Uses pixel-centre inclusion (`all_touched=False`), nearest-neighbour categorical reprojection and the same deterministic first-valid-source mosaic order.
- Emits per-intersection counts/fractions for all WorldCover classes, recognized coverage, unrecognized nonzero pixels, source contributions, ECO_ID and original RESOLVE feature index.
- Validates exact region frame match, polygon validity, geometry CRS and serialized polygon area against the recorded intersection area.
- Preserves tiny intersections even when no 10 m pixel centre falls inside; zero sampled coverage is reported rather than borrowed from outside geometry.
- Records and rechecks input fingerprints to detect source mutation during processing.

The output remains a source-observation artifact. It does not infer named habitat/community, confidence, species palette or runtime selection. Pixel-centre sampling is a 10 m discrete estimate, not exact continuous polygon-area statistics.

Tests were authored but not run. No CI, benchmarks, raster downloads, production artifact generation or BeamNG runs were performed.


## Phase 7 per-intersection Copernicus DEM GLO-30 evidence (2026-12-17)

Implemented `earthng/build_copernicus_dem_resolve_zonal.py` and contract tests in `earthng/test_copernicus_dem_resolve_zonal.py`.

- Consumes the geometry-bearing RESOLVE tile join and local Copernicus DEM GeoTIFFs.
- Produces per-tile/per-RESOLVE-intersection elevation summaries on a region-aligned nominal 30 m UTM grid.
- Uses bilinear reprojection and pixel-centre inclusion; the final partial grid cells are explicitly clipped to the 500 m native game tile.
- Reports valid sample coverage and min/max/mean/median/p10/p90, original ECO_ID/feature identity, source contributions and SHA-256 provenance.
- Enforces region ID, CRS, origin, tile-size, geometry validity and geometry-area consistency; checks source hashes after processing.
- Keeps the source semantics explicit: Copernicus GLO-30 is a DSM, not bare-earth DTM. Statistics may include vegetation/buildings and are not slope, drainage, habitat labels or confidence.
- Small intersections with no 30 m pixel centres remain unresolved; no neighbour borrowing or fabricated statistics.

Tests were authored but not run. No DEM data downloaded, no production artifact generated, no CI/benchmarks and no BeamNG run.


## Phase 7 tropical/Amazon selector and pack audit (2026-12-17)

Reviewed `docs/vegetation/PHASE5_TROPICAL_INDOMALAYAN_NEOTROPICAL_COMMUNITIES.md`, `docs/vegetation/PHASE7_COMMUNITY_REGISTRY.md`, `docs/vegetation/PHASE7_CROSS_REGION_READINESS_AUDIT.md`, `earthng/flora/tropics.json`, and active `mod/lua/ge/extensions/e2r/flora.lua`.

Findings:
- The Manaus/Amazon design already distinguishes terra-firme, white-water várzea, black-water igapó and white-sand campina/campinarana. This research is not being repeated.
- The tropical FoliMesh manifest declares 12 broad tropical/managed species or growth forms: coconut palm, banana, mango, rubber tree, breadfruit, tree fern, bamboo, two liana forms, papaya, pandan, monstera and alocasia.
- The current `flora.lua` has a generic tropics zone, but `M.worldZone()` intentionally withholds every rainforest climate from the world-zone selector. This avoids applying an Indo-Pacific/cultivated palette to Amazonia and other unrelated rainforest regions.
- Tropical species model availability is conditional on the installed Flora Pack manifest and VFS; the stock `STOCK` fallback table has no dedicated tropical species entries. Declared metadata is not proof of an installed model.
- The tropical pack's `jungle/coast/village` labels do not establish native Amazon range or habitat. No AMA-TF/VAR/IGA/CAMP species-to-mesh palette is approved, and no new spawn weights or selector changes were made.

Documentation updated in `docs/vegetation/PHASE5_TROPICAL_INDOMALAYAN_NEOTROPICAL_COMMUNITIES.md` with this source crosswalk and the next bounded task: create a read-only candidate crosswalk for the four Amazon habitats, keeping archive availability, technical, visual, taxonomic, habitat and spawn-path evidence separate.

No tests, CI, validators, benchmarks, source downloads, runtime changes or BeamNG launch were performed. Historical tests remain authored but unrun under the current work policy.


## Phase 7 tropical candidate subset extracted from existing asset registry (2026-12-17)

Queried the existing deduplicated 492-record vegetation registry for tropical, palm, fern, vine, monstera/alocasia and related path/family hints. Found 69 candidate records: 16 tree, 14 shrub, 16 groundcover, 12 specialized plant, 3 vine, 8 deadwood. Family hints include 10 palm, 10 tropical-tree-2, 2 tropical-tree-1, 10 tropical-wide-leaf, 13 tropical bush, 16 groundcover, 1 tropical vine, 2 wall-painting vine and 5 Italy palm-family records. Two Phase 2 warnings are `tro_bush_2_small.dae` and `tro_bush_2_wall.dae`; the latter is also special-placement geometry.

This confirms the existing inventory already contains a substantial tropical candidate pool, so no fresh broad asset search is needed. All 69 remain visually/ecologically unreviewed and material dependencies unresolved; static validation is not visual or in-game approval. Updated the Phase 5 tropical community note with representative exact paths and role/family counts. No runtime, species assignments, weights or selectors changed.


## Phase 7 Amazon/Bali role-to-habitat crosswalk (2026-12-17)

Completed the bounded read-only crosswalk in `docs/vegetation/PHASE5_TROPICAL_INDOMALAYAN_NEOTROPICAL_COMMUNITIES.md`, using the existing Phase 5 regional research, the 69-record tropical candidate subset, the 492-record asset registry and the existing Flora placement-role/path audit.

- Mapped existing stock tropical canopy morphotypes, shrubs, fern/ground layer, palms, vines and deadwood to candidate review roles across AMA-TF, AMA-VAR, AMA-IGA, AMA-CAMP, BALI-DEC, BALI-SEMI, BALI-LIME and BALI-MONT.
- Kept archive inventory, Phase 2 static geometry status, material dependency status, installed VFS/pack availability, visual review, taxonomic identity, habitat suitability and generator placement path as separate evidence dimensions.
- Explicitly excluded wall/roof-attached and painted vine assets from ordinary free-standing scatter; retained vines as candidates because a general vine spawn path is not wired.
- Kept palms as a specialized role, not an Amazon canopy default or an igapó classifier.
- Confirmed the existing rainforest world-zone guard should remain unchanged: the generic tropical pack mixes Indo-Pacific and cultivated plants and cannot be assigned to Neotropical Amazonia by climate alone.
- Kept várzea, igapó and campinarana palettes blocked pending water-regime/type and substrate evidence. River proximity alone does not distinguish them.
- No new asset inventory, species identity claims, registry assignments, runtime selector/weight/density/spawn changes or hydrology builder were added.

No tests, CI, long validators, benchmarks, source downloads, production artifacts or BeamNG runs were performed. This is a documentation-only crosswalk; visual/material review and actual installed-model verification remain outstanding.


## Foundation-first first in-game build plan (2026-12-17)

Added `docs/vegetation/FIRST_IN_GAME_BUILD_PLAN.md` as the active short-term delivery sequence. The existing Phase 6 architecture and broader Phase 7 roadmap remain intact; this document narrows immediate work to proving the baseline runtime before adding regional diversity.

The new sequence is: freeze scope; audit the actual generator/flora/placement call graph and existing water/forest rules; make only a minimal guarded runtime connection where real inputs and safe fallbacks exist; inspect module/VFS/package/load-time integrity; package and hand off the first build for the user's BeamNG launch. If the baseline fails, fix the earliest failing layer before expansion. If it works, record the tested baseline and add regional/role diversity incrementally.

Explicitly preserved the existing isolated resolver, registry, bootstrap, dataset/evidence builders, asset inventory and regional research without claiming they are runtime-integrated or required for the first launch. Reaffirmed no broad generator rewrite, no duplicate riparian logic, no speculative density/weight changes, no test/CI/benchmark runs and no assistant-launched BeamNG session.

This is a planning/documentation change only. No runtime code, assets, selectors, spawn paths, tests, production artifacts or packaging were changed in this commit.


## First-build active runtime foundation audit (2026-12-17)

Completed a read-only call-path audit and recorded it in `docs/vegetation/FIRST_BUILD_RUNTIME_FOUNDATION_AUDIT.md`.

Confirmed that the existing vegetation foundation is already active in the native release path: `world.lua` -> `native.lua` -> `generator.build`; generator loads `biome.lua` and `flora.lua`, resolves per-tile geographic/climate zones, derives forest stands from OSM leaf/wood tags plus elevation/wetland/water-edge context, selects wild or managed species, resolves available Flora Pack/stock models and emits placements through the existing static collector.

Confirmed existing riparian behavior: water/wetland boundary bins are built by the generator; points within the existing 24 m reach use wet stand composition (with a separate tagged-bog path). No second river-distance/riparian rule should be added for the first build.

Confirmed that the Phase 7 explicit context resolver, 11-profile registry, schema-v2 dataset/runtime adapter, bootstrap and offline RESOLVE/WorldCover/DEM evidence builders are not imported by the active generator. They remain preserved expansion modules and are not required to test the current baseline.

Decision: do not modify generator/flora/biome, density, weights, species pools or riparian rules before the first baseline game test. The next task is a focused package/load-path audit and first-build handoff. This audit does not prove VFS contents or in-game rendering.

No tests, validators, CI, benchmarks, source downloads, production artifacts or BeamNG runs were performed. Documentation only; no runtime behavior changed.

Commit: 3f9c8ac2211cd02e71e71790162e7b98f472bd92


### First-build package path inspection (2026-12-17)

Extended the foundation audit to `install.py`, `earthng/build_mod.py`, `Rebuild.bat` and `docs/NATIVE_MODS.md`.

- The existing supported first-build path is `python install.py --game-dir <BeamNG user folder>`.
- The installer overlays the checkout's complete `mod/` tree and generated level files onto the user's installed `earthng_planet.zip` when private developer assets are unavailable; it verifies source/output/install ZIP integrity and keeps a backup.
- The full source rebuild requires private planet art assets not present in the repository. This remote session cannot access the user's installed baseline ZIP, so no faithful player ZIP can be produced here.
- Optional RESOLVE artifacts are separate and not needed for the current generator/Flora baseline. They should not be installed for the first baseline test.
- No build, installation, test, workflow or BeamNG run was attempted.

The audit document now records both the active vegetation call path and this local packaging constraint. Runtime code remains unchanged.


## First baseline build handoff prepared (2026-12-17)

Completed the source/package handoff preparation without changing vegetation runtime behavior.

- Added `--skip-ecoregion-artifacts` to `install.py`. This lets the user explicitly keep optional RESOLVE query artifacts out of the first baseline installation; existing default installer behavior remains unchanged when the flag is not supplied.
- Confirmed by repository tree inspection that all directly required native runtime Lua modules are present under `mod/lua/ge/extensions/e2r/`, including world/native/generator/biome/flora and the native runtime's required collaborators. The repository tree contains no tracked `out/` directory, so no generated RESOLVE package is part of this branch snapshot.
- Confirmed the source install path requires the user's local installed `earthng_planet.zip`. Full rebuild depends on private planet assets absent from the repository. This remote session cannot access the user's local BeamNG folder or baseline archive, so it cannot produce/install a faithful player ZIP.
- Added `docs/vegetation/FIRST_BUILD_HANDOFF.md` with the PowerShell install command, baseline prerequisites, first-launch checklist, log location and rollback notes.
- Installer's existing atomic replacement and ZIP integrity checks remain in place. No tests, validators, CI, benchmarks, build, install or BeamNG run were executed.

**User action remaining:** run `py install.py --lang en --skip-ecoregion-artifacts` from the repository root with BeamNG closed, after confirming the official baseline `earthng_planet.zip` is installed. The command can auto-detect the standard BeamNG user folder; pass `--game-dir` if needed.

The first game launch is now the only meaningful validation left for this baseline. Runtime vegetation selectors and placement code remain unchanged.


### Rollback backup hardening

Updated `install.py` so every installation preserves the currently installed `earthng_planet.zip`. If the standard `.zip.backup` already exists, the installer creates a timestamped backup instead of silently reusing an older snapshot. This makes rollback correspond to the package immediately preceding the current install. Updated the handoff document accordingly.

No build or install was run.

## First in-game baseline feedback: deadwood road clearance (2026-12-17)

The user completed the first local BeamNG test after installing the baseline package. They reported that regional tree palettes are visibly distinct in Washington, Russia and Finland, vegetation stays out of water, and the map renders without an observed vegetation failure. This is the first user-confirmed in-game validation of the active generator/Flora foundation; the assistant did not launch the game.

Reviewed the committed `beamng.log` (about 1.96 MB). It records the EarthNG world extension loading and a landing in the Pacific Northwest. No Flora/biome/generator-specific Lua error was found in the targeted log scan. The log does contain unrelated third-party vehicle/mod JSON and JBeam errors, missing base-map texture reads, and D3D12 allocation warnings at shutdown; these are not evidence of a Flora runtime failure. The log is a long session log and includes unrelated game activity.

Confirmed the visible layers in source: the generator has separate forest understory, deadwood, flowers, fern, grass and slope-rock scatter paths; shore stones are emitted by the existing `shore.lua` / `WATER.plants` path. Some ground-cover models are stock BeamNG level assets; Flora Pack layers are conditional on installed assets.

Applied a narrow fix for the reported fallen-tree/road overlap: both Flora Pack deadwood and stock fallback deadwood now reject candidate points within 10 m of mapped road edges, using the generator's existing road-segment index (`bio.roadWithin`). This avoids a second road geometry/index and leaves tree, grass, density, weights and species selectors unchanged. It is a conservative deadwood-only exclusion; unmapped paths cannot be guaranteed clear. No tests, validators, CI, benchmarks or BeamNG runs were performed. The user must install and visually verify this focused change in-game.


## Highway-speed forest fill and grass-flicker investigation (2026-12-17)

Investigated the report that many trees appear only after slowing down and that ground grass flickers.

- Found an explicit deferred forest-fill policy in `world.lua`: up to twice the tree cap is held as fill candidates and only planted after the car has stayed below 13.9 m/s (50 km/h) for 1.2 s. This directly explains why some forest crowns are absent at highway speed and appear after slowing.
- Narrow adjustment: allow this existing fill path to operate up to 55.6 m/s (200 km/h), while reducing its per-pass placement cap from 120 to 60 items every 0.2 s. The existing 160 m fill radius, 3 s prediction lead, 75 m near exclusion, Forest queue and generator are unchanged. This is a conservative compromise, not a guarantee of full forest density above 200 km/h.
- The automatic tree detail scaler also reduces `$pref::TS::detailAdjust` with speed (down to 0.6 at 64 m/s); this is an existing LOD policy, not a species or generator selection change. It was left unchanged in this patch because the missing crowns are already explained by deferred fill and changing global detail could increase rendering cost.
- Grass is a separate path. `detail.lua` maintains distance hysteresis for grass cells; `turf.lua` uses the engine's GroundCover on a hidden TerrainBlock. Its moving-block path deliberately avoids a full `flushGroundCoverGrids` on every move because measured flushes cost roughly 80-210 ms of Render, and the still definitions (flowers/seeded heads/weeds) regrow on a flush or when newly created. No grass runtime setting was changed in this commit: a blind distance/density increase risks more frame-time spikes and does not establish the cause of the reported flicker.
- No generator, flora species pools, density, weights, material definitions or model assets were changed. No tests, validators, CI, benchmarks or BeamNG runs were performed. The user must install and test the forest-fill adjustment; grass flicker remains under investigation.

Runtime commit: 05477206d60cc675555f1b6e598154afddf5d802

## High-speed tree LOD replacement: first-use Forest kind warming (2026-12-17)

Follow-up investigation of the user's report that tree cards stayed at the lowest visual representation for long periods at highway speed.

- Confirmed that the very flat distant tree silhouettes are intentional far-tile cards: four triangles per crown, drawn from the far-tree atlas. They are the performance-cheap substitute while a near tile's actual Forest crowns are prepared. They remain visible until the near scene has been queued and the replacement transition completes; rebuild-all recreates these tile layers.
- Found a likely source of long replacement delays: the first Forest commit for each unseen model kind is a cold kind. The engine's deferred Ticking cost for a cold kind is documented by the existing probes as roughly 40-90 ms, and cold kinds are deliberately prevented from sharing a commit. Diverse/new regions can therefore leave far cards standing while many new model kinds are introduced one after another.
- Added M.forestWarmKind to use the same off-world keeper-crown technique already used by M.forestWarmStep, but on first discovery of a new near-scene Forest kind. The keeper is created outside the playable area, marks the kind warm, and allows its real crowns to join the existing bounded multi-kind commit. The existing keeper ceiling (LIMIT.forestWarm.max, 240) is respected.
- This does not change far-card geometry/materials, tree density, species selection, Forest commit cadence/budgets, LOD settings, tile radii or worker counts. It moves the already-required first shape warm-up ahead of the visible replacement and removes the cold-kind single-commit restriction for that model once warmed. It can reduce first-use replacement stalls; it does not turn genuinely distant far tiles into full-detail trees.
- No tests, validators, CI, benchmarks or BeamNG runs were performed. The user must verify in-game at 180 km/h and report whether near trees now replace the flat cards promptly. The speed-based $pref::TS::detailAdjust policy was intentionally left unchanged: raising it would increase mesh detail at distance and could reduce rendering performance, contrary to the request.

Runtime commit: ff60a16dadd27ffbd20cedd73ed14452eda51ff0


## Temporary tree-streaming rollback for same-location comparison (2026-12-17)

At the user's request, reverted the two experimental runtime changes made after the first in-game baseline so the same road/forest location can be compared against the original streaming behavior:

- Restored deferred forest fill to its prior threshold of 13.9 m/s (50 km/h) and 120 placements per pass. The later 55.6 m/s (200 km/h) threshold and 60-placement cap are removed.
- Removed the first-use `M.forestWarmKind` keeper creation and restored the prior `forestQueue(key)` path for near-scene Forest crowns.

Retained the deadwood-only 10 m mapped-road exclusion in `generator.lua` for both Flora Pack and stock fallback branches. Regional species selection, tree density/weights, grass/understory, far-tile cards, the existing far-to-near replacement queue, and the automatic distance/speed LOD policy were not changed by this rollback.

This is an A/B diagnostic build, not a claim that the flat-card symptom is fixed. It restores the earlier streaming behavior to determine whether either experimental change contributed to the reported late/low-detail trees. No tests, validators, CI, benchmarks or BeamNG runs were performed.

Runtime rollback commit: d5d14cdb8f65178f456be3c7e2eb9a6e1cb3183a


## Deterministic high-speed near-forest starvation fix (2026-12-17)

The user reproduced the same low-detail tree-card stretch on three drives at the same point west of Ashford, Washington. The source audit found a global native-stream scheduler defect rather than an Ashford-specific generator result:

- A late near-scene had priority `1.5e6 - ETA`, while far tiles start at priority `1e6`; therefore far decorative tiles could outrank near scenes whose full tree crowns were needed next.
- When the parked near-scene set filled and another near road was urgent, the overflow selector chose the *smallest* ETA among late scenes. That discarded the nearest scene, i.e. the exact tile the car was about to reach. Repeated road arrivals could reproduce the same low-detail strip at the same place.
- At high speed, the scheduler also increased the far worker share to five, paused remote near workers after the road from 45 m/s, shortened the near-scene look-ahead from 24 to 14 seconds, and stopped scheduling late scenes entirely from 55 m/s (about 198 km/h).

Applied a global scheduling correction in `native.lua`:

- Late near scenes now rank at `900000 + ETA`, ahead of far decoration (whose priorities begin at `1e6`), while normal on-time near-scene and urgent-road ordering remain unchanged.
- When the parked set overflows, the farthest late scene is now the one discarded; the nearest late scene is preserved instead of being repeatedly thrown away.
- The high-speed far-worker share is reduced from five to two, reserving more worker capacity for near scenes.
- Remote workers continue from the early road into the near scene until 80 m/s (288 km/h), instead of parking after the road at 45 m/s.
- The near-scene look-ahead tapers to 20 seconds rather than 14, and the hard late-scene cutoff moves from 55 m/s (198 km/h) to 110 m/s (396 km/h). The speed-based model LOD, generator density, species pools, and tree-card mesh/materials are unchanged.

This is a global scheduler fix; it does not special-case Ashford. The same logic applies to every streamed tile and road. It directly corrects the queue-priority inversion and the wrong overflow victim, but an in-game confirmation is still required. No tests, validators, CI, benchmarks or BeamNG runs were performed.

Runtime commit: 98c6ed8371a208ed03a45b991ad8ac14b50e7305


## Near-scene start starvation fix after repeat Ashford report (2026-12-17)

The user reproduced the same four-face far-tree cards after the previous native scheduler priority fix. A second audit traced a separate starvation gate in `world.lua`:

- `startScene` was only considered while the entire global spawn queue had fewer than 300 entries. A sustained queue of road/near-tile jobs could therefore prevent a road-ready near tile's scene from even being started.
- Even when considered, the scene was started only if its geometric distance was less than the next ready road's distance. A continuous stream of ready roads could keep winning and starve a scene already due on the predicted path.
- Far-tree cards are explicitly transferred to the near tile and kept until that near scene finishes; consequently a scene that never starts leaves the four-face cards visible.

Changed the scene-start gate globally:
- Always evaluate the nearest road-ready scene while native scene manifests are wanted.
- A scene whose predicted arrival is within `LIMIT.roadAhead` (18 seconds) may bypass the ordinary `#S.queue < 300` gate.
- The same due scene may bypass the comparison against the next ready road, preventing a steady road stream from starving it.
- The existing grave-backlog protection remains: when the unload backlog is deep, only a scene within `LIMIT.roadUrgent` (8 seconds) bypasses that protection.
- Only one scene is started per update call, as before. No tree generation, species, density, far-card geometry, LOD, or frame budgets were changed.

This corrects a distinct near-scene *start* starvation path that the earlier native worker-priority patch did not address. The Ashford location is not hardcoded; the rule applies to every streamed road tile. In-game verification is still required. No tests, validators, CI, benchmarks or BeamNG runs were performed.

Runtime commit: d3c74d77e6b4c383d636980a4e09f6cd36da04bd


## Restore scene queue-pressure gate after streaming regression (2026-12-17)

The user reported a severe long-drive regression after the near-scene start starvation change: initial near scenery improved, but vegetation progressively fell behind, broad areas loaded without nearby trees, and eventually map streaming stopped until respawn. The most direct new risk was the change that let due scenes bypass the global `#S.queue < 300` gate and the next-road ordering gate. This could enqueue near-scene work while the global spawn queue was already saturated.

Restored the established conservative scene-start policy in `world.lua`:
- Scene starts are again considered only while `#S.queue < 300`.
- A scene must again win the existing nearest-scene versus next-road distance comparison.
- The existing grave-backlog/urgent-scene check remains.
- The earlier `native.lua` priority and parked-scene corrections are retained for now; this isolates the highest-risk queue-bypass change rather than rolling back unrelated scheduler behavior.

This deliberately prioritizes stable world streaming over forcing near crowns to start under queue saturation. It may allow some flat far-tree cards to remain longer in overloaded areas; that tradeoff is preferable to unbounded queue growth and a stalled map. No tests, validators, CI, benchmarks or BeamNG runs were performed. The user must verify a longer drive in-game.

Runtime rollback commit: 3e4665d7053875b7f59edf30c3df25fa6761276c


## Restore baseline high-speed streaming balance (2026-12-17)

The user reported a progressive loss of streamed trees while driving at 140-170 km/h, followed by a complete world/terrain streaming stall after switching away from and back to the game. The requested target is to bring high-speed streaming reliability and visual coverage as close as possible to the established 1.3 baseline while preserving the vegetation improvements.

### Comparison finding

Compared with the repository's baseline `master` streaming scheduler, the feature branch had accumulated five high-speed policy changes in `native.lua`:

- `PATH.fastSeconds`: 14 -> 20 seconds, increasing near-scene look-ahead and the amount of near work requested.
- `PATH.sceneOff`: 55 -> 110 m/s, continuing expensive near-scene builds at much higher speeds instead of relying on the baseline far-tile representation.
- `REMOTE.farShareFast`: 5 -> 2 workers, reducing the worker share reserved for far ground at speed.
- `REMOTE.roadStopFrom`: 45 -> 80 m/s, allowing near-tile workers to continue beyond the road stage at speeds where the baseline parks them and frees capacity for far coverage.
- Late-scene priority and eviction were changed to promote late near scenes above far tiles and evict the farthest late scene instead of the baseline choice.

Taken together, these changes bias worker time toward detailed near scenes and away from the far ring. That is a poor trade at sustained high speed: the far ring is the safety net that keeps terrain and roads present while the detailed near scene catches up. The user's gradual degradation followed by an empty world is consistent with that imbalance, although the exact final runtime failure still requires a fresh log to prove.

### Change made

Restored the baseline `master` policy values and late-scene ordering/eviction in `mod/lua/ge/extensions/e2r/native.lua`:

- `fastSeconds = 14`
- `sceneOff = 55`
- `farShareFast = 5`
- `roadStopFrom = 45`
- Restored baseline late-scene rank and parked-scene eviction choice.

This makes the scheduler prioritize continuous far-ground coverage at high speed. Above the baseline scene cutoff, the far tiles' tree cards remain the expected lower-detail vegetation representation while full near scenes are deferred. This matches the user's successful 1.3-era behavior more closely: stable road/terrain coverage with most vegetation visible, even when not at full close-up detail.

### Explicitly preserved

- Regional/ecological tree selection and climate-specific vegetation work in `generator.lua`.
- Deadwood 10 m mapped-road exclusion.
- Existing forest, understory, grass, fern, flower, shore and rock systems.
- Existing tile generation, geometry, density, species pools, and spawn logic.
- The conservative `world.lua` scene-start queue cap. The unsafe queue-depth bypass remains removed.

### Verification status

- Source comparison and targeted replacement completed.
- No tests, validators, CI, benchmarks, or BeamNG runtime were run.
- In-game confirmation is still required, especially sustained 170-250 km/h driving and switching away from/back to the game.
- If the world stalls again, capture a fresh `beamng.log` from that exact session; the current source comparison identifies a strong scheduler regression candidate but does not prove the alt-tab-specific failure mechanism.

## Current-region Flora Forest warm-up

- Compared the current streaming runtime against `master` 1.3: `native.lua`, `workers.lua`, `pace.lua`, `predict.lua`, `tileworker.lua`, `terrain.lua`, `detail.lua`, `turf.lua`, and `far.lua` are byte-identical. The near-road/scene queue gates in `world.lua` also match the 1.3 logic; the remaining world-file differences are unrelated radar/taxi/UI work and comments.
- Found a specific cost in the vegetation path: Flora Pack shapes deliberately remain one ForestItemData kind per model. The first live commit of a cold kind can trigger a large engine Ticking cost. Existing persistent warm-up only covers kinds saved from earlier sessions, so species selected for a new ecological zone can still be cold during the first drive there.
- `M.forestWarmLoad` now prepends up to 16 Flora Pack shape paths from the current landing manifest's already-selected `warmShapes` list. They are processed by the existing bounded landing warm-up (`forestWarmStep`, 30 ms target per frame, existing 8 s maximum wait) and registered in the same persistent met-kind list.
- This changes neither generator selection nor spawn positions, species pools, density, weights, vegetation layers, road clearance, or far/near geometry. It only prewarms up to 16 models already selected for the landing's current flora zone, before the player starts driving.
- Added a safe path for a missing/empty prior warm-list file: current-region species are still queued for warm-up instead of returning early.
- Verification: source-level checks only. Confirmed the landing manifest carries `warmShapes`, the generator includes current-zone Flora Pack shapes in that list, and the warm-up consumes the list during the spawning phase. No repository tests, validators, CI, benchmarks, or BeamNG run were started. The change is not yet confirmed in-game.
