## Build 0.084 · keep terrain below bridge decks (2026-12-25)

- Ported the upstream bridge-deck ground-pressing fix: the terrain lattice is pressed below ordinary bridge strips, to the underside clearance of the deck, so hillside DEM ground cannot protrude through the road surface.
- Bridge pressing is limited to the deck footprint; railway tracks and surrounding terrain are not changed.
- Added a regression test for a bridge running along a hillside. Static/test-suite confirmation is recorded separately from in-game verification.

## Build 0.083 · make build-number HUD fully static (2026-12-25)

- Removed the Build Number HUD's Grass Debug event listener and all runtime data dependency. The app now renders the build ID as a static literal, updated once per build.
- Synchronized the static HUD label, `release_info.lua`, installer `EXPECTED_BUILD_ID` and Performance Monitor report marker to 0.083.
- Build-number display is independent of Grass Debug visibility and telemetry. In-game confirmation is still required.

## Build 0.082 · repair runtime fast-art paths (2026-12-25)

- Updated runtime texture lookups for houses, home trim/decorations, the building kit, sidewalks and outbuilding materials from retired fast-art v10/v12 paths to the active v14 pack. The installer migrates v10–v13 assets into v14 and removes the old directories, so stale lookups made the house/kit art appear unavailable and forced fallback rendering.
- Build markers synchronized to 0.082. In-game visual confirmation is still required.

## Build 0.081 · 2026-12-25
- Restored `generator.lua` byte-for-byte from the preserved `stable/0.2` Build 0.034 snapshot for a building-generation regression test. All later generator changes relative to that stable snapshot are rolled back in this test build.
- Build markers advanced to 0.081. The stable/0.2 branch itself is unchanged.

## Build 0.080 · return to the pre-collision/pre-bridge baseline (2026-12-25)

- Restored runtime and turf-streaming sources to the Build 0.075 state, after the beech/oak deadwood restoration and before the bridge-deck and ground-collision experiments.
- Reverted the Build 0.076 bridge terrain pass, Build 0.077 ground-streaming collision changes, Build 0.078 HUD event adjustment, and Build 0.079 tree-collision fallback change.
- Build/package markers advanced to 0.080 for this rollback release. Stable/0.2 remains untouched. In-game verification is pending.

## Build 0.079 · disable collision on every tree fallback (2026-12-25)

- Kept the Build 0.078 ground-streaming collision protection; the bridge-deck pressing pass remains disabled.
- Tree-shaped vegetation now receives `collisionType = None` even when ForestItem creation fails and the renderer falls back to TSStatic. Other props and scene objects retain their existing collision settings.
- Build markers synchronized to 0.079. In-game verification is pending.

## Build 0.078 · isolate ground-streaming collision fix (2026-12-25)

- Retained the Build 0.077 speed-aware ground gathering, active-patch merging and collision rebuild tracking.
- Reverted only the Build 0.076 bridge-deck terrain pressing pass for this A/B test; bridge behavior returns to the pre-0.076 implementation.
- Fixed the compact build-number HUD so it receives its own once-per-second build event and no longer depends on the grass diagnostics panel being visible.
- Build markers synchronized to 0.078. This build is intended to isolate collision-streaming behavior; in-game FPS and collision validation are pending.

## Build 0.077 · prevent collision gaps during fast tile streaming (2026-12-25)

- Ported the 1.4.2 ground-streaming fix: when a TerrainBlock patch is in progress, tiles containing the car or within its speed-scaled look-ahead are gathered alongside it and merged into the active patch instead of waiting for the full patch to finish.
- Terrain chunks written during a patch are tracked. The static collision is rebuilt before the car reaches an unsolid chunk, and tracking resets only after the rebuild completes.
- Kept the existing manifest-based tunnel-volume guard in vehicle recovery; tunnel handling was not replaced by a generic height/raycast heuristic.
- The upstream 1.4.2 shared-rule stone net-depth adjustment was not copied: this development branch uses a different terrain-detail model and has no corresponding shared-rule path. No vegetation pools or spawn rules changed.
- Build markers synchronized to 0.077. In-game verification is pending.

## Build 0.076 · keep terrain below bridge decks (2026-12-25)

- Ported the 1.4.2 bridge-ground pressing pass: terrain beneath a bridge is constrained below the deck soffit across the bridge width, preventing soil from protruding through the roadway.
- The tunnel-specific vehicle recovery and explicit tunnel-volume checks were retained. Build 0.076 did not add the separate high-speed ground-streaming protection; that is introduced in Build 0.077.
- No vegetation/model pools or spawn rules changed. Build markers synchronized to 0.076. In-game verification is pending.

## Build 0.075 · restore beech and oak deadwood (2026-12-25)

- Restored the eight beech/oak deadwood model paths removed in Build 0.074: East Coast USA and shared-library beech/oak variants.
- Other deadwood pools, the Douglas fir deadwood removal from Build 0.072, live trees, material catalogs, selection, density and placement rules are unchanged.
- Build markers synchronized to 0.075. In-game verification is pending.

## Build 0.074 · remove unresolved beech and oak deadwood (2026-12-25)

- Removed all eight beech/oak deadwood model paths from the spawn pool: East Coast USA and shared-library variants. This prevents the two unresolved broadleaf dead-tree families from spawning.
- Other deadwood remains available, including tropical branches, juniper, Snowy Mountain groundcover branches and dead bushes. Live beech/oak trees and their material catalogs are unchanged.
- Build markers synchronized to 0.074. In-game confirmation is pending.

## Build 0.073 · load East Coast shared tree materials (2026-12-25)

- Registered the East Coast tree-root `main.materials.json` as a parent catalog for level-local beech and oak models. Their family manifests and `common/main.materials.json` remain loaded as before.
- This adds shared material definitions needed by the dead beech/oak meshes without changing vegetation pools, species selection, density, placement or geometry.
- Build markers synchronized to 0.073. In-game rendering still requires confirmation.

## Build 0.072 · remove unresolved Douglas fir deadwood (2026-12-25)

- Removed the eight Douglas fir deadwood asset paths from the generated deadwood pool. Beech, oak, other deadwood, and live Douglas fir vegetation remain available.
- Retained Douglas fir material catalogs for live tree models; only the deadwood spawn entries were removed.
- Build markers synchronized to 0.072.

## Build 0.071 · Douglas fir deadwood material catalog (2026-12-24)

Registered the East Coast Douglas fir folder's own `main.materials.json` in the stock material resolver. Deadwood models in `trees_douglasfir/` now load both their family-specific materials and the shared `common/main.materials.json` definitions for cut wood and splinters. Vegetation pools, species selection, density, placement and geometry are unchanged.

Build markers synchronized to 0.071 in `release_info.lua`, `install.py` and the Performance Monitor.

## Build 0.070 · Model-size-aware deadwood road clearance (2026-12-24)

Fallen logs, dead trees and dead branches are now rejected when their scaled model footprint would enter the mapped road corridor. Flora-pack models use their selected model size and scale; the stock fallback uses conservative shape-family spans, with a 20 m default. The footprint is tested as a rotation-safe bounding circle against the existing road-segment index, retaining the 10 m road-edge margin. Vegetation pools, density, scatter spacing and spawn locations are unchanged.

Build markers synchronized to 0.070 in `release_info.lua`, `install.py` and the Performance Monitor.

## Build 0.069 · Shared vegetation-library material loading (2026-12-24)

Registered East Coast beech and oak material manifests for both level-local tree folders and BeamNG's shared `assets/meshes/foliage/trees_library/{beech,oak}` models. The stock material resolver now handles those shared-library paths and includes the East Coast common tree catalog used by shared leaf, blocker and supporting wood definitions. Vegetation pools, selectors, density, placement and geometry are unchanged. Static source checks are complete; in-game material rendering still requires confirmation.

Build markers synchronized to 0.069 in `release_info.lua`, `install.py` and the Performance Monitor.

## Build 0.068 · Shared oak canopy, understory and deadwood (2026-12-24)

Added six Phase 2-verified models from BeamNG's shared vegetation library to existing pools: one oak bush, two oak deadwood forms, two oak forest crowns and one large oak crown. They reuse the already-loaded East Coast oak material definitions. Climate selection, VFS filtering, density, scale and placement rules are unchanged. Material rendering remains for in-game review.

Build markers synchronized to 0.068 in `release_info.lua`, `install.py` and the Performance Monitor.

## Build 0.067 · Shared beech canopy and oak understory (2026-12-24)

Added six Phase 2-verified models from BeamNG's shared vegetation library to existing pools: two beech forest crowns, two large beech crowns and two oak bush variants. They reuse the already-loaded East Coast beech/oak material definitions. Climate selection, VFS filtering, density, scale and placement rules are unchanged. Material rendering remains for in-game review.

Build markers synchronized to 0.067 in `release_info.lua`, `install.py` and the Performance Monitor.

## Build 0.066 · Shared beech library understory and deadwood (2026-12-24)

Added six Phase 2-verified models from BeamNG's shared vegetation library to existing pools: four beech bush variants and two beech deadwood variants. They reuse the already-loaded East Coast beech material definitions. Climate selection, VFS filtering, density, scale and placement rules are unchanged. Material rendering remains for in-game review.

Build markers synchronized to 0.066 in `release_info.lua`, `install.py` and the Performance Monitor.

## Build 0.065 · Mediterranean canopy and Snowy Mountain deadwood (2026-12-24)

Added six Phase 2-verified stock models to existing pools: the West Coast cypress, two Snowy Mountain cork-oak canopy variants, and three Snowy Mountain Douglas-fir deadwood forms (dead tree, branch cluster and chopped trunk). Registered the existing Snowy cork-oak material manifest; its JSON parses cleanly, while texture resolution and visual rendering remain subject to in-game review. Existing climate selection, VFS filtering, density, scale and placement rules are unchanged.

Build markers synchronized to 0.065 in `release_info.lua`, `install.py` and the Performance Monitor.

## Build 0.064 · Snowy Mountain poplar, fir and juniper variants (2026-12-24)

Added six Phase 2-verified stock models to existing pools: three Snowy Mountain poplar canopy variants, two Douglas-fir small-crown variants and the Utah juniper dead-branch model. The Snowy poplar, Douglas-fir and Utah juniper material manifests are already registered. Climate selection, VFS filtering, density, scale and placement rules are unchanged. Visual fit remains for in-game review.

Build markers synchronized to 0.064 in `release_info.lua`, `install.py` and the Performance Monitor.

## Build 0.063 · Snowy Mountain shrub and aspen variants (2026-12-24)

Added seven Phase 2-verified stock models to existing pools: three Snowy Mountain aspen bush forms, the Snowy Mountain shrub-g variant, and two additional Snowy Mountain aspen small crowns; the West Coast Spanish bayonet variant joins the hot-desert shrub set. Existing birch, shrub, groundcover and shared level material manifests are reused. Climate selection, VFS filtering, density, scale and placement rules are unchanged. Visual fit remains for in-game review.

Build markers synchronized to 0.063 in `release_info.lua`, `install.py` and the Performance Monitor.

## Build 0.062 · Snowy Mountain Douglas-fir variants (2026-12-24)

Added eight Snowy Mountain Douglas-fir models to existing mountain vegetation pools: four standard large crowns, two small crowns and two dwarf bush forms. The Snowy Mountain Douglas-fir and shrub material manifests are already registered. Climate selectors, VFS filtering, density, scale and placement rules are unchanged. Visual scale and suitability remain for in-game review.

Build markers synchronized to 0.062 in `release_info.lua`, `install.py` and the Performance Monitor.

## Build 0.061 · Snowy Mountain aspen canopy variants (2026-12-24)

Added six Snowy Mountain aspen models to the existing mixed-forest canopy pool: two forest forms, two large crowns and two small crowns. Their birch-folder material manifest is already registered by the stock vegetation loader. Climate selection, VFS filtering, density, scale and placement rules are unchanged. Visual scale and suitability remain for in-game review.

Build markers synchronized to 0.061 in `release_info.lua`, `install.py` and the Performance Monitor.

## Build 0.060 · Snowy Mountain boreal ferns and dry groundcover (2026-12-24)

Added six Snowy Mountain stock groundcover models to existing climate pools: four lush fern variants join the boreal forest-floor set, and two dry-plant variants join the arid groundcover set. Both use the already registered Snowy Mountain groundcover material manifest. Existing climate selection, VFS filtering, scatter density and placement rules are unchanged. Visual scale and suitability remain for in-game review.

Build markers synchronized to 0.060 in `release_info.lua`, `install.py` and the Performance Monitor.

## Build 0.059 · West Coast and Mediterranean vegetation variants (2026-12-24)

Added six registry-verified stock models to existing regional pools: West Coast USA redwood and eucalyptus variants, plus Italy holm-oak city-tall, two scraggly forms and tall-plant form. All six use existing level material manifests already registered by the vegetation loader. Climate selectors, VFS availability filtering, placement density, scale and scatter policy are unchanged. Visual scale and suitability remain for in-game review.

Build markers synchronized to 0.059 in `release_info.lua`, `install.py` and the Performance Monitor.

## Build 0.052 · Utah juniper shrub expansion (2026-12-24)

Added six registry-verified Utah juniper shrub models to both existing dry-desert and hot-desert shrub pools: large, large dry, medium and small dry forms. All six are Phase 2 verified with zero geometry warnings. The Utah Juniper material manifest, climate selection, VFS availability filter and scatter policy are unchanged.

Build markers synchronized to 0.052 in `release_info.lua`, `install.py` and the Performance Monitor. In-game rendering and visual balance remain for user review.

## Build 0.051 · Beech and oak canopy expansion (2026-12-24)

Added six registry-verified East Coast USA canopy models to the existing temperate forest pool: three beech forms (forest, large and overhang) and three oak forms (forest and large crown variants). All six are Phase 2 verified with zero geometry warnings. Existing forest selection, material manifests, VFS availability filtering, scale and scatter policy are unchanged.

Build markers synchronized to 0.051 in `release_info.lua`, `install.py` and the Performance Monitor. In-game rendering and visual balance remain for user review.

## Build 0.050 · Aspen canopy expansion (2026-12-24)

Added six registry-verified East Coast USA aspen models to the existing temperate forest tree pool: forest, large, overhang and small crown forms. All six are Phase 2 verified with zero geometry warnings. Existing forest selection, material manifest, VFS availability filter, scale and scatter policy are unchanged.

Build markers synchronized to 0.050 in `release_info.lua`, `install.py` and the Performance Monitor. In-game rendering and visual balance remain for user review.

## Build 0.049 · Tropical canopy size range (2026-12-24)

Added the registry-verified tiny Jungle Rock Island tropical tree variant to the existing `VEG.tropical` canopy pool. It reuses the established tropical climate selector, Jungle Rock Island tree material manifests, VFS availability filter and current scatter policy. No density, spacing, scale or placement rules changed.

Build markers synchronized to 0.049 in `release_info.lua`, `install.py` and the Performance Monitor. Registry Phase 2 reports the model path as verified with no geometry warnings; in-game scale and visual fit remain for user review.

## Build 0.048 · Tundra and alpine shrub variety (2026-12-24)

Added the registry-verified second East Coast USA Douglas fir bush variant to the existing `VEG.tundraShrub` pool. The tundra/alpine selector, existing ECA Douglas fir material dependencies, availability filtering and scatter policy are unchanged.

Build markers synchronized to 0.048 in `release_info.lua`, `install.py` and the Performance Monitor. Registry Phase 2 reports the model path as verified with no geometry warnings; in-game appearance remains for user review.

## Build 0.047 · Desert shrub size variety (2026-12-24)

Added the registry-verified Johnson Valley tiny desert bush to both existing dry-desert and hot-desert shrub pools. It uses the already registered Johnson Valley desert-tree material manifest and existing availability filtering, climate selection and Forest scatter policy. No density, spacing, scale or placement rules changed.

Build markers synchronized to 0.047 in `release_info.lua`, `install.py` and the Performance Monitor. Registry Phase 2 reports the model path as verified with no geometry warnings; in-game appearance remains for user review.

## Build 0.046 · Snowy Mountain dead Douglas fir (2026-12-24)

Added the registry-verified Snowy Mountain dead Douglas fir model to the existing forest deadwood fallback pool. It reuses the already registered Snowy Mountain Douglas fir material manifest and the current `VEG.have` availability filter, scatter spacing, caps and road-clearance rules. No placement or density changes were made.

Build markers synchronized to 0.046 in `release_info.lua`, `install.py` and the Performance Monitor. Registry Phase 2 reports the model path as verified with no geometry warnings; in-game availability and appearance remain for user review.

## Build 0.045 · Utah arid groundcover (2026-12-24)

Added the three registry-listed Utah dry-plant groundcover models to the existing `VEG.desertPlants` pool. They reuse the existing arid-climate selection, Utah groundcover material manifest and `VEG.have` VFS availability filter. No scatter density, spacing, scale or placement-geometry rules changed.

Build markers synchronized to 0.045 in `release_info.lua`, `install.py` and the Performance Monitor. Runtime appearance and local VFS availability remain for in-game review.

## Build 0.044 · Temperate forest understory variety (2026-12-24)

Expanded the existing stock forest-understory pool with additional East Coast USA beech, aspen and oak shrub forms. These reuse the active `VEG.bush` scatter path and existing East Coast tree asset folders; no new selector, density, spacing, scale or placement-geometry rules were introduced. Existing `VEG.have` availability filtering remains in place.

Build markers synchronized to 0.044 in `release_info.lua`, `install.py` and the Performance Monitor. Registry paths and shrub roles were checked; material/rendering and visual balance still require the user's in-game review.

## Build 0.043 · Snowy Mountain Douglas fir variety (2026-12-24)
- Added four registry-verified Snowy Mountain tall Douglas fir variants to the existing fir species pool.
- Reused the current mountain-fir selection, VFS availability filter and Snowy Mountain stock material manifests. Density, spacing, scale policy and placement geometry are unchanged.
- Registry geometry checks report no warnings; in-game availability, material rendering and scale remain for user confirmation.

## Build 0.042 · Tropical wide-leaf variety (2026-12-24)
- Added four registry-verified Jungle Rock Island tropical plant 03 variants to the existing tropical bush pool.
- Reused the current tropical selector, VFS availability filter and shared Jungle Rock Island tree material resolver. Spawn policy and placement geometry are unchanged.
- Registry geometry checks report no warnings; in-game size, materials and visual fit remain for user confirmation.

## Build 0.041 · Tropical broadleaf understory variants (2026-12-24)
- Added three registry-verified Jungle Rock Island wide-leaf plant variants to the existing tropical bush pool.
- Reused the current tropical selector, VFS availability filter and shared Jungle Rock Island tree material resolver. Spawn policy and placement geometry are unchanged.
- Registry geometry checks report no warnings; in-game size, materials and visual fit remain for user confirmation.

## Build 0.040 · Coconut palm variety (2026-12-24)
- Added the registry-verified Jungle Rock Island tiny and bent coconut palm variants to the existing palm set.
- Reused the current tropical palm selector, VFS availability filter and stock palm material manifest. Spawn policy and placement geometry are unchanged.
- Both registry entries have verified technical status and zero geometry warnings; in-game scale, materials and visual balance remain for user confirmation.

## Build 0.039 · Tropical canopy variety (2026-12-24)
- Added three registry-listed Jungle Rock Island tropical tree variants to the existing tropical canopy pool: large, tall and tall 02.
- The existing tropical biome selector, VFS availability filter and Jungle Rock Island stock material resolver are reused. Tree density, spacing, scale ranges and placement geometry are unchanged.
- Registry geometry checks report no warnings; runtime availability, material rendering and visual balance remain for in-game confirmation.

## Build 0.038 · Tropical understory variety (2026-12-24)
- Added two registry-listed tiny Jungle Rock Island shrub variants to the existing tropical bush pool.
- The additions remain behind the existing rainforest/savanna selector, VFS availability filter and Jungle Rock Island material-manifest mapping. Spawn density, spacing, scale range and geometry are unchanged.
- Registry geometry checks report no warnings; runtime rendering and ecological/visual fit remain for in-game confirmation.

## Build 0.037 · East Coast deadwood variety (2026-12-24)
- Added three existing East Coast USA dead-tree variants to the forest deadwood fallback: beech dead B, Douglas fir dead 02 and oak dead A.
- Kept the existing deadwood scatter, road-clearance rule, caps, spacing, scale range and VFS availability filter unchanged. No new asset archives or material mappings were introduced.
- Candidate paths are present in the vegetation asset registry as technically verified deadwood assets; rendered appearance and in-game availability still require user confirmation.

## Build 0.036 · Snowy Mountain alpine rock variety (2026-12-24)
- Expanded the existing alpine/tundra mountain-rock scatter with a small, curated subset of Snowy Mountain desert-moss rock meshes: four small variants, one tiny variant and two medium variants.
- Added the Snowy Mountain rocks material manifest to the stock material resolver for the exact model folder. Models continue through the existing VFS availability filter; missing level assets are skipped and the existing mountain-rock fallback remains.
- Desert rock selection, scatter spacing, caps, slope gates, placement geometry and collision behavior are unchanged. Large rock LOD duplicates and unreviewed low-detail variants were not added.
- Candidate DAE paths were cross-checked against the BeamNG asset registry; metadata lists the level's managed-item and forest-audio data as referrers. Static source checks only. The exact material-manifest path and in-game appearance/performance still require BeamNG confirmation.

## Build 0.035 · 2026-12-24
- Expanded stock BeamNG ground vegetation without adding new archives: Snowy Mountain bilberry models now join the boreal forest-floor scatter, and its dead-bush/fir-branch meshes extend the stock deadwood fallback.
- Added the remaining Johnson Valley dry-bush and dry-plant variants to the existing arid groundcover set.
- Kept the new models climate-scoped, retained VFS existence checks and stock material loading, and left tree palettes, spawn density, water/road exclusions and geometry unchanged.
- Runtime appearance and model availability still require in-game confirmation.

## Build 0.034 · 2026-12-24
- Replaced the green grass material on graded-road shoulders (grades 2–4: gravel, dirt/earth and broken surfaces) with a muted crumbly-soil PBR material using BeamNG's existing `dirt_crumbly` maps.
- Kept paved-road verges, grade-5 overgrown roads, central rut overlays, road geometry and collision unchanged. The shoulder texture repeats every 4.0 m to keep detail readable without looking noisy.
- Migrated the generated fast-art pack from v13 to v14 and updated the installer to migrate older packs and include the new material definition. In-game appearance still requires user confirmation.

## Build 0.033 · 2026-12-24
- Narrowed the rut decal to the bed width so its material no longer covers the side slopes; moved the ragged alpha edge inside the bed.
- Increased Brown Mud 03 UV tile size from 1.3 m to 3.2 m in both axes.
- Softened the diffuse map's puddle patches by blending 30% Gaussian-blurred colour and reducing saturation to 82%; geometry, centre gap and DIRT contact model remain unchanged.
- Migrated the runtime art pack from v12 to v13 and synchronized build markers. In-game verification pending.

## Build 0.032 · 2026-12-24
- Replaced the failed stock wet-mud rut prototype with Poly Haven Brown Mud 03 (Rob Tuytel, CC0), using the supplied 2K diffuse, OpenGL normal, roughness and AO maps.
- Converted the OpenGL normal map to BeamNG's tangent-space convention and retained the source resolution; the unused ARM/specular/displacement maps are not applied.
- Corrected the rut UVs to repeat the authored 1.3 m square tile across both axes. Previously one tile was stretched over the full overlay width and length, softening the surface.
- Preserved rut geometry, bed width, ragged opacity masks, two-track centre gap, decal lift and DIRT contact model. Migrated the active fast-art VFS path from v10 to v12 and updated the installer to carry the maps and material definitions into the installed ZIP.
- Static implementation only; in-game appearance and texture streaming still require user confirmation.

## Build 0.031 · 2026-12-24
- Temporarily replaced the material on all generated field-track rut overlays with BeamNG's stock wet-mud PBR set (\`/assets/materials/terrain/mud/mud/t_mud_*\`).
- Kept field-track geometry, bed width, ragged opacity masks, two-track centre gap, decal lift and DIRT contact model unchanged. Changed the longitudinal texture repeat from 16:1 to 1:1 to match the square mud maps.
- This is a global visual prototype for in-game inspection, not a regional material assignment. Runtime appearance and texture availability are not yet confirmed in-game.

## Build 0.030 · 2026-12-23
- Kept the stock GroundCover pedestrian-path exclusion unchanged; no grass or custom vegetation systems were removed.
- GroundCover diagnostics now run only while the Grass Debug HUD is open, at 1 Hz instead of 4 Hz. The JSONL write and UI event are therefore absent during normal driving.
- Read GroundCover counters through the BeamNG 0.40 `VariableRegistry.get` API only; removed the deprecated `getVariable` fallback that continued generating four engine warnings per poll.
- Register the worker VM entry with `rawset` because its global name is intentionally shared with queued vehicle-VM commands; avoid repeated global-creation warnings.
- Set manual unload modes for the EarthNG extensions before loading them.
- Runtime FPS and remaining engine-side material/asset errors still require a fresh in-game log and user confirmation.

## Build 0.029 · 2026-12-23
- Restricted pedestrian-path masking to the stock GroundCover TerrainBlock layer map. Removed the extra path checks from custom flora, shrubs, tree rows, lawn scatter and shore vegetation.
- Build the path spatial index only for near tiles that actually generate the hidden GroundCover TerrainBlock, avoiding mask construction on distant tiles and tiles without GroundCover.
- Runtime performance confirmation pending.
- Replaced deprecated `getConsoleVariable(...)` calls in GroundCover diagnostics with `variableRegistry.get(...)`, eliminating the engine deprecation warnings emitted four times per diagnostic poll.
- Build 0.027's stock GroundCover exclusion was confirmed working in-game by the user. Build 0.028 diagnostic API change is pending installation/runtime confirmation.

## Build 0.027 · 2026-12-23
- Fixed stock BeamNG GroundCover growing over mapped pedestrian surfaces. The hidden Turf TerrainBlock now retains ground height but assigns its no-cover `None` layer on footways, pedestrian paved areas and generated sidewalks, preventing the bare-ground fallback from re-enabling grass.
- Added a TerrainBlock layer-map regression test for park footways, pedestrian plazas, both generated sidewalks and adjacent grass. Automated tests passed; the user confirmed the stock GroundCover exclusion works in-game.

## Build 0.026 · 2026-12-23
- Corrected sidewalk exclusion: only actual sidewalk metadata contributes to the pedestrian mask. Kerbs without sidewalks no longer suppress grass on the road verge.
- Added regression coverage for both a real sidewalk and a kerb-only road with `sidewalk=no`. Automated and in-game verification pending.

## Build 0.025 · 2026-12-23
- Replaced the grass-only path check with a shared pedestrian-surface exclusion mask used by all ground vegetation scatter: stock grass, shrubs/ferns, flowers, climate flora, forest-floor herbs, understory and tree placements. Rock scatter remains unaffected.
- The mask now covers mapped footway/path/pedestrian lines and road features, pedestrian/paved area polygons, and sidewalks generated from each road strip's walk/kerb metadata. It keeps a 1.5 m margin for the 2 m lawn grid.
- Tree-row fallback is also suppressed when its placement falls on a pedestrian surface. Regression coverage added for line, polygon and road-sidewalk geometry. Automated tests and in-game verification are pending.

## Build 0.023 · 2026-12-23
- Reverted all tunnel-crossing road experiments to the Build 0.019 generator baseline. The attempted dirt/track-road clipping is removed, including its unverified regression test.
- Kept the Build 0.019 tunnel-aware buried-vehicle recovery and the later empty-manifest fallback fix in world.lua.
- This is a rollback build, not a fix for crossing roads.

## Build 0.022 · 2026-12-23
- Road surfaces emitted before tunnel-volume finalisation are queued and clipped once the road collector's tunnel hook is ready. Surfaces emitted later go directly through the already-configured collector, avoiding nil queue access.
- Preserves the tunnel's own floor while clipping intersecting road/track surfaces. Candidate fix pending generator regression tests and in-game verification.

## Build 0.021 · 2026-12-23
- Road surface triangles are queued until tunnel volumes are finalised and the road collector's bore hook is installed. This ensures crossing dirt/track roads are clipped inside the tunnel clearance while the tunnel's own floor remains.
- Fixed the buried-vehicle recovery guard's empty-collection fallback in world.lua, which previously raised repeated ipairs errors when a tile had no tunnel manifest.
- Automated tests and BeamNG runtime verification are pending.

## Build 0.020
- Tunnel road meshes are now clipped when a different road crosses through the tunnel's clear interior; the tunnel's own floor surface is preserved. Added a regression test for a dirt-track crossing.

## Build 0.019
- Fixed tunnel-aware buried-vehicle recovery: the generator exports compact, serializable convex tunnel volumes in each road manifest, and `LIMIT.unbury()` checks those volumes before moving the vehicle. This avoids relying on a Lua closure that cannot cross the worker bridge. Ordinary buried-vehicle recovery remains enabled outside tunnels.

## Build 0.018
- Fix water cover mode propagation: legacy non-real rendering no longer clips ordinary road/turning-circle water, while tunnel-specific masking remains active.

## Build 0.017 · 2026-12-22
- Corrected the legacy water-cover path: when real-style road rendering is disabled, the generic blocked-cell road mask no longer removes water over ordinary roads or turning circles. Tunnel spans remain separately masked and retain their shallow surface-water sheet.
- Build ID synchronized across runtime metadata, installer and Performance Monitor. Targeted regression tests pending.

## Build 0.016 · 2026-12-22
- Fixed the bore regression test's Lua chunk: it now returns and invokes the inspector function correctly instead of passing a bare function expression to LuaJIT.
- Restored legacy water-over-road behaviour when real-style road rendering is disabled, while retaining tunnel-specific shallow surface water. Narrow-river clipping still checks ordinary roads through the legacy segment mask.
- Synchronized runtime build markers. Targeted test verification is pending.

## Build 0.015 · 2026-12-22
- Fixed the water-cover road mask to share the generator's forward-declared road table; water generation and tunnel-bore tests no longer resolve `ROADS` as a missing global.
- Build ID synchronized across release metadata, installer and Performance Monitor. Full test-suite verification is still pending.

# Development changelog

Краткая хронология значимых изменений. Подробное текущее состояние — в [STATE.md](STATE.md).

## 2026-12-22
- Git: сохранён прежний development в `experiment/0.1` (commit `3710d8562765355664fd3e6d5bd83294fc4d9531`).
- Git: `development` сброшена на кодовую базу `stable/0.2` (commit `640cbc97c565ec6f903174fdb2ed65f8bd45e3`).
- Начата единая рабочая документация в `development/docs/`.
- Следующий запланированный этап: расширение растительности на основе инвентаризации stock assets BeamNG.drive; новые травы/ground cover, деревья и региональные сообщества, включая Амазонию.
- На момент записи реализация этого этапа ещё не начата.

## Правило
Добавлять сюда только изменения, важные для продолжения разработки: новые функции, существенные исправления, архитектурные решения, неудачные подходы, подтверждённые runtime-результаты и handoff.

- Зафиксировано обязательное правило: каждый комплект runtime-изменений, который пользователь должен установить и запустить, получает новый build ID (+0.001), даже для самой мелкой правки. ID синхронизируется в release_info.lua, install.py, HUD/runtime/JSON и документации до выдачи команд на установку. Документационные правки без установки игры номер не меняют.


## Build 0.003 · 2026-12-22
- Bumped the in-game build/version marker from `0.002` to `0.003` so the updated development package is distinguishable after installation.
- Synchronized `release_info.lua`, Performance Monitor JSON build metadata and `install.py` archive verification.

## Build 0.004 · 2026-12-22\n- Изменён порядок сохранения Performance Monitor: пользовательский каталог, Desktop/EarthNG_Performance_Logs, затем доступные OneDrive/Documents и Documents.\n- Сохранение проверяет фактическое открытие файла и автоматически переходит к следующему каталогу при ошибке.\n- Синхронизированы runtime build marker, installer и документация.\n\n## Build 0.005 · 2026-12-22\n- Перенесено сохранение отчётов в активную пользовательскую папку BeamNG через `FS:getUserPath()`, в подкаталог `EarthNG_Performance_Logs`.\n- Полностью переведены на русский вкладка инструкции, подписи полей и пояснения Performance Monitor.\n- Синхронизированы build markers и установщик.\n\n## Unreleased · EarthNG Performance Monitor
- Added a separate Performance Monitor Lua extension and HUD app.
- Added game-loop timing capture, rolling live stats, percentile/stutter summaries, time-series samples, Lua heap samples and timestamped JSON export.
- Added installer deployment and runtime loading on the EarthNG world.
- Fixed the Lua extension path to BeamNG's nested `e2r/performance/monitor.lua` mapping and registered manual unload mode in `scripts/earth2road_world/modScript.lua` before loading EarthNG.
- Runtime and filesystem behavior still require an in-game validation pass; GPU frame time is not measured.


## Build 0.006 · 2026-12-22
- Убрана попытка создавать каталоги из Performance Monitor: папка должна существовать заранее.
- JSON сохраняется непосредственно в пользовательскую папку Documents: `C:/Users/AlexeyB/Documents/Perfomance Tests BeamNG drive`; путь можно переопределить в поле «Папка для отчётов».
- Синхронизированы runtime build marker, installer и документация.
- Проверка записи файла в BeamNG ожидает подтверждения пользователя.


## Build 0.007 · 2026-12-22
- Удалён прямой файловый ввод-вывод через `io.open` и абсолютный путь Windows.
- Сохранение переведено на штатные API BeamNG: `FS:directoryCreate` и `jsonWriteFile`, по рабочему шаблону существующего `e2r/editstore.lua`.
- JSON сохраняется в `settings/earthng/performance/` внутри активной пользовательской папки BeamNG; после записи проверяются существование и размер файла через FS.
- Синхронизированы build markers и установщик. Требуется подтверждение runtime-записи в игре.


## Build 0.008 · 2026-12-22
- Отключён frame sampling и расчёт live-статистики, пока запись не запущена; `onUpdate` сразу выходит в idle-состоянии.
- Добавлено сворачивание Performance Monitor до компактной строки заголовка с кнопкой разворачивания.
- Синхронизированы Lua build marker, release info и EXPECTED_BUILD_ID установщика.


## Build 0.014 · 2026-12-22
- Tunnel roads are registered in the water-cover mask. Deep WaterBlock volumes stop at tunnel corridors, while thin 0.08 m surface-only blocks preserve an uninterrupted lake/sea surface above them.
- The tunnel cutter reaches 1.5 m below the road floor to remove shallow foundation intrusions.
- city3d static DAE replacements, facade accessories and loose displays are suppressed when a tunnel intersects the building footprint or lies within the 3 m foundation probe; the normal building geometry remains and is clipped by the tunnel cutter.
- Added regression coverage for tunnel-safe city3d fallback and shallow water above submerged tunnels. BeamNG runtime validation is still required.

## Build 0.013 · 2026-12-22
- Fixed tunnel clipping at partial polygon intersections: outside wall and foundation fragments are preserved when the remaining inside polygon collapses during plane clipping.

## Build 0.012 · 2026-12-22
- Tunnel portal shells are clipped against intersecting tunnel volumes, removing internal concrete walls at junctions while keeping each tunnel's own shell.
- Tunnel carving now also clips building facade and `col_bldg` collision geometry inside the tunnel clearance, so foundations no longer block the carriageway.
- Added two focused regression tests for intersecting tunnels and building-wall/collision clearance.

## Build 0.011 · 2026-12-22
- Исправлено объединение сеток соседних тайлов: пустой слой тоннеля теперь имеет приоритет над обычной землёй в общей точке, поэтому соседний тайл не может закрыть вход.
- Добавлен регрессионный тест на конфликт пустой ячейки с обычной ячейкой соседнего тайла.

## Build 0.010 · 2026-12-22
- Исправлено вырезание тоннелей в TerrainBlock: сетка проверяет трубу и на высоте DEM, и на фактической высоте поверхности земли.
- Квадраты TerrainBlock дополнительно помечаются отверстиями, если в тоннель попадает любой из их углов, включая границы соседних тайлов.
- Пустые ячейки сохраняют высоту поверхности, но получают пустой слой TerrainBlock, чтобы не создавать земляную стенку поперёк входа.
- Добавлены проверки обработки пустых ячеек и стыка тайлов. Runtime-проверка тоннелей в BeamNG ожидает подтверждения пользователя.

## Build 0.009 · 2026-12-22
- Исправлен fallback офлайн-карты: при ошибке загрузки PNG-тайла используется более грубый родительский тайл; ошибочный ресурс запоминается, чтобы не повторять неудачную загрузку каждый кадр.
- Установщик проверяет все уникальные тайлы basemap по PNG signature, SHA-1-префиксу имени и фактическому декодированию Pillow; проблемы выводятся как предупреждения с путями.
- Синхронизированы Performance Monitor BUILD, `release_info.lua` и `EXPECTED_BUILD_ID` установщика.
- Проверка восстановления карты в BeamNG ожидает подтверждения пользователя.

## Build 0.029 material update
- Replaced the uniform dirt_crumbly material on narrow rural field-track overlays with BeamNG's stock Dirt_road_variation_02 decal, preserving road geometry and separate opacity masks.
- Restored the original 16:1 texture aspect. Material pack regenerated under fast_art v11.
- Implementation commits: 5df2c68a340d, fdfc30f19a2e, 3907b917, 9c5c6aac.


## Build 0.053 · West Coast redwood canopy
Added six registry-verified redwood models to the existing western North American conifer pool. The western climate selector, material resolver, VFS availability filter and placement policy are unchanged. Runtime marker 0.053; in-game validation pending.


## Build 0.054 · Alpine shrub variety
Added six registry-verified Snowy Mountain shrub models to the existing tundra/alpine shrub pool and registered their level material manifest. The elevation/climate selector, VFS filter and scatter policy are unchanged. Runtime marker 0.054; in-game validation pending.


## Build 0.055 · Temperate forest understory
Added seven registry-verified East Coast USA shrub models to the existing forest-understory pool: five coastal shrub forms and two additional beech bush variants. Registered the beech material manifest. Existing scatter points, density, spacing and VFS filtering are unchanged. Runtime marker 0.055; in-game validation pending.


## Build 0.056 · Tropical deadwood variety
Added six registry-verified Jungle Rock Island deadwood meshes to the existing forest deadwood fallback pool: four dead branch forms, one fallen tropical tree and one dead palm. Existing road clearance, VFS filtering, scatter density and placement rules are unchanged. Runtime marker 0.056; in-game validation pending.


## Build 0.057 · Dry groundcover variety
Added six registry-verified Snowy Mountain groundcover meshes to the existing dry-plant pool: four dry fern forms and two dead-bush forms. The existing arid selector, stock groundcover manifest, VFS filter and scatter policy are reused. Runtime marker 0.057; in-game validation pending.


## Build 0.058 · Mediterranean shrubs and fan palms
Added eight registry-verified Italy vegetation models: four shrub variants to the existing Mediterranean chaparral pool and four fan-palm variants to the existing palm pool. Existing climate selectors, Italy material manifest, VFS filtering and placement policies are unchanged. Runtime marker 0.058; in-game validation pending.
