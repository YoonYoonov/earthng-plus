# First Build Runtime Foundation Audit

**Date:** 2026-12-17  
**Branch:** `feature/earthng-1.3-radar`  
**Scope:** Read-only inspection of the active runtime vegetation call path. No tests or game launch.

## Result

The repository already has a real, active vegetation path in the native release runtime. The original climate/regional flora selector is not merely a design document: it is required by the generator and called during ordinary tile generation. Therefore the first game test does not need the Phase 7 registry/resolver/bootstrap to be wired in.

The immediate task should be to package and test the existing baseline, not to write another selector. Do not add a new runtime layer until the user has observed this baseline in BeamNG.

## Verified runtime call path

1. `world.lua` selects native release mode and requires `ge/extensions/e2r/native`.
2. `native.lua` requires `generator.lua`; its tile-build options carry the region's `geo` transform, tile size, nature settings, map look and optional explicit `floraZone`.
3. `native.lua` invokes `generator.build(cells, i, j, options)` for the tile (directly or through the existing worker route, which uses the same generator/options contract).
4. `generator.lua` loads `biome.lua` and `flora.lua` through protected `require` calls. Flora is enabled when the module exists, `options.flora ~= false`, a geographic transform exists, and the selected tree look is default/regional.
5. The per-tile `bio.zone(x,y)` resolves the Ukraine geographic zone with `flora.zone`, or a supported climate/world zone through `biome.at` and `flora.worldZone`. Results are cached in 100 m bins.
6. Forest stand selection uses OSM leaf/wood tags when available, elevation, wetland type and proximity to mapped water/wetland boundaries. `bio.standAt` caches 16 m stand results and calls `flora.stand`.
7. The tree candidate path calls `flora.tree` or `flora.undergrowth`, then `flora.plant`; managed park/garden/town candidates use `flora.planted`. A successful model is sent through the generator's existing `static(...)` placement collector.
8. Forest understory, deadwood and optional small-plant layers use the existing scatter paths. Flora Pack layers are optional; when unavailable, the generator retains its stock scatter/fallback behavior.

Key source locations inspected:

- `world.lua`: native release selection and module loading.
- `native.lua`: tile options and generator invocation around the native tile-build path.
- `generator.lua`: vegetation sets and Flora/biome loading near lines 480-1120; per-tile climate/zone/stand context near 21350-21535; species selection and tree placement near 25800-25980 and 26470-26535; understory/ground-layer scatter near 26930-27020; public `M.build` entry near 27124.
- `flora.lua`: model manifest/VFS/stock fallback near 230-444; Ukraine zones and global climate profiles near 488-640; stand resolver near 729-762; world-zone gating near 780-815; tree, understory and planted selection near 818-880.
- `biome.lua`: climate grid, place classification and region-coordinate conversion.

## Existing water and riparian behavior: do not duplicate

The generator already builds a water/wetland edge index from mapped areas:

- `bio.WET` includes `water` and `wetland` area kinds.
- `bio.wet(x,y)` uses `bio.band` to identify points within the existing 24 m reach of those boundaries.
- `bio.standAt` routes nearby non-bog stands to the zone's wet species list (typically alder/willow); a tagged bog explicitly selects the conifer/stunted-bog path.
- Wetland candidates are treated as wet by kind, and the existing water/shore subsystem separately handles water surfaces and bank plants.
- The forest understory and tree candidate paths call these existing context functions.

This is already the original placement-side riparian rule. It is not a full hydrological habitat classifier (e.g. Amazon várzea vs igapó), but adding another generic river-distance suppression or tree-selection layer now would duplicate active logic and risk conflicting behavior.

## Asset and fallback contract

- `flora.lua` reads the optional Flora Pack manifest and checks each model through VFS, accepting either `.dae` or compiled `.cdae`.
- If a species has no installed Flora Pack model, `STOCK[species]` is used where defined and each stock model is also checked through VFS.
- Species with no valid model are excluded from weighted choices; `flora.plant` returns nil if no model is available.
- Generator-level climate/vegetation sets use `VEG.have` and their existing role-appropriate fallback table. Do not bypass these functions or replace the generic `static()` collector.
- The PNW zone is explicitly backed by stock game tree assets (`stock = true`) and has an existing partial Flora selector link. This makes it a plausible first regional path to observe, but it does not prove every referenced shape/material exists in the user's install or that the visual palette is approved.
- Tropical rainforest remains deliberately withheld from the global Flora world-zone selector; generic tropical/cultivated entries are not applied to Amazonia by climate alone.

## What is active vs not active

### Active in the current generator

- Existing climate classification and per-tile geographic conversion.
- Existing Ukraine regional zone selection.
- Supported global climate/world-zone selection, subject to Flora's ownership/evidence gates.
- Existing OSM forest/wood/wetland/water context, stand selection and tree/understory species choice.
- Existing managed tree selection for towns, parks, gardens, orchards and mapped rows.
- Existing model availability checks, stock fallback, optional Flora Pack layers and static placement collector.
- Existing native tile streaming and generator invocation.

### Not connected to the active generator

- `vegetation_context.lua` explicit community/habitat resolver.
- `vegetation_registry.lua` 11-profile registry.
- Schema-v2 habitat dataset reader/runtime adapter.
- One-shot vegetation context bootstrap.
- RESOLVE/WorldCover/DEM evidence artifacts and their offline builders.

These modules remain useful future expansion infrastructure, but they are not prerequisites for the first baseline game launch. Do not claim they influence current spawns.

## Risks to carry into the first game test

1. This was a code-path audit only. No Lua execution, VFS inspection in the user's install, asset rendering or BeamNG behavior has been verified.
2. The actual presence of stock level assets and optional Flora Pack models is install-dependent. The code has VFS checks and fallback, but the user's mounted asset set must be observed in game.
3. Global climate profiles are intentionally conservative and sometimes broad proxies. The first test checks that the system functions, not that every region is ecologically complete.
4. Flora Pack ground layers are optional and are only used where the existing layer path is enabled; missing pack layers should not be interpreted as a failure of baseline tree spawning.
5. The generator is large and sensitive to LuaJIT local/upvalue limits. No broad refactor is justified by this audit.
6. The native runtime can build tiles through worker VMs. The user's first launch should exercise the normal release route, not a standalone script.

## Decision and next step

**Do not change generator, flora, biome, density, weights, spawn pools or riparian rules for the first baseline test.**

The active path is already present. Proceed to a focused package/load-path audit and first-build handoff using the current selector defaults. The user's BeamNG run is the first actual runtime validation. Only after that observation should a concrete failure or a demonstrated coverage gap justify code changes.

## Verification policy

No repository tests, validators, CI, benchmarks, source downloads, production artifacts or BeamNG launch were performed for this audit. Findings are based on source inspection only.


## Focused package/load-path audit

Inspected `install.py`, `earthng/build_mod.py`, `Rebuild.bat` and `docs/NATIVE_MODS.md`.

- The supported player package is the existing `earthng_planet.zip`; the native release runtime is not installed as an unpacked Python application.
- `install.py` first attempts the full source build. If the private planet art assets are absent, it overlays every file under this checkout's `mod/` tree and generated level files onto the user's already-installed `earthng_planet.zip`.
- The overlay checks the source archive, checks the output ZIP CRC, verifies required runtime entries, backs up the previous installed ZIP and verifies the installed ZIP after replacement.
- Optional RESOLVE query artifacts are copied as a separate unpacked package only if all expected files exist. They are not required for the existing generator/Flora baseline; in their absence the installer reports that they were not installed and leaves any existing package untouched.
- The script requires the user's local BeamNG user folder and installed baseline planet ZIP. This remote repository session cannot access that local ZIP or create a faithful player package from it. The full rebuild also requires private developer assets absent from the repository. No build/install was attempted and no GitHub workflow was triggered.

**Handoff implication:** the first build can use the existing supported `python install.py --game-dir <BeamNG user folder>` path on the user's machine once the audit is complete. It will overlay this branch's `mod/` runtime onto the installed planet ZIP, then the user restarts BeamNG. Do not install the optional RESOLVE artifacts for this first baseline test.
