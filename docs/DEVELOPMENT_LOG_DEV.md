# Development Log — dev

## 2026-12-18 — Retained wheel contact surface probe

**Status: Retained in dev as a reusable diagnostic app.**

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

## 2026-12-18 — Minimal build HUD and separate grass diagnostics

- Replaced the temporary install-check title and expandable release-notes panel with a minimal HUD that shows only the monotonically increasing build ID. Current ID: `0.001`; increment by `0.001` for each subsequent dev build and keep `install.py` verification synchronized.
- Moved GroundCover and grass-streaming telemetry into the separate, hideable `EarthNG Grass Debug` UI app. It listens to the existing diagnostics event, so the underlying telemetry and JSONL diagnostic log remain available.
- Kept the wheel contact material probe as a separate UI app.
- Confirmed the active fast-art material definitions contain no road debug colour override. The field-track PBR material fix remains in place.
- Removed the old combined MOD INFO/grass app and its obsolete archive copy.

## 2026-12-18 — Standalone build-number HUD

- Removed the build-number panel from the world.lua ImGui overlay so it no longer appears as part of the driving debug UI.
- Removed the build line from the Grass Debug app. Grass diagnostics remain unchanged and independently hideable.
- Added a separate compact `EarthNG Build Number` UI app. It listens to the existing grass telemetry event only to read the current build ID; its visible content is just `BUILD <id>`, in larger type, and it can be hidden independently through the UI Apps manager.
- Installer now installs the new app, and both the installer and planet ZIP builder keep UI apps out of the planet archive.
- Incremented the dev build ID from `0.001` to `0.002` and synchronized installer verification.
