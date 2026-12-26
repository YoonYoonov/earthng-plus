# First NextGen far-terrain pack (developer procedure)

This procedure builds a real, local EGFT pack from the existing country/section DEM cache. It does not modify the shared planet ZIP and does not change the stable `development` branch.

## Requirements

- Windows developer checkout on `feature/nextgen-terrain`.
- Python 3.13 and the packages in `requirements-fast.txt`.
- Rust toolchain.
- Source/DEM data for the selected extract. The normal country builder downloads missing public source data as part of its offline build; regional high-resolution coverage depends on the configured DEM provider and its catalogue.
- Enough free disk space for source tiles, DEM cache, resumable build parts and the output pack. A whole-country build can be very large; start with one small administrative section.

## Build the native kernels

From the repository root in PowerShell:

```powershell
cargo build --release --locked --manifest-path rust/Cargo.toml
if (-not (Test-Path .\\rust\\target\\release\\earthng_native.dll)) {
    throw "Native terrain kernel was not built"
}
if (-not (Test-Path .\\rust\\target\\release\\earthng-mapbuilder.exe)) {
    throw "Native map builder was not built"
}
```

The Python producer loads `earthng_native.dll` through `earthng/native_tool.py`. Having only the standalone `EarthNG.exe` app is not sufficient unless its bundled runtime is being used; the checkout build expects the DLL in `rust/target/release` or `bin`.
The `country_fetch.py build --nextgen-far-level ...` path now checks for `earthng_far_local_mesh` before it downloads/cuts source data or starts DEM acquisition. If the DLL or symbol is missing, it stops immediately with the build command instead of wasting hours and failing at the final export stage.

## Prepare Python

If the checkout does not already have its fast-builder environment:

```powershell
py -3.13 -m venv .venv
.\\.venv\\Scripts\\python.exe -m pip install -r requirements-fast.txt
```

## Generate one section

Use a Geofabrik extract ID and section ID already listed by the builder. First inspect available sections:

```powershell
.\\.venv\\Scripts\\python.exe earthng\\country_fetch.py sections --place <geofabrik-id>
```

Then build one small section with a conservative finest LOD:

```powershell
.\\.venv\\Scripts\\python.exe earthng\\country_fetch.py build --place <geofabrik-id> --section <section-id> --nextgen-far-level 5
```

The option exports every complete available level from L5 through L9. Levels with insufficient DEM coverage (including the 75 m processing halo) are omitted; if no level has complete coverage the build fails rather than producing an empty EGFT manifest. The builder also requires the native `earthng_far_local_mesh` kernel.

Use a section rather than a whole country for the first trial. The tile planner has a per-level cap, and fine LODs can produce many tiles.

## Verify the resulting pack

Do not infer success from the command returning an output path alone. The country builder validates EGFT member hashes and structure while writing. Also check the region manifest inside the resulting country/section ZIP:

- `farQuadtree.manifest` points to the region-scoped EGFT manifest.
- `farQuadtree.tileCount` is greater than zero.
- `farQuadtree.levels` lists the actual exported levels.
- The EGFT manifest tile count and LOD list agree with the region manifest.
- Every referenced tile passes the EGFT hash/header/payload checks.

A successful offline pack build still does not prove in-game rendering. Install the country/section pack using the normal EarthNG workflow, enter that region, enable the hidden preview, and inspect `nextGenFarPreviewStats`. Keep the legacy far renderer visible until coverage, seam, material, frame-time and rollback checks pass.

## Important boundaries

- `install.py` updates the shared planet runtime; it does not generate DEM or country EGFT data.
- The previous installed planet ZIP remains the baseline when private developer assets are absent.
- No companion server is required at runtime.
- This procedure only changes the experimental feature branch and generated local output. Do not merge it into `development` until the full acceptance gates pass.

## Regional coverage and runtime selection

A small regional ZIP is not expected to cover the streamer's full nominal 80 km search radius. The runtime index follows the actual EGFT tile coverage: if a coarse parent is absent but finer descendants exist, it descends into those descendants; branches with no indexed tiles are outside the pack and are ignored. This avoids reporting the surrounding world as missing assets. It does not generate terrain beyond the region's exported DEM coverage. A successful current-selection readiness state means the available tiles for this regional pack have been created, not that an 80 km or global terrain dataset exists.
