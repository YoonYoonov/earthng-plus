"""Selective Mapterhorn regional-LiDAR acquisition for EarthNG's 256 px sampler.

Mapterhorn regional PMTiles contain 512 px WebP tiles at source zoom z13+. One source tile is
split losslessly into four 256 px EarthNG tiles at zoom z+1. The current offline build caps
regional acquisition at source z16 (EarthNG z17) where the map footprint is small enough; larger footprints cap at
source z15 (EarthNG z16) to keep acquisition bounded without turning a whole-country build into a multi-terabyte near-field download.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
import time

SOURCE_MIN_ZOOM = 13
SOURCE_MAX_ZOOM = 16
MAX_Z16_SOURCE_TILES = 4096
SOURCE_SIZE = 512
OUTPUT_SIZE = 256
MISS_TTL_SECONDS = 30 * 86400
RELEASE = '0.0.13'


def _xy(lon: float, lat: float, zoom: int) -> tuple[float, float]:
    lat = max(-85.0511287798, min(85.0511287798, lat))
    n = 1 << zoom
    return (min(n - 1e-9, max(0.0, (lon + 180.0) / 360.0 * n)),
            min(n - 1e-9, max(0.0, (1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) * 0.5 * n)))


# Per-zoom request ceilings keep country-sized builds from enumerating millions of
# candidate tiles. A pass over its ceiling is skipped as a whole; lower zoom passes remain.
MAX_SOURCE_TILES = {13: 65536, 14: 32768, 15: 16384, 16: MAX_Z16_SOURCE_TILES}


def _tile_keys(index: dict, zoom: int, catalog: dict, limit: int) -> set[tuple[int, int]]:
    """Enumerate only map-footprint tiles inside listed z6 archives.

    Intersect at z6 first. Enumerating every z13–z16 tile in a country's bbox and filtering
    by archive afterwards can allocate millions of guaranteed misses on large extracts.
    """
    n = 1 << zoom
    shift = zoom - 6
    keys = set()
    coverages = [entry["coverage"] for entry in index.get("tiles", {}).values()]
    for west, south, east, north in coverages:
        # The map tile may span several z6 parents. Visit only those parents, then clip
        # the source-zoom range to the actual intersection with each archive square.
        x0, y0 = _xy(west, north, 6)
        x1, y1 = _xy(east, south, 6)
        for px in range(max(0, math.floor(x0)), min(63, math.floor(x1)) + 1):
            for py in range(max(0, math.floor(y0)), min(63, math.floor(y1)) + 1):
                archive = catalog.get((px, py))
                if archive is None or zoom > archive["max_zoom"]:
                    continue
                aw, ae = px * 360.0 / 64.0 - 180.0, (px + 1) * 360.0 / 64.0 - 180.0
                an = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * py / 64.0))))
                ass = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * (py + 1) / 64.0))))
                iw, isouth = max(west, aw), max(south, ass)
                ie, inorth = min(east, ae), min(north, an)
                if iw > ie or isouth > inorth:
                    continue
                tx0, ty0 = _xy(iw, inorth, zoom)
                tx1, ty1 = _xy(ie, isouth, zoom)
                # One source-tile halo keeps bilinear sampling continuous at the build boundary.
                for x in range(max(0, math.floor(tx0) - 1), min(n - 1, math.floor(tx1) + 1) + 1):
                    for y in range(max(0, math.floor(ty0) - 1), min(n - 1, math.floor(ty1) + 1) + 1):
                        neighbour = catalog.get((x >> shift, y >> shift))
                        if neighbour is None or zoom > neighbour["max_zoom"]:
                            continue
                        keys.add((x, y))
                        if len(keys) > limit:
                            return keys
    return keys


def _paths(cache, zoom, x, y):
    cache = Path(cache)
    raw = cache / "terrain" / "mapterhorn" / "regional" / RELEASE / str(zoom) / str(x) / f"{y}.webp"
    miss = cache / "terrain" / "mapterhorn" / "regional-miss" / RELEASE / str(zoom) / str(x) / f"{y}.json"
    provenance = raw.with_suffix(".source.json")
    outputs = [cache / "terrain" / str(zoom + 1) / str(2 * x + dx) / f"{2 * y + dy}.png"
               for dx in (0, 1) for dy in (0, 1)]
    return raw, miss, outputs, provenance


def _fresh_miss(path: Path) -> bool:
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
        ttl = float(doc.get("ttl_seconds", MISS_TTL_SECONDS))
        return time.time() - float(doc["checked_at"]) < ttl
    except (OSError, ValueError, KeyError, TypeError):
        return False


def audit(index: dict, cache) -> list[Path]:
    """Jobs are raw-tile cache paths; only catalogue-covered z13–z16 tiles are considered."""
    import mapterhorn_coverage as coverage

    catalog = coverage.load_catalog(cache)
    jobs = []
    for zoom in range(SOURCE_MIN_ZOOM, SOURCE_MAX_ZOOM + 1):
        limit = MAX_SOURCE_TILES[zoom]
        keys = _tile_keys(index, zoom, catalog, limit)
        if len(keys) > limit:
            # Skip only this over-budget zoom. Other bounded passes still run, and the
            # global z12 source remains the fallback wherever no regional tile is acquired.
            continue
        for x, y in sorted(keys):
            archive = catalog.get(coverage.z6_parent(zoom, x, y))
            if archive is None or zoom > archive["max_zoom"]:
                continue
            raw, miss, outputs, provenance = _paths(cache, zoom, x, y)
            try:
                source = json.loads(provenance.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                source = {}
            if source.get("release") == RELEASE and source.get("md5") == archive["md5"] and all(p.is_file() for p in outputs):
                continue
            if _fresh_miss(miss):
                continue
            if not raw.is_file():
                jobs.append(raw)
            else:
                # A raw tile can be left by an interrupted normalization. Re-decode it.
                jobs.append(raw)
    return jobs


def _write_miss(path: Path, url: str, ttl=MISS_TTL_SECONDS):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + f".{os.getpid()}.part")
    temporary.write_text(json.dumps({"checked_at": time.time(), "source": url, "ttl_seconds": ttl}), encoding="utf-8")
    os.replace(temporary, path)


def fetch(path: Path, cache=None):
    """Fetch one PMTiles tile and split its 512 px WebP into four lossless 256 px Terrarium PNGs."""
    from PIL import Image
    import mapterhorn_coverage as coverage
    import mapterhorn_pmtiles as pmtiles

    path = Path(path)
    zoom, x, y = int(path.parents[1].name), int(path.parent.name), int(path.stem)
    cache = Path(cache) if cache is not None else path.parents[6]
    raw, miss, outputs, provenance = _paths(cache, zoom, x, y)
    if _fresh_miss(miss):
        return

    try:
        catalog = coverage.load_catalog(cache)
        archive_meta = catalog.get(coverage.z6_parent(zoom, x, y))
        if archive_meta is None or zoom > archive_meta["max_zoom"]:
            _write_miss(miss, "not-listed")
            return
        try:
            source = json.loads(provenance.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            source = {}
        source_valid = source.get("release") == RELEASE and source.get("md5") == archive_meta["md5"]
        if source_valid and all(p.is_file() for p in outputs):
            return
        if not source_valid:
            raw.unlink(missing_ok=True)
        bindings = coverage.load_bindings(cache)
        archive = pmtiles.open_catalog_archive(archive_meta, cache, bindings)
        payload = raw.read_bytes() if raw.is_file() else archive.read_tile(zoom, x, y)
    except (OSError, ValueError) as exc:
        # Regional archives are an enhancement, never a hard dependency: the already-fetched
        # global z12 source remains the deterministic fallback for this map.
        _write_miss(miss, f"archive-unavailable:{type(exc).__name__}:{exc}", ttl=900)
        return
    if payload is None:
        _write_miss(miss, f"pmtiles:{archive_meta['name']}:{zoom}/{x}/{y}")
        return
    if len(payload) > pmtiles.MAX_TILE_BYTES:
        raise ValueError(f"regional WebP tile exceeds safety limit: {zoom}/{x}/{y}")

    raw.parent.mkdir(parents=True, exist_ok=True)
    if not raw.is_file():
        temporary = raw.with_name(raw.stem + f".{os.getpid()}.part.webp")
        temporary.write_bytes(payload)
        os.replace(temporary, raw)

    try:
        with Image.open(raw) as image:
            image.load()
            if image.size != (SOURCE_SIZE, SOURCE_SIZE):
                raise ValueError(f"regional tile {zoom}/{x}/{y} is {image.size}, expected 512x512")
            rgb = image.convert("RGB")
    except (OSError, ValueError):
        raw.unlink(missing_ok=True)
        raise

    for dx in (0, 1):
        for dy in (0, 1):
            target = outputs[dx * 2 + dy]
            if target.is_file() and source_valid:
                continue
            crop = rgb.crop((dx * OUTPUT_SIZE, dy * OUTPUT_SIZE,
                             (dx + 1) * OUTPUT_SIZE, (dy + 1) * OUTPUT_SIZE))
            target.parent.mkdir(parents=True, exist_ok=True)
            temporary = target.with_name(f"{target.stem}.{os.getpid()}.part.png")
            crop.save(temporary, format="PNG", optimize=False)
            os.replace(temporary, target)
    provenance.parent.mkdir(parents=True, exist_ok=True)
    provenance_tmp = provenance.with_name(provenance.name + f".{os.getpid()}.part")
    provenance_tmp.write_text(json.dumps({"release": RELEASE, "md5": archive_meta["md5"]}), encoding="utf-8")
    os.replace(provenance_tmp, provenance)
    miss.unlink(missing_ok=True)
