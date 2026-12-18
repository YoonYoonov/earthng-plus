# Development Log — dev

## 2026-12-18 — Temporary wheel contact surface probe

**Status: Implemented in dev; requires in-game verification.**

- Added a lightweight, read-only probe that samples the player's wheel contact material IDs every 0.4 seconds while driving in the EarthNG world.
- The Vehicle Lua side reads `wheels.wheels[*].contactMaterialID1/2` and resolves the IDs through `particles.getMaterialsParticlesTable()`. It sends the result to Game Engine Lua using the documented Vehicle-to-GE queue.
- The probe swaps the pair when ID 4 (rubber/tire side) is first, matching an existing BeamNG vehicle extension's handling of the contact pair.
- Added the small `EarthNG Surface Probe` in-game UI app. It displays the primary contact material name and ID for each wheel.
- No road materials, generated geometry, ground physics, or vehicle setup are changed. No grass diagnostics are included.
- Important limitation: these are **physics contact material / ground-model names**, not guaranteed visual PBR material slot names. The first in-game test will show whether the road ribbons expose distinct names. If they only report generic ground models (for example DIRT/GRAVEL), the colour-coded render-material fallback will be needed to identify the visual road material.

**Test required:** add the `EarthNG Surface Probe` app from the in-game UI Apps menu, drive onto one of the target narrow forest tracks, and read the material name/ID shown for the wheels. Test both the grey and brown variants if possible.

## Temporary road-material colour identification

- Added a diagnostic colour for each generated road and footpath material: `road`, `road_major`, `road_worn`, `road_gravel`, `road_dirt`, `road_broken`, `road_track`, their lane variants, `road_sett`, `sidewalk`, `paved`, `footway`, `footway_asphalt`, and `trodden`.
- The diagnostic manifest clears base-colour, normal, roughness, AO, detail and opacity maps for these materials, so each surface displays its own solid identifying colour rather than a texture-tinted result.
- `install.py` refreshes the live user-folder `e2r_stream/fast-art/v10/packs.json` manifest after installing the ZIP. It saves the previous manifest as `packs.json.before-road-material-debug`; texture assets and physics ground types are not changed.
- This is temporary and only in `dev`. After the user identifies the target surface, remove the diagnostic map and restore normal material fields before designing the final PBR material.
