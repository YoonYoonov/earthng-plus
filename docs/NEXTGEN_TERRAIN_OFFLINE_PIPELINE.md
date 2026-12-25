# NextGen Terrain — Offline Map Build Pipeline

Status: implementation started; first Mapterhorn adapter is wired into the existing map builder.
Working branch: `feature/nextgen-terrain`

## Product contract

**The map builder may use the internet. The BeamNG.drive game runtime must not need the internet to load or play an installed map.**

The new terrain source is an authoring/build-time dependency only. A finished map remains a normal EarthNG ZIP mod installed under the user's BeamNG `mods` folder. The game reads the elevation grids, road profiles, structures and other generated content already stored in that ZIP.

No Mapterhorn URL, HTTP request, PMTiles reader or remote terrain service is required by the Lua runtime.

## Existing EarthNG flow

1. The user searches for a place, draws a rectangle or selects a route in EarthNG.exe.
2. The builder obtains the required OSM source data and cuts it into EarthNG source tiles.
3. The Elevation stage downloads missing DEM source tiles into the persistent EarthNG data/cache directory.
4. `fast_sources` reads the local DEM mosaic and solves the connected road graph against it. Junction heights are shared; bridges and tunnels keep their specialized constraints.
5. `build_country.py` exports road XYZ profiles and sampled terrain grids into the map-pack format.
6. The pack is zipped and installed into BeamNG's `mods` directory.
7. BeamNG loads the installed pack through the existing Lua runtime. No network request is made for terrain.

The cache and build intermediates live outside the game ZIP. The ZIP contains the finished runtime data, not the raw Mapterhorn downloads, OSM PBF or a Python server.

## First Mapterhorn adapter

File: `earthng/mapterhorn_dem.py`

- Requests the public Mapterhorn z12 WebP tile endpoint during the builder's Elevation stage.
- Treats the source tile as a 512 x 512 Terrarium-encoded elevation image.
- Splits it losslessly into four 256 x 256 EarthNG z13 PNG tiles. This preserves the source sample spacing and fits the current EarthNG `Terrain` reader without changing its tile format.
- Produces a coarser 256 x 256 z12 overview for fallback and existing consumers.
- On a Mapterhorn HTTP 404 (commonly ocean/no-data), falls back to the existing AWS Terrarium z12 tile.
- Caches raw Mapterhorn WebP tiles, normalized EarthNG PNG tiles and short-lived coverage misses under the persistent build cache.
- Retries transient failures through the existing bounded downloader retry loop.

The adapter intentionally starts with Mapterhorn's global z12 tile endpoint. It does **not** yet read the deeper regional PMTiles LiDAR archives used by the full BeamNG.Earth pipeline. That is a later resolution upgrade, not something to imply is already implemented.

## Integration points

- `earthng/country_fetch.py::fetch_dem` selects Mapterhorn by default. Set `EARTHNG_DEM_SOURCE=terrarium` to build with the previous AWS-only path for comparison or rollback.
- The normalized tiles use the existing `terrain/12` and `terrain/13` cache layout.
- `fast_sources.dem_zoom` sees the z13 tiles and uses the existing fine-grid path.
- `fast_sources.source_identity` already includes the z12 tile and all four z13 children (size and modification time), so a changed DEM invalidates the dependent source index and triggers a fresh road-profile solve when the index is rebuilt.
- `build_country.py` records Mapterhorn's attribution page and the AWS fallback source in pack credits.

## Offline and cache behaviour

- Once a region's normalized elevation tiles are cached, rebuilding it does not need to download those same elevation tiles again.
- If the builder is offline and a required tile is not cached, the build cannot invent missing source data; it must stop with a download error. This does not affect already installed ZIP maps.
- After installation, the game can be launched with the network disconnected. Terrain, roads, bridges and tunnels are loaded from the ZIP pack and the installed EarthNG planet assets.
- Rebuilding an existing region is how a user adopts a newer terrain source. Existing installed packs do not mutate themselves.

## Important boundaries before broad public release

1. Mapterhorn's regional source composition and data redistribution terms must be recorded per source. A generic attribution link is not a substitute for the full source/licence registry.
2. The first adapter only consumes z12 global tiles. Deeper regional DTM/LiDAR archives and per-region source priority remain future work.
3. The adapter has not yet been exercised by a packaged EarthNG.exe build or an in-game map. The user will perform the first practical map build and game check; automated tests remain deferred unless a concrete failure requires them.
4. The current pack format and Lua runtime are intentionally unchanged.
