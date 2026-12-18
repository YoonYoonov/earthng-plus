# Development Log — dev

## 2026-12-18 — Temporary wheel contact surface probe

**Status: Implemented in dev; requires in-game verification.**

- Added a lightweight, read-only probe that samples the player's wheel contact material IDs every 0.4 seconds while driving in the EarthNG world.
- The Vehicle Lua side reads `wheels.wheels[*].contactMaterialID1/2` and resolves the IDs through `particles.getMaterialsParticlesTable()`. It sends the result to Game Engine Lua using the documented Vehicle-to-GE queue.
- The probe swaps the pair when ID 4 (rubber/tire side) is first, matching an existing BeamNG vehicle extension's handling of the contact pair.
- Added the small `EarthNG Surface Probe` in-game UI app. It displays the primary contact material name and ID for each wheel.
- No road materials, generated geometry, ground physics, or vehicle setup are changed. No grass diagnostics are included.
- Important limitation: these are **physics contact material / ground-model names**, not guaranteed visual PBR material slot names. The generated path ribbons have their own render material, assigned by ROADS.pathMaterial() in generator.lua.

**Test required:** add the `EarthNG Surface Probe` app from the in-game UI Apps menu, drive onto one of the target narrow forest tracks, and read the material name/ID shown for the wheels. Test both the grey and brown variants if possible.


## 2026-12-18 — Dedicated unpaved path material

- The narrow mapped path surface is a separate generated ribbon: generator.lua builds a polygon with drape() and submits it to scene.polygon() above the underlying terrain road.
- Unpaved path/track/bridleway ribbons now use one dedicated material ID, e2rf_path_track, instead of the generic e2rf_trodden.
- The new material uses BeamNG's tileable crumbly-soil PBR set (albedo, normal, roughness and ambient occlusion) at a 2.5 m planar repeat. The physics ground model remains DIRT.
- Removed the temporary road-colour diagnostic, its manifest overrides, installer backup handling, and related documentation. The installer now writes the normal manifest with the current material definitions.
- Requires in-game verification of the visual result and texture scale.
