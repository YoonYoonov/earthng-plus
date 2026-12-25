# NextGen Terrain — Progress and Handoff Log

This file is the persistent working journal for the NextGen Terrain initiative. Update it whenever work starts, a meaningful step completes, a decision changes, a blocker appears or the next action is redefined.

**Authoritative plan:** [NEXTGEN_TERRAIN_PLAN.md](NEXTGEN_TERRAIN_PLAN.md)  
**Historical exploratory plan:** [DEM_INTEGRATION_PLAN.md](DEM_INTEGRATION_PLAN.md)  
**Working branch:** `feature/nextgen-terrain`  
**Base branch:** `stable/0.2`  
**Repository:** `YoonYoonov/earthng-plus`

## 1. Mission reminder

Build a terrain subsystem for EarthNG Plus that approaches the terrain quality, source quality, ground appearance and distant visibility of BeamNG.Earth while preserving EarthNG's existing buildings/models/materials, roads/materials, bridges, tunnels, vegetation assets, world-generation systems, Lua runtime and ZIP-mod workflow.

Do not confuse “copy the terrain experience” with “replace the whole mod”. Terrain is the target of change. Existing EarthNG content systems are protected by default.

## 2. Current status

**Overall status:** Planning / baseline audit started  
**Current phase:** Phase 0 — Branch and baseline freeze  
**Implementation status:** No terrain code has been changed as part of this initiative yet.  
**Runtime status:** No experimental build has been installed or tested.  
**Release status:** Nothing merged or released.

## 3. Work completed

### 2026-12-25 — Initiative created

- Created branch `feature/nextgen-terrain` from `stable/0.2`.
- Confirmed the branch exists in `YoonYoonov/earthng-plus`.
- Created the master plan `docs/NEXTGEN_TERRAIN_PLAN.md`.
- Created this persistent progress/handoff log.
- Read the existing `docs/DEM_INTEGRATION_PLAN.md`; it is retained as historical context and is superseded in scope by the NextGen Terrain master plan.
- Re-read the current branch versions of `README.md`, `earthng/fast_dem.py`, `earthng/est_dem.py` and `earthng/build_copernicus_dem_resolve_zonal.py`.

### Baseline facts confirmed from inspected files

- The README describes EarthNG as generating roads, buildings and terrain from OSM and elevation data. It says the game runs in Lua with installed ZIP mods and that no companion server is required.
- `earthng/fast_dem.py` downloads/caches AWS Open Data Terrarium z12 PNG tiles. Its own comments identify the Terrarium source as SRTM-derived. It decodes Terrarium heights and contains explicit handling for known extreme seam artefacts.
- `earthng/est_dem.py` integrates Estonia's Maa- ja Ruumiamet 10 m DTM into cached Terrarium tiles, reprojects it, feathers the edges and preserves original tiles for repeatable burns.
- `earthng/build_copernicus_dem_resolve_zonal.py` analyses Copernicus DEM data against a RESOLVE/tile-intersection workflow. Its existence alone does not establish that Copernicus is the active runtime DEM source.
- The complete production path from downloaded DEM to final terrain mesh/assets and Lua runtime has not yet been traced in this phase.

## 4. Current architecture understanding (incomplete)

Known starting points:
- Global/legacy elevation acquisition and cache: `earthng/fast_dem.py`.
- Estonia high-resolution DTM integration: `earthng/est_dem.py`.
- Copernicus analysis utility: `earthng/build_copernicus_dem_resolve_zonal.py`.
- Existing exploratory integration constraints: `docs/DEM_INTEGRATION_PLAN.md`.

Still to discover and document:
- all callers of the DEM acquisition scripts;
- terrain readers, mosaic/profile classes and country/region builders;
- exact output grid, CRS, vertical datum, interpolation and quantization;
- terrain mesh/heightmap asset generation;
- tile manifest and pack schema;
- Lua runtime terrain loading, visibility, culling and LOD;
- road/bridge/tunnel/building vertical reconciliation;
- current material/biome/ground-cover assignment;
- baseline generation and runtime performance.

Do not treat the list above as a complete architecture map until each connection is verified in code.

## 5. Reference project investigation queue

Reference repository: [TecnaGamer/BeamNG.Earth](https://github.com/TecnaGamer/BeamNG.Earth)

Initial files to inspect and pin to a commit:
- `server/dem.py`
- `server/mtarchive.py`
- `server/mtrelease.py`
- `server/dsmground.py`
- `server/hrdem.py`
- actual terrain mesh/tile/LOD/streaming/rendering implementation (locate by repository search and trace runtime calls).

Questions to answer:
- Which data sources are used in production, and under what regional priority rules?
- How are Mapterhorn PMTiles accessed and versioned?
- How are vertical datums reconciled?
- How are DSMs converted toward bare-earth terrain?
- What output grid and sampling convention are used?
- Which code produces far terrain and horizon continuity?
- Which parts depend on BeamNG.Earth's server and cannot be transplanted directly?
- What are the source-code and data licences for each component?

## 6. Decisions and constraints

- Keep all work on `feature/nextgen-terrain` until reviewed.
- Preserve EarthNG building models/materials, road geometry/materials and existing world systems by default.
- Keep the current no-companion-server runtime model unless a separately approved architecture decision changes it.
- Do not assume all Mapterhorn inputs share one licence.
- Do not assume all sources are bare-earth DTM; distinguish DSM from DTM.
- Do not infer metre-level accuracy from output pixel spacing.
- Do not assume Copernicus is active in the runtime just because an analysis script exists.
- Do not start with a wholesale renderer/runtime rewrite. First trace the current system and identify the actual visibility bottleneck.
- Keep old DEM path available for A/B comparison and rollback during implementation.

## 7. Blockers / open questions

No confirmed blockers yet. The following are open investigations, not assumed facts:

1. What is the exact current DEM-to-terrain runtime path?
2. Which BeamNG.Earth modules actually control distant terrain visibility and LOD?
3. Which Mapterhorn source layers are active in the relevant regions, and what are their exact redistribution licences?
4. What vertical datum does each current EarthNG output use?
5. How does EarthNG currently attach roads, buildings, bridges and tunnels to terrain Z?
6. What are the current terrain mesh resolution and visible-distance limits?
7. Which terrain material assets/shaders are currently used and how are they selected?

## 8. Next actions (do these in order)

- [ ] Trace all imports/callers of `fast_dem.py` and `est_dem.py`.
- [ ] Trace terrain profile/mosaic readers and region/country build pipeline.
- [ ] Identify the exact generated terrain files and their manifest references.
- [ ] Trace the Lua runtime from map load to terrain rendering/LOD/culling.
- [ ] Record CRS, horizontal grid, pixel convention, vertical datum, units, interpolation and quantization.
- [ ] Pin the BeamNG.Earth commit and trace its DEM, Mapterhorn, DSM filtering and far-LOD implementations.
- [ ] Build a source/licence/coverage/vertical-datum registry.
- [ ] Select an Alpine pilot region and fixed comparison camera/route.
- [ ] Capture baseline screenshots and generation/runtime performance metrics.

## 9. Session handoff checklist

At the start of every new work session:
1. Read this file first.
2. Read `docs/NEXTGEN_TERRAIN_PLAN.md`.
3. Check the current branch and latest commit before editing.
4. Re-read the files relevant to the next action; do not trust stale summaries.
5. Update the status and next actions here before ending the session.
6. Never claim code, builds, tests or GitHub changes succeeded unless a tool result confirms it.

At the end of every work session:
- append dated work completed;
- record files changed and commit/PR references if available;
- record commands/tests and exact outcomes;
- record decisions, unresolved issues and risks;
- update checkboxes and next actions;
- state clearly whether runtime/game testing was performed.

## 10. Change log

- **2026-12-25:** Initial journal created. Branch created from `stable/0.2`; master plan and baseline notes added. No implementation changes or game tests performed.
