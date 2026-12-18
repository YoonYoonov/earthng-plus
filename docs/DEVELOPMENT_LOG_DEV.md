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

- The narrow rural carriageway overlay was traced to ROADS.ruts(), not the footpath ribbon pathMaterial(). It uses ruts_dirt/ruts_two/ruts_gravel/ruts_dry over a thin road bed.
- Reverted the unrelated path_track material experiment; ordinary footpath mapping is back to trodden.
- All field-track overlay variants now share the game's tileable dirt_crumbly PBR maps (albedo, normal, roughness, AO), with neutral tint so the source albedo is preserved. Distinct opacity masks remain for ragged edges and two-track centres.
- Changed the overlay UV repeat from 16 track widths to one track width so the square tileable PBR soil is not stretched along the road.
- The temporary road-colour diagnostic remains removed. The installer writes the normal manifest.
- Requires in-game verification of the visual result and texture scale.
