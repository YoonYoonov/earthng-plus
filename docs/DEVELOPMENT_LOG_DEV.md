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
