# First Baseline Build: User Handoff

**Branch:** `feature/earthng-1.3-radar`  
**Purpose:** Test the existing generator/Flora baseline in BeamNG before connecting the new Phase 7 habitat resolver.

## What this build contains

- The current native release runtime and existing `generator.lua` / `biome.lua` / `flora.lua` path.
- Existing climate and zone selection, OSM forest/wetland/water context, tree and understory selection, model availability checks and fallback behavior.
- All current `mod/` files from the branch, including isolated Phase 7 modules. Their presence in the archive does not mean they are loaded by the generator.
- No new generator rewrite, density/weight change, regional registry activation or new riparian rule.

## Required local prerequisite

The installer overlays the branch onto the official baseline `earthng_planet.zip` already installed in the BeamNG user folder. It cannot create a faithful player package from this repository alone because the full source rebuild requires private planet assets that are not in the checkout.

Expected baseline file:

`%LOCALAPPDATA%\\BeamNG.drive\\current\\mods\\earthng_planet.zip`

Some installations use:

`%LOCALAPPDATA%\\BeamNG\\BeamNG.drive\\current\\mods\\earthng_planet.zip`

The installer checks both standard user-folder layouts when `--game-dir` is omitted.

## Install

1. Close BeamNG.drive completely.
2. Open PowerShell in the repository root.
3. Make sure the checkout is on the intended branch and up to date:

```powershell
git switch feature/earthng-1.3-radar
git pull
```

4. Run the existing installer in baseline mode:

```powershell
py install.py --lang en --skip-ecoregion-artifacts
```

If automatic BeamNG-folder detection fails, pass the actual folder containing `mods\\`:

```powershell
py install.py --game-dir "$env:LOCALAPPDATA\\BeamNG.drive\\current" --lang en --skip-ecoregion-artifacts
```

If the baseline `earthng_planet.zip` is missing, install the official EarthNG planet once through EarthNG.exe, then rerun the command. Do not substitute an arbitrary ZIP.

The installer tries a full source build first. If the private planet assets are absent, it overlays the repository's `mod/` tree and generated level files onto the installed baseline ZIP. It validates ZIP CRCs and required runtime entries, creates a backup if one is not already present, and replaces the installed ZIP using the existing atomic-install routine.

The `--skip-ecoregion-artifacts` flag explicitly prevents optional RESOLVE query artifacts from being installed for this first baseline test.

## First launch checklist

After the installer reports `Installed and verified`:

1. Start BeamNG.drive.
2. Load the EarthNG planet through the normal release route.
3. Wait for the selected area and nearby tiles to finish generating.
4. Check whether ordinary trees and forest stands appear.
5. Check whether shrubs/understory and mapped wetland/river-edge vegetation appear where expected.
6. Look for missing/invisible models, Lua errors, empty tiles, repeated duplicate trees or severe density spikes.
7. If anything fails, stop and preserve the fresh log before changing more code.

Useful log location:

`%LOCALAPPDATA%\\BeamNG.drive\\current\\logs\\beamng.log`

The exact folder may follow the alternate BeamNG user-folder layout above.

## What to send back after the launch

- Whether the planet loaded successfully.
- The approximate location/area tested.
- Whether trees spawned and rendered.
- Any visible placement problem.
- The relevant Lua error excerpt or the fresh `beamng.log` if startup/generation failed.

Do not run Python source builders, RESOLVE tools or manual Lua commands during the game test. The point is to exercise the normal installed mod path.

## Rollback

The installer creates a fresh backup of the currently installed ZIP before every replacement. The first backup is `mods\\earthng_planet.zip.backup`; later backups receive a timestamped filename beside it.

If the new package prevents the planet from loading, close BeamNG and restore the backup created by that installation over `mods\\earthng_planet.zip`.

## Validation boundary

The repository audit confirms the source call path and package construction logic by inspection. No local installed ZIP, BeamNG VFS, model rendering or in-game behavior has been inspected from this remote session. The first launch is the actual runtime validation, not a ceremonial checkbox.
