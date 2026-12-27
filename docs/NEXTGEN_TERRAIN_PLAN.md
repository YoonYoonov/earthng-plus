# NextGen Terrain — Master Implementation Plan

Status: **Planning / baseline audit started**  
Working branch: `feature/nextgen-terrain`  
Base branch: `stable/0.2`  
Target project: EarthNG Plus  
Reference implementation: [BeamNG.Earth](https://github.com/TecnaGamer/BeamNG.Earth)  
Primary reference data catalogue: [Mapterhorn](https://mapterhorn.com/)

> This is the authoritative plan for the NextGen Terrain initiative. It supersedes the earlier exploratory scope in [DEM_INTEGRATION_PLAN.md](DEM_INTEGRATION_PLAN.md). That file remains as historical context; decisions and execution status belong here and in [NEXTGEN_TERRAIN_PROGRESS.md](NEXTGEN_TERRAIN_PROGRESS.md).


---

## 0. Architecture reset — 2026-12-26

**This section supersedes earlier wording that treated BeamNG.Earth mainly as a source of DEM/LOD ideas. The target is now a source-level port of its complete terrain presentation pipeline, adapted to EarthNG Plus.**

### 0.1 Reference revision and licence

- Upstream: [TecnaGamer/BeamNG.Earth](https://github.com/TecnaGamer/BeamNG.Earth)
- Audited revision: `8c09ea1d64a49fd1f9ee9e0eda95ba7edce76d9b`
- Repository licence at that revision: MIT.
- Code porting is permitted subject to retaining the upstream copyright and MIT licence notice in copied/substantially copied files and the distribution. This does **not** automatically license third-party datasets, generated map data, imagery, textures, models, fonts or other bundled assets; each remains subject to its own provenance and licence review.
- Pin the upstream revision for the first port. Do not silently track upstream `main`.

### 0.2 Product decision

The previous implementation-first strategy is retired. Existing NextGen files are prototypes and research assets, not an architectural constraint. Reuse them only where a line-by-line comparison proves equivalence or a clear EarthNG-specific advantage.

The desired result is:
- BeamNG.Earth-grade terrain shape, elevation fidelity, ground appearance, near/far continuity, distant visibility, horizon treatment, terrain LOD and streaming behaviour;
- BeamNG.Earth-grade distant representation of forests, built-up areas, tall structures and other landscape features where those systems are part of the reference terrain view;
- EarthNG Plus buildings and their authored meshes/materials, roads and markings/materials, junctions, bridges, tunnels, vegetation assets, props and existing world content retained as the near/mid-field content;
- existing EarthNG ZIP-mod workflow and no mandatory companion server at game runtime.

### 0.3 Upstream systems confirmed in source

The audited upstream tree contains a coupled client/server/native implementation, not one far-mesh script:

1. **Near terrain and physics:** `mod/.../terrain.lua`, `terrainfiles.lua`, `terrainpatch.lua`; server `heightmap.py`; native `terrainblock.rs`. The reference uses a world-locked height lattice and a moving TerrainBlock for collision, with visual terrain handled separately in mesh mode.
2. **Dynamic far terrain:** client `farfield.lua`, `horizon.lua`, `geotile.lua`, `tileindex.lua`; server `farfield.py`, `farpvs.py`; native `farglobal.rs`, `farlocal.rs`, `fartex.rs`. The local quadtree has L0–L9 levels; optional horizon selection extends to L10 and computes a line-of-sight radius from camera height and terrain maxima. The reference server documents an 80 km default radius and a horizon mode that can reach 1,500 km. This is fundamentally different from EarthNG's five concentric geometry-clipmap levels.
3. **Atomic LOD transitions and streaming:** grouped tile swaps, hysteresis, prefetch, visibility/PVS selection, bounded creation/deletion budgets, resource ownership and recovery across reconnects. These behaviours must be ported together; copying only the mesh selection formula is insufficient.
4. **Terrain data and ground correction:** `dem.py`, `dsmground.py`, `mtarchive.py`, `mtrelease.py`, `hrdem.py`, `heightmap.py`, `genground.py` and the associated native readers/builders. Validate source coverage, DTM/DSM class, vertical reference and licensing per region.
5. **Landscape appearance:** far texture generation, material/texture binding, ground classification, canopy/forest representation, town/building coverage and terrain-specific shading. Preserve EarthNG's authored material library where possible, but adapt the reference's far-ground representation and texture preparation as a coherent subsystem.
6. **Distant content:** inspect and port the relevant reference object/vegetation streaming and stand-in systems separately from terrain geometry. Far terrain alone cannot reproduce distant houses, tree crowns or landmarks.
7. **Native acceleration:** upstream `native/earthfast` contains Rust/PyO3 terrain, DEM, mesh and texture kernels. Port required source modules and build integration where compatible; do not assume Python wrappers alone reproduce its output or performance.

### 0.4 Runtime-server constraint and offline adaptation

BeamNG.Earth's reference implementation explicitly uses a companion server (`server/README.md`, protocol 4) to generate and stream heightmaps and far tiles. EarthNG Plus must not acquire a mandatory companion-server dependency.

Therefore port the reference's **algorithms, data contracts and client behaviour**, while moving the producer side into EarthNG's existing offline country/map build:
- generate the reference-compatible terrain and far-tile products during map build/export;
- store them in versioned, indexed map-pack assets with deterministic manifests and checksums;
- have the EarthNG Lua runtime select, load, prefetch, swap and retire local packaged tiles using the ported LOD/horizon logic;
- use bounded background generation only during the existing map download/build/install workflow, never require a separate process while driving;
- if a specific upstream feature cannot operate without its live server, document the exact dependency and implement an offline equivalent before calling that feature ported.

This constraint is a deliberate adaptation, not permission to fall back to the old five-level renderer.

### 0.5 Preserve the EarthNG content contract

Terrain changes may alter ground elevation and terrain materials, but must not silently regenerate or replace EarthNG buildings, roads, bridges, tunnels or authored assets. The integration layer must:
- keep EarthNG object IDs, XY positions, meshes, texture/material references and road topology;
- regenerate dependent road profiles and terrain clearances from the new ground surface;
- preserve bridge deck elevations and tunnel portals/bores while correcting riverbanks, coastlines and terrain intersections;
- keep near terrain, far terrain and EarthNG objects in one coordinate/vertical reference;
- retain BeamMP compatibility and the current stable `development` branch untouched.

### 0.6 Required port order and acceptance gates

1. **Architecture inventory:** trace every upstream client, server and native dependency from entry point to generated asset; classify each as port, offline-build replacement, EarthNG-preserved or excluded with reason.
2. **Reference baseline:** create a reproducible Alps/Switzerland comparison at identical coordinates, camera, FOV, weather and time. Record far terrain silhouette, visible distance, tile transitions, distant forests/towns, river profiles, vertical error and frame-time/memory.
3. **Terrain data pipeline:** port acquisition, source classification, regional DTM selection, DSM correction, vertical alignment, mosaicking and heightmap encoding. Do not equate upsampling with accuracy.
4. **Near terrain and geometry:** port the world-locked sampling lattice, mesh/physics separation, edge continuity, normals and water/river/coastline treatment.
5. **Far terrain and horizon:** replace the current five-level clipmap with the reference quadtree/horizon model and its matching mesh simplification, error metric, curvature, culling, texture and seam rules.
6. **Far landscape content:** port/adapt distant forest canopy, built-up silhouettes, landmarks and object LOD while preserving EarthNG's actual near/mid-range models and materials.
7. **Runtime streaming:** port atomic swaps, hysteresis, prefetch, visibility selection, frame budgets, cache ownership and BeamMP-safe lifecycle.
8. **Packaging and migration:** version all new assets, update installer exclusions/overlays so the runtime cannot be paired accidentally with stale map/far assets, and provide deterministic rollback.
9. **Acceptance:** compare against the pinned upstream build and EarthNG baseline; no release claim until visual, elevation, seam, streaming, performance and BeamMP gates pass.

### 0.7 Current prototype disposition

- Current `mod/lua/ge/extensions/e2r/far.lua` (100 m base, five nested levels, ~100 km view) is **not** the target architecture. Keep it only as a rollback/reference implementation until the port replaces it.
- Current `mapterhorn_*.py` adapters and DEM filters are candidates for reuse, not assumed correct merely because they exist. Compare them against upstream source handling and output contracts.
- Current NextGen build marker `BUILD 1` identifies a prototype package only; it is not evidence that the BeamNG.Earth terrain architecture has been ported.
- The previous claim that a 100 m / five-level far raster is an adequate approximation is withdrawn.


## 1. Vision and non-negotiable product goal

Build a terrain and landscape system for EarthNG Plus that approaches or exceeds the terrain experience of BeamNG.Earth while preserving the parts of EarthNG that already define its identity and quality.

The intended result is a deliberate hybrid:

- **Terrain, elevation, terrain coverage, terrain appearance, terrain streaming/visibility and terrain LOD:** port the verified BeamNG.Earth implementation as a coherent subsystem wherever compatible, with an explicit offline-build replacement for its companion-server producer path.
- **Buildings and their meshes, building generation, road geometry and road materials, junctions, bridges, tunnels, sidewalks, street furniture, vegetation assets, signs, traffic, UI and the existing EarthNG world-generation experience:** retain EarthNG Plus behaviour and assets unless a separately reviewed change is necessary for terrain compatibility.
- **Integration:** preserve the EarthNG map-pack format only where it can carry the required reference-compatible assets; evolve the pack schema and Lua runtime as needed. Keep the existing generator/installer/ZIP-mod workflow and do not make a companion server a runtime requirement.
- **Safety:** all work happens on this feature branch until explicitly reviewed and merged. Existing stable output must remain reproducible and recoverable.

The phrase “terrain like BeamNG.Earth” is a product target, not permission to copy its entire architecture blindly. We will identify which outcomes come from source data, which come from processing, which come from rendering/LOD, and which come from streaming. We will port only the components that are needed and compatible with EarthNG.

## 2. Scope boundaries

### 2.1 In scope

1. Global elevation coverage using the best legally usable sources available for each region.
2. Regional high-resolution DTM/DEM/LiDAR integration where coverage and licensing permit.
3. Source selection, mosaicking, reprojection, vertical datum handling, resampling and seam treatment.
4. DSM-to-ground processing where a source contains buildings or vegetation and a safe ground estimate can be produced.
5. Terrain mesh generation, tile-edge continuity, normals, slope handling and appropriate geometric detail.
6. Terrain texturing/material selection, ground-cover classification and visual consistency with EarthNG's existing materials and biome systems.
7. Distant landscape representation, terrain LOD, horizon continuity, culling and streaming/visibility behaviour.
8. Compatibility with roads, bridges, tunnels, sidewalks, buildings, foundations, props and existing object coordinates.
9. Data provenance, attribution, licence records, reproducible caching and source updates.
10. Automated validation, visual test scenes, performance profiling, packaging and rollback.

### 2.2 Explicitly out of scope unless separately approved

- Replacing EarthNG's building models, building generator or building materials with BeamNG.Earth equivalents.
- Replacing EarthNG road meshes, lane markings, road materials, junction generation or road metadata wholesale.
- Replacing the complete EarthNG Lua runtime or map-pack installation model.
- Requiring BeamNG.Earth's companion server, API, cache service or deployment stack in a released EarthNG mod.
- Changing XY positions or topology of existing roads, buildings and placed objects merely to conceal terrain defects.
- Shipping third-party source data or derived rasters without a verified redistribution right.
- Claiming globally uniform metre-level accuracy where the underlying source does not provide it.

### 2.3 Preserve-by-default contract

Unless a test proves a change is essential and it is approved explicitly, preserve:

- building footprints, generated meshes, placement, rotations, dimensions, materials and texture references;
- road and sidewalk XY alignment, topology, lane layout, junction connections, markings and material assignments;
- bridge and tunnel route geometry and metadata;
- vegetation/building/street-prop placement logic and existing asset libraries;
- EarthNG pack schema, identifiers, installer expectations, Lua interfaces and user-facing controls.

Terrain Z may change. That is the purpose of this initiative. But every Z-dependent feature must be reconciled intentionally rather than silently moved.

## 3. Reference architecture and lessons to investigate

BeamNG.Earth is a reference for outcomes and selected techniques. The initial code-reading targets are:

- `server/dem.py`: source selection and DEM access;
- `server/mtarchive.py` and `server/mtrelease.py`: Mapterhorn PMTiles/archive access and release metadata;
- `server/dsmground.py`: filtering DSM-like surfaces toward ground terrain;
- `server/hrdem.py`: Canadian high-resolution terrain integration;
- the repository's terrain rendering, tile, LOD and streaming code, to be located and traced before any design is finalized.

Do not assume the reference code's current behaviour from filenames or README claims alone. For every adopted idea, record the exact upstream file, function, commit/revision inspected, licence and the reason it is suitable for EarthNG. Reimplementing an algorithm may be preferable to importing a tightly coupled server subsystem.

### 3.1 Separate the terrain problem into layers

Treat the system as distinct, testable layers:

1. **Source catalogue:** what data exists, where, when, with what resolution, vertical datum and licence.
2. **Acquisition:** download, archive/COG/PMTiles reading, range requests if appropriate, retries, integrity checks and caching.
3. **Canonical terrain model:** common horizontal CRS/grid convention, units, vertical reference and nodata representation.
4. **Source fusion:** priority rules, regional overrides, mosaicking, feathering and seam reconciliation.
5. **Ground correction:** removal/attenuation of buildings and vegetation where the source is a DSM, with conservative preservation of real landforms.
6. **EarthNG adaptation:** resample/crop to EarthNG's native tile and region frame, preserve tile identities and map-pack contract.
7. **Geometry:** mesh generation, normals, edge matching and terrain-to-road/structure constraints.
8. **Appearance:** material/biome/ground-cover assignment, slope/altitude masks, texture scale and colour continuity.
9. **Distance representation:** LOD hierarchy, horizon treatment, culling and streaming.
10. **Runtime and packaging:** Lua integration, asset references, mod ZIP layout, memory lifecycle and compatibility.
11. **Validation and observability:** metrics, debug exports, manifests, automated tests and reproducible comparisons.

## 4. Source strategy and data governance

### 4.1 Candidate source families

The initial source catalogue must investigate, but is not limited to:

- **Mapterhorn composite terrain:** investigate its exact regional composition, archive format, coverage, release/version metadata and attribution catalogue. It may provide a strong route to combining global and national/regional elevation products.
- **Copernicus DEM GLO-30 / GLO-90:** global fallback candidates. Confirm whether each product is DSM or DTM-like for the relevant release and region; do not treat surface height as bare earth without checking.
- **NASA SRTM and AWS Terrain-RGB/Terrarium:** useful global fallback/legacy comparison sources. EarthNG's current `fast_dem.py` documents its Terrarium source as SRTM-derived; this is not equivalent to a new high-resolution LiDAR source.
- **USGS 3DEP:** investigate national elevation and LiDAR products, their coverage, point/DEM resolution, vertical datum and redistribution terms.
- **NRCan HRDEM:** investigate Canadian high-resolution bare-earth terrain, product variants, coverage, datum and licence.
- **European national mapping agencies:** investigate open DTM/LiDAR/DEM products country by country, including Ireland, Estonia, Finland, Sweden, Norway, Denmark, Germany, France, Switzerland, Austria, Belgium, the Netherlands, Poland, Czechia, Slovakia, the Baltics and other relevant countries.
- **Other national/regional datasets:** add Australia, New Zealand, Japan, South Korea, Brazil and other regions when reliable open data is identified.

This is a research queue, not a claim that every named dataset is present in Mapterhorn or in BeamNG.Earth's active production path. Verify actual usage from the reference code and source manifests.

### 4.2 Source registry

Create a machine-readable source registry (format to be selected after inspecting existing EarthNG manifest conventions). Every source entry should record:

- stable source ID and human-readable name;
- provider and official landing page;
- geographic coverage and coverage geometry/version;
- product name, edition, acquisition date and publication date where available;
- nominal and effective horizontal resolution;
- horizontal CRS and coordinate epoch if relevant;
- vertical datum, geoid model and units;
- data type: DTM, DSM, point cloud, contour-derived DEM, imagery-derived elevation, etc.;
- known artefacts, voids, quality flags and accuracy statement;
- licence identifier, exact licence URL, attribution text and redistribution/derivative obligations;
- access method, API/rate limits, authentication requirements and expected availability;
- checksum/version metadata and last verification date;
- processing steps applied and output products derived from it.

### 4.3 Licensing rules

No source is approved merely because it can be downloaded without a payment screen.

For every dataset and every code component, verify separately:

- permission for commercial use;
- permission to modify and create derivative products;
- permission to redistribute source data and derived tiles inside a public mod;
- attribution wording and placement requirements;
- share-alike or notice-preservation obligations;
- restrictions on bulk download, caching, API use or mirroring;
- whether the licence applies to the dataset itself, metadata, service or only a particular release.

Maintain attribution in both human-readable documentation and pack metadata where practical. Do not infer the licence of a regional source from Mapterhorn's overall licence or from another country's source. If redistribution rights are unclear, use that data only for local testing until clarified.

### 4.4 Source priority policy

Use a documented, deterministic priority system, not an informal “highest resolution wins” rule. Consider:

1. legal permission for the intended distribution;
2. source type and whether it represents bare earth;
3. measured quality/vertical accuracy and acquisition recency;
4. native resolution and sampling characteristics;
5. coverage completeness and edge behaviour;
6. vertical datum compatibility;
7. artefacts and known failure modes;
8. stability/versioning and acquisition reliability.

A 1 m DSM with roofs and trees is not automatically better than a 5 m bare-earth DTM. Source ranking must be region-aware and quality-aware.

## 5. Current EarthNG baseline to preserve and understand

The branch baseline must be audited before implementation. Current inspected files include:

- `earthng/fast_dem.py`: downloads/caches AWS Terrarium z12 PNG tiles, decodes/encodes Terrarium heights and repairs known extreme seam artefacts. Its comments identify the source as SRTM-derived. The z12 grid is a sampling limit; upsampling it does not create new terrain detail.
- `earthng/est_dem.py`: integrates Estonia's Maa- ja Ruumiamet 10 m DTM into cached Terrarium tiles, with reprojection, edge feathering and preservation of original tiles. Its documentation identifies the source and licence.
- `earthng/build_copernicus_dem_resolve_zonal.py`: analyses Copernicus DEM evidence against a RESOLVE/tile intersection workflow. Its presence does not prove that Copernicus is already the active runtime terrain source.
- `docs/DEM_INTEGRATION_PLAN.md`: earlier exploratory integration constraints; retained as historical context.

The audit must trace every caller and data product after these scripts: cache layout, profile/mosaic readers, country builder, exported height grid, mesh/terrain assets, pack manifests and Lua runtime. Do not assume a script is on the production path until its callers and outputs prove it.

## 6. Coordinate, grid and vertical-datum contract

Before blending sources, write down the complete EarthNG coordinate contract:

- global geographic convention and longitude wrapping;
- projected CRS and local origin used by each generated region;
- tile dimensions, tile size, row/column orientation and pixel-centre convention;
- horizontal units and vertical units;
- height sign convention and nodata representation;
- interpolation kernel and edge sampling convention;
- output precision, quantization and compression;
- vertical datum of current EarthNG terrain and all candidate sources;
- treatment of geoid separation and any coordinate epoch assumptions.

### 6.1 Vertical datum is a first-class issue

Never blend elevations from different vertical datums as if they were directly comparable. Identify the datum of every input, transform to a canonical vertical reference where a defensible transformation is available, and record the geoid model/version used. If a transformation is unavailable or uncertain, quarantine the source or quantify the uncertainty rather than hiding a systematic offset with arbitrary feathering.

### 6.2 Grid alignment and deterministic sampling

Define one canonical grid for each output product. Avoid repeated reprojection/resampling chains. Record whether samples represent pixel centres or posts, and make all neighbouring tiles use exactly the same world-space grid. Test antimeridian, poles, coastlines, nodata boundaries and UTM-zone transitions.

### 6.3 Resolution honesty

Keep separate fields for source native resolution, output pixel spacing, mesh vertex spacing and rendered LOD spacing. Never label an upsampled 30 m source as 1 m terrain. Use regional resolution metadata so the runtime and debug tools can distinguish genuine detail from interpolated samples.

## 7. Terrain processing and source fusion

### 7.1 Acquisition and cache

- Prefer versioned, reproducible source snapshots or immutable release identifiers.
- Support resumable downloads, HTTP range reads only where the provider/archive supports them, bounded concurrency, retry/backoff and request timeouts.
- Validate file signatures, archive indexes, expected sizes, checksums and geospatial metadata.
- Make cache entries content/version aware; avoid silently reusing stale data after source updates.
- Keep raw source files separate from normalized/processed products.
- Record failures and coverage gaps; do not silently substitute a lower-quality source without logging it.

### 7.2 Reprojection and normalization

- Normalize horizontal CRS and units once per processing stage.
- Normalize vertical reference before mosaicking.
- Preserve nodata and quality masks.
- Choose resampling according to data type: continuous elevation, categorical land cover, masks and quality flags must not share an indiscriminate kernel.
- Compare nearest, bilinear, cubic and appropriate area-aware approaches on representative terrain. Avoid smoothing that erases ridges or introduces overshoot.
- Keep source-resolution information available through the pipeline.

### 7.3 Mosaicking and regional overrides

Implement a priority-aware mosaic with explicit source boundaries and provenance. Feathering is a seam treatment, not a substitute for datum correction or quality assessment.

Test:
- abrupt source boundaries;
- overlap zones with different vertical datums;
- coastline/sea-level transitions;
- cliffs, ridgelines and narrow valleys;
- nodata holes;
- tile and projection boundaries.

Use robust overlap statistics and retain the unblended inputs for diagnosis. Avoid broad blending that degrades a high-quality DTM with a lower-quality global DSM.

### 7.4 DSM-to-ground filtering

Investigate the BeamNG.Earth `dsmground.py` approach and compare it with established ground-filtering methods. The objective is to remove buildings, trees and other above-ground objects from a surface model while retaining actual terrain features.

Required safeguards:
- preserve broad hills, ridges, embankments and cliffs;
- do not cut narrow natural landforms solely because they resemble buildings;
- use slope, local relief, object scale and neighbourhood evidence;
- cap corrections and expose all parameters in a versioned configuration;
- create before/after diagnostic rasters and difference maps;
- evaluate urban, forest, rural, alpine, coastal and industrial samples;
- retain raw DSM and filtered result so filtering can be revised without reacquiring data.

Do not blindly copy constants from another project. Re-derive and validate thresholds for EarthNG's output resolution and terrain scale.

### 7.5 Noise, voids and artefact handling

Build explicit handling for spikes, pits, striping, water surfaces, voids, tile seams and interpolation artefacts. Distinguish genuine steep terrain from sensor noise. Any despiking must be conservative and logged with counts and maximum correction magnitude.

## 8. EarthNG terrain geometry and structural integration

### 8.0 Existing infrastructure adaptation implementation

The infrastructure audit is recorded in [INFRASTRUCTURE_ADAPTATION_AUDIT.md](INFRASTRUCTURE_ADAPTATION_AUDIT.md). The current branch already has a graph-wide DEM-driven road profile solver (`earthng/fast_profile.py`), profile export in `earthng/build_country.py`, runtime ground-to-road reconciliation in `generator.lua`, and separate bridge/tunnel handling. These systems must be preserved and fed the new DEM; they must not be replaced wholesale merely because BeamNG.Earth has a `grading.py` module.

A DEM change must invalidate/rebuild the source index and its solved road profiles. BeamNG-style grading is a targeted improvement candidate to compare against the existing `pulled()` and ground-mesh lowering path, not an assumed drop-in replacement. The existing road geometry, materials, junctions, bridge structures and tunnel meshes remain the default.


This is the most important compatibility boundary: the new ground surface must not destroy the existing generated world.

### 8.1 Preserve XY, reconcile Z

Treat existing road/building/object XY positions and topology as immutable inputs during the first integration. Reconcile vertical placement through explicit constraints and report any feature that cannot be made compatible.

### 8.2 Roads and sidewalks

- Preserve road centreline, width, lane geometry, junction connectivity, sidewalk XY and material assignments.
- Determine how the current generator derives road elevation/profile and how terrain currently conforms to it.
- Define a controlled corridor around roads where terrain may be cut/fill-adjusted to meet the road surface.
- Preserve crossfall, superelevation and drainage where supported.
- Prevent terrain from protruding through road meshes or leaving visible trenches beside roads.
- Validate kerbs, driveways, intersections, ramps and road shoulders.
- Do not flatten the surrounding terrain over a wide area to hide a road mismatch.

### 8.3 Bridges and elevated structures

- Preserve bridge deck geometry, approach profiles, supports and railings.
- Ensure terrain does not fill the clearance below bridges or intersect the deck.
- Validate abutments and approach transitions.
- Record bridge spans and clearance as constraints where the current data model permits.

### 8.4 Tunnels and cuttings

- Preserve tunnel route, portals and interior geometry.
- Prevent terrain from filling tunnel volumes or exposing the tunnel roof.
- Ensure cuttings and embankments transition cleanly into the new terrain.
- Test mountain tunnels and road cuts in steep terrain.

### 8.5 Buildings and foundations

- Preserve building meshes, footprints, orientation, materials and placement.
- Determine whether foundations are fixed-Z, terrain-conforming or generated from sampled terrain.
- Implement a clear foundation policy: local terrain adjustment, foundation skirt, stepped base or controlled building offset. Do not arbitrarily distort buildings.
- Detect floating buildings, buried entrances, exposed foundation gaps and severe slope intersections.
- Keep building material and facade systems unchanged.

### 8.6 Trees, props and other placed objects

- Re-evaluate only vertical ground attachment where needed.
- Preserve XY placement and existing species/asset choices.
- Avoid floating or buried trees, poles, signs, benches, lights and traffic props.
- Account for slope and object-specific ground contact.

## 9. Terrain appearance and ground materials

A high-quality elevation raster alone does not guarantee a beautiful landscape. Terrain geometry, shading, ground materials and biome distribution must be treated as one visual system.

Investigate the reference project's terrain colour/texture pipeline and identify which parts are data-driven versus renderer-driven. Preserve EarthNG's existing road materials and building materials.

Target behaviour:

- coherent terrain colour at local and distant scales;
- biome-appropriate ground cover using EarthNG's existing climate/vegetation logic where possible;
- slope-aware rock/soil/grass/scree transitions;
- altitude- and climate-aware snow/rock/vegetation boundaries where supported;
- no visible square tile borders, texture repetition bands or abrupt material changes;
- correct material blending around roads, buildings, rivers, shorelines and structures;
- stable appearance under different sun angles, weather and time of day;
- distant terrain colour that does not collapse into a flat green/brown sheet.

Do not assume BeamNG.Earth's terrain textures can simply be copied. First identify their source, licence, shader requirements and relationship to its runtime. Prefer adapting the visual principles to EarthNG's current material assets and rendering constraints.

## 10. Distant visibility, LOD and horizon

The goal is a convincing, continuous landscape at long distances, not merely a larger draw distance slider.

Investigate the reference implementation's actual mechanisms: terrain tile hierarchy, source resolution by distance, mesh decimation, streaming radius, culling, horizon/curvature treatment, fog and material transitions. Separate what is caused by better elevation data from what is caused by rendering architecture.

### 10.1 Required LOD design questions

- What is the current EarthNG terrain representation and maximum visible distance?
- Is the current horizon limited by map-pack coverage, mesh size, culling, camera far plane, streaming, memory or curvature?
- Can the current 500 m tile model support multiple terrain LOD levels without changing map-pack compatibility?
- What are the vertex budgets per tile and per visible ring?
- How are neighbouring LOD levels stitched to avoid cracks and T-junctions?
- How are terrain normals and material detail preserved as geometry becomes coarser?
- What happens at tile edges, region boundaries, coastlines and the horizon?
- How does BeamNG's world scale, floating-point precision and camera configuration affect far terrain?

### 10.2 Proposed investigation path

1. Measure the current visible terrain radius and identify the first limiting subsystem.
2. Capture repeatable screenshots and performance traces from fixed camera positions.
3. Prototype near/mid/far terrain rings or a quadtree-like hierarchy only if the existing tile system cannot meet the target.
4. Use high-resolution geometry near the player and progressively simplified geometry farther away.
5. Preserve silhouette-critical ridges and mountain profiles during decimation.
6. Use consistent edge stitching and geomorphing/cross-fades where appropriate.
7. Test horizon continuity and Earth curvature at large distances; do not assume a flat infinite plane is correct.
8. Tune fog/atmospheric blending only after geometry and LOD are sound. Fog must not be used to conceal missing terrain.
9. Profile memory, CPU, GPU, draw calls, vertex counts, streaming hitches and load latency at every LOD setting.

No claim of “unlimited visibility” is acceptable. Define a measurable target distance and test it on a repeatable scene.

## 11. Runtime and packaging compatibility

The released mod must continue to work through EarthNG's existing workflow:

- prebuilt map packs and EarthNG.exe generation;
- ZIP mod installation and current folder/resource conventions;
- Lua-only in-game runtime where the README says no companion server is required;
- existing planet and country pack coexistence;
- current map, minimap, routing and UI behaviour;
- existing build/version checks and release verification.

New terrain data must be packaged in a format the current runtime can read efficiently. Avoid making the game parse huge source GeoTIFFs or raw LiDAR at runtime. Heavy processing belongs in the offline builder. Runtime responsibilities should be bounded: load the relevant terrain tile/LOD, select material data, stream/unload safely and attach existing world objects.

If a new terrain asset format or manifest field is required:
- version the schema;
- provide compatibility handling or a clear minimum mod version;
- validate missing/corrupt assets;
- keep old packs usable where practical;
- update build IDs and release documentation together;
- provide a migration or regeneration path.

## 12. Performance and resource budgets

Establish baseline measurements before setting final budgets. Record at least:

- generation wall time and throughput;
- download volume and cache hit rate;
- peak builder RAM and CPU;
- pack size and compression ratio;
- runtime RAM/VRAM;
- visible tile count and terrain vertex/triangle count;
- frame time (median, 95th and 99th percentile);
- streaming stalls/hitches and terrain pop-in;
- time to first usable terrain after landing;
- disk usage and cache growth.

Test low-, mid- and high-spec hardware profiles if available. A terrain improvement that makes the game stutter or prevents map generation is not a successful improvement.

## 13. Test regions and validation matrix

Use a deliberately varied set of regions, not one attractive mountain screenshot.

Minimum test suite:

1. **Alps:** steep slopes, ridges, valleys, snowline, villages, roads, bridges and tunnels.
2. **Estonia:** validate the existing 10 m DTM path and ensure it is not regressed.
3. **Urban North America:** dense buildings, trees, roads, bridges and USGS/NRCan source coverage.
4. **Forested rural region:** DSM filtering and tree canopy removal.
5. **Flat/coastal region:** sea level, coastline, nodata and subtle relief.
6. **Desert or arid region:** sparse ground cover and high-contrast terrain.
7. **Source-boundary region:** overlap of two national datasets or national/global fallback.
8. **Large-distance horizon scene:** mountain silhouettes and distant terrain LOD.

For each region compare baseline EarthNG and NextGen Terrain using the same:
- coordinates, camera, time of day, weather and graphics settings;
- road/building/object pack and game version;
- route and camera movement;
- machine and profiling method.

### 13.1 Quantitative terrain checks

Where independent reference elevations are available, calculate:
- mean error and bias;
- MAE and RMSE;
- 90th/95th percentile absolute error;
- maximum error and outlier count;
- slope/aspect difference;
- profile error along roads and ridgelines;
- seam discontinuity at tile and source boundaries;
- percentage of area with genuine high-resolution source coverage.

Report source resolution and reference-data uncertainty alongside every accuracy result. Do not compare two datasets as if one were ground truth without documenting its own error.

### 13.2 Visual/structural checks

- no visible tile seams, holes, spikes or pits;
- natural mountain silhouettes and valley profiles;
- no building/forest “bumps” left in filtered DSM areas;
- no over-filtered ridges or flattened hills;
- roads remain aligned and do not float or become buried;
- bridges, tunnels and retaining structures remain valid;
- buildings retain their existing meshes/materials and sit plausibly on terrain;
- terrain textures blend naturally at all distances;
- no LOD cracks, abrupt pops or horizon gaps.

## 14. Phased implementation roadmap

Do not skip gates. Each phase ends with evidence and a recorded decision.

### Phase 0 — Branch and baseline freeze

- Confirm branch and base commit.
- Record repository commit SHA, game version, mod build ID and current test-pack identifiers.
- Confirm clean baseline behaviour and capture reference screenshots/performance data.
- Inventory relevant source files, generated assets, manifests and runtime consumers.
- Mark preserved systems and known coupling points.

**Exit gate:** reproducible baseline and a source-to-runtime data-flow map.

### Phase 1 — Reference implementation audit

- Pin the BeamNG.Earth revision being studied.
- Trace source acquisition, Mapterhorn reading, source precedence, datum conversions and output grid.
- Trace DSM filtering and terrain tile production.
- Trace terrain rendering, LOD, streaming and horizon behaviour.
- Separate reusable algorithms from server-specific infrastructure.
- Record code licences and attribution obligations.

**Exit gate:** architecture comparison with exact file/function references and an explicit adopt/adapt/reject decision for each major subsystem.

### Phase 2 — Global source and licence atlas

- Build the source registry.
- Map regional coverage, native resolution, source type, vertical datum and quality.
- Verify commercial/derivative/redistribution permissions.
- Define deterministic source priority and fallback rules.
- Identify regions where no acceptable high-resolution source exists.

**Exit gate:** approved source catalogue with provenance and licence records.

### Phase 3 — Canonical DEM pipeline prototype

- Define canonical grid, horizontal CRS strategy, vertical datum and nodata semantics.
- Implement acquisition and raw cache with integrity checks.
- Implement normalized intermediate format.
- Implement deterministic mosaicking and overlap diagnostics.
- Integrate one global fallback and at least two contrasting regional high-resolution sources.
- Generate diagnostic profiles and difference rasters.

**Exit gate:** repeatable prototype outputs with documented accuracy and no unexplained datum offsets.

### Phase 4 — Ground filtering and terrain quality

- Reproduce representative BeamNG.Earth DSM-ground filtering experiments.
- Compare filtering methods and parameter sets.
- Test urban, forest, alpine and rural scenes.
- Add conservative artefact/void handling.
- Quantify removed/changed terrain and inspect every severe correction.

**Exit gate:** filtering demonstrably removes above-ground clutter without damaging natural landforms beyond agreed thresholds.

### Phase 5 — EarthNG terrain adapter

- Map canonical DEM to EarthNG region/tile grid.
- Preserve pack IDs and existing XY geometry.
- Generate new terrain height assets and metadata.
- Add explicit terrain-to-road/building/bridge/tunnel constraints.
- Keep old DEM path selectable for A/B comparison and rollback.
- Validate tile edge identity and deterministic rebuilds.

**Exit gate:** a test pack runs in the current EarthNG runtime with existing buildings, roads and props intact.

### Phase 6 — Terrain appearance integration

- Audit current ground materials, biome logic and terrain shader/material assignment.
- Implement slope/altitude/land-cover-aware material blending as compatible with existing assets.
- Preserve road and building materials.
- Validate near/far colour continuity, texture scale and transitions.

**Exit gate:** terrain is visually coherent in all test regions and does not regress existing EarthNG assets.

### Phase 7 — Distant terrain and LOD

- Measure baseline visibility limits.
- Identify whether limits come from data coverage, geometry, culling, camera settings or runtime memory.
- Prototype and benchmark hierarchical LOD/streaming.
- Implement edge stitching and silhouette preservation.
- Validate horizon and curvature treatment.

**Exit gate:** measurable improvement in visible distance and silhouette continuity within agreed performance budgets.

### Phase 8 — Robustness, scale and automation

- Expand source coverage and regional rules.
- Add automated seam, datum, nodata, geometry and licence checks.
- Add cache invalidation/versioning and reproducible build manifests.
- Test interrupted downloads, corrupt files, missing regional sources and fallback behaviour.
- Run full performance and memory tests.

**Exit gate:** repeatable multi-region builds with actionable diagnostics and acceptable resource use.

### Phase 9 — Release candidate and rollout

- Freeze candidate source versions and licences.
- Run the full validation matrix.
- Verify pack schema/build ID compatibility.
- Test install, update, coexistence and rollback.
- Document known coverage/resolution limitations.
- Keep the new path opt-in until it passes the release gate.
- Merge only through reviewed pull request after explicit approval.

**Exit gate:** signed-off release checklist, reproducible build and verified rollback.

## 15. Decision log and engineering rules

Every major decision must be recorded in the progress log with:
- date;
- decision;
- alternatives considered;
- evidence and test region;
- source/code revision;
- risks and consequences;
- follow-up action.

Engineering rules:

1. Never silently change the source priority or vertical datum.
2. Never discard raw source data when producing a processed derivative.
3. Never treat resampling as an increase in source accuracy.
4. Never smooth away real terrain to hide a seam or road mismatch.
5. Never change building/road XY or materials as an incidental terrain side effect.
6. Never merge experimental terrain into the stable branch without the defined gates.
7. Never claim a source is free/open for redistribution until its exact licence is checked.
8. Never claim the terrain is more accurate without a documented comparison.
9. Never claim far visibility improved without a repeatable distance and performance test.
10. Keep the old terrain path available until the new path is proven and rollback is tested.

## 16. Definition of done

NextGen Terrain is complete only when all of the following are true:

- a documented, legally approved source strategy provides the best practical coverage available;
- regional high-resolution data is used where justified, with honest resolution/accuracy metadata;
- global fallback coverage has no unexplained holes or discontinuities;
- vertical datums and horizontal grids are handled explicitly and reproducibly;
- DSM filtering removes above-ground clutter without unacceptable loss of natural terrain;
- terrain geometry, shading and ground materials look coherent from driver distance to the far horizon;
- distant visibility is materially improved and quantified;
- EarthNG buildings, building materials, roads, road materials, bridges, tunnels, sidewalks, vegetation assets and gameplay systems remain intact;
- roads and structures reconcile safely with changed terrain elevations;
- current EarthNG pack/runtime/install workflow remains functional;
- generation and runtime performance meet measured budgets;
- source provenance, licences, build inputs and processing parameters are recorded;
- automated and visual validation passes;
- rollback to the previous terrain implementation is proven.

## 17. Immediate next actions

1. Trace the full current EarthNG DEM path from `fast_dem.py` and `est_dem.py` through all readers/builders to the final terrain asset and Lua runtime.
2. Pin and audit the current BeamNG.Earth revision, including its actual LOD/rendering implementation, not just its DEM sources.
3. Create a file/function architecture map and a current-versus-target data-flow diagram.
4. Build the first source registry with exact licence and vertical-datum evidence.
5. Choose the first Alpine test region and define repeatable comparison coordinates/camera positions.
6. Do not start broad runtime rewrites until Phases 0–2 are complete.

---

**Working principle:** preserve EarthNG's world and identity; replace and upgrade the terrain subsystem underneath it. The target is not a visual imitation or a quick DEM swap. It is a verified, maintainable terrain pipeline with better data, better ground processing, better distant representation and no collateral damage to the rest of the mod.


## 12. First implementation — Mapterhorn and offline map packs

The first acquisition adapter is now present in `earthng/mapterhorn_dem.py` and wired into `country_fetch.fetch_dem`.

- Default build-time source: Mapterhorn z12/512 WebP tiles.
- Normalization: lossless 512px source quadrants become four EarthNG 256px z13 Terrarium PNG tiles; a z12 overview is also generated for coarse fallback.
- Missing Mapterhorn coverage (HTTP 404) falls back to the existing AWS Terrarium z12 source.
- Rollback/comparison: `EARTHNG_DEM_SOURCE=terrarium` selects the legacy AWS-only acquisition path.
- The existing `fast_sources.Terrain`, `fast_profile.solve`, road/bridge/tunnel geometry and Lua runtime remain the downstream pipeline.
- The map ZIP continues to contain finished sampled terrain grids and road profiles. Raw DEM downloads remain in the builder's persistent cache, outside the ZIP.
- Mapterhorn and AWS fallback attribution are included in map-pack credits.

See [NEXTGEN_TERRAIN_OFFLINE_PIPELINE.md](NEXTGEN_TERRAIN_OFFLINE_PIPELINE.md) for the full build/install/runtime contract.

**Not yet implemented:** Mapterhorn's deeper regional PMTiles LiDAR archives, per-region licence/source registry, advanced DSM/DTM source fusion, and far-LOD work. The initial adapter is not yet validated through a packaged executable or in-game build.


## 13. Regional Mapterhorn archives — verified constraints

See [MAPTERHORN_REGIONAL_DATA_DESIGN.md](MAPTERHORN_REGIONAL_DATA_DESIGN.md).

The upstream project separates global Mapterhorn z0–z12 512 px tiles from regional z13+ LiDAR archives in PMTiles v3. Archive access is release/MD5/ETag bound and uses HTTP Range reads. Do not use the deep tile endpoint as a bulk downloader when the regional archives are available.

EarthNG currently only samples z12/z13 and exports 25 m / 10 m grids. Regional LiDAR cannot improve final output until the sampler, source identity/invalidation and adaptive output grid are extended. This is now an explicit prerequisite, not an optional optimization.

The regional PMTiles reader, release metadata cache, source-specific DSM/DTM processing and adaptive output resolution remain unimplemented.

## 14. Regional archive coverage discovery

Added `earthng/mapterhorn_coverage.py` for pinned release `0.0.13`. The build stage now reads and validates the regional archive catalogue and reports the z6 LiDAR archives intersecting the selected map. This metadata is cached and stale metadata is retained on transient network failure.

This does not yet read PMTiles. Archive acquisition remains gated on a verified release-bound mirror/ETag mechanism and a correct PMTiles v3 range reader.

## 15. PMTiles v3 reader foundation

Added a fail-closed Python reader for Mapterhorn regional PMTiles archives. It supports header/root and leaf directory range reads, Hilbert tile lookup, gzip/plain directory decoding, and individual tile payload retrieval. Mirror reads require per-host strong ETags, conditional `If-Match`, exact range validation and the catalogue's archive size. Optional format-1 ETag bindings can be configured through `EARTHNG_MAPTERHORN_BINDINGS`; without them, only single-part objects whose ETag equals the catalogue MD5 can be used.

The reader is not yet connected to the map build tile planner. The next implementation phase is selective z13–z16 acquisition and normalization, with global Mapterhorn z12 fallback for every uncovered or unavailable region.

## 16. Regional tile acquisition in the offline builder

The build now has a first end-to-end regional acquisition path. It reads release-bound Mapterhorn PMTiles v3 archives through conditional HTTP Range requests, retrieves individual 512×512 WebP elevation tiles, and losslessly splits each into four 256×256 Terrarium PNGs at EarthNG zoom z+1. The first supported acquisition range is Mapterhorn z13–z14, producing EarthNG z14–z15 tiles. The existing recursive sampler consumes these files without runtime changes.

The published archive binding catalogue is used by default; the environment variable `EARTHNG_MAPTERHORN_BINDINGS` can override it. The regional layer is best-effort and follows the global z12 acquisition, so missing tiles, unbound mirrors or unavailable archives fall back to the global source. Raw regional cache and normalized outputs are release/checksum scoped. The first implementation caps acquisition at source z14 to bound map-build size; deeper z15/z16 coverage is a future selective near-road/near-landing pass, not a whole-country bulk fetch.

## 17. Preserve deep regional LiDAR detail

The regional input is a 512×512 Terrarium WebP per Mapterhorn source tile. Splitting it into four 256×256 tiles at zoom z+1 is a lossless spatial partition, not a reduction in sample count. Keep the original WebP in the external cache for provenance/reprocessing.

Acquisition currently covers source z13–z15, producing EarthNG z14–z16. Source z16 is additionally enabled when no more than 4,096 source tiles with advertised archive coverage intersect the map; these produce EarthNG z17. The recursive sampler and source fingerprint support z17. The exported terrain lattice becomes 2.5 m when z16/z17 sampler data is available; z14/z15 use 5 m. This raises build and pack costs and must be measured on representative regions.

Do not claim full BeamNG.Earth parity from source resolution alone. BeamNG.Earth also uses near/far terrain LOD and can use source z16 with an approximately 2 m near-terrain lattice. EarthNG Plus still needs runtime LOD work and broader, carefully bounded deep-zoom coverage. Keep the high-resolution source and its provenance; derive coarser levels rather than overwriting fine samples.


## 0.8 Source-first port rule — 2026-12-27

The implementation policy is mandatory:

- For every pinned upstream file, copy the original source in full whenever its runtime/API/dependency contract is compatible. Preserve upstream structure, algorithms, control flow, names and behaviour; do not replace it with a newly authored approximation.
- Port transitive upstream dependencies together. A module is not ported merely because a similarly named EarthNG implementation exists.
- When incompatibility exists, keep the upstream file intact where practical and isolate EarthNG-specific changes in a narrow adapter/shim. If a minimal upstream patch is unavoidable, document the exact changed lines/reason and retain a pristine upstream copy or patch record for comparison.
- Classify each upstream file as COPY AS-IS, COPY + COMPATIBILITY SHIM, OFFLINE PRODUCER ADAPTATION, EARTHNG CONTENT PRESERVED, or EXCLUDED WITH TECHNICAL/LICENCE REASON.
- Existing experimental NextGen implementations are not presumptively authoritative. Compare them against the pinned upstream source and replace them where they diverge without a compatibility reason.
- Keep upstream copyright headers and MIT notices in copied/substantially copied files.
- Never describe the port as complete while required upstream modules or behaviours remain unported.

This supersedes any interpretation of source-level port that permits redesigning compatible upstream modules for convenience. The only intentional architecture boundary is the no-companion-server runtime requirement; server-side producers are adapted to the offline pack build, while compatible client/native code is copied rather than reinvented.
