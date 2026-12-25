"""Pinned Mapterhorn regional-LiDAR coverage catalogue.

This module reads release metadata only. It does not download regional PMTiles archives yet;
the archive reader must enforce the release's integrity/ETag bindings before using range bytes.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
import re
import time
import urllib.request

RELEASE = "0.0.13"
LIST_URL = "https://download.mapterhorn.com/download_urls.json"
MAX_BYTES = 4 * 1024 * 1024
MAX_AGE_SECONDS = 7 * 86400
MIN_ZOOM = 13
MAX_ZOOM = 30
_NAME = re.compile(r"6-([0-9]+)-([0-9]+)\.pmtiles\\Z")
_MD5 = re.compile(r"[0-9a-f]{32}\\Z")


def _valid_int(value, minimum, maximum):
    return type(value) is int and minimum <= value <= maximum


def parse_catalog(body: bytes, release: str = RELEASE) -> dict:
    """Validate a release list and return {(z6_x,z6_y): archive metadata}."""
    if len(body) > MAX_BYTES:
        raise ValueError(f"Mapterhorn catalogue exceeds {MAX_BYTES} bytes")
    doc = json.loads(body)
    if not isinstance(doc, dict) or doc.get("version") != release:
        raise ValueError(f"Mapterhorn catalogue is not pinned release {release}")
    items = doc.get("items")
    if not isinstance(items, list):
        raise ValueError("Mapterhorn catalogue has no items list")
    result = {}
    for item in items:
        if not isinstance(item, dict):
            continue
        name = item.get("name")
        match = _NAME.fullmatch(name) if isinstance(name, str) else None
        if not match:
            continue
        x, y = int(match.group(1)), int(match.group(2))
        if not (0 <= x < 64 and 0 <= y < 64):
            continue
        digest = item.get("md5sum")
        size = item.get("size")
        min_zoom = item.get("min_zoom", MIN_ZOOM)
        max_zoom = item.get("max_zoom")
        if (not isinstance(digest, str) or not _MD5.fullmatch(digest.lower())
                or not _valid_int(size, 1, 1 << 50)
                or not _valid_int(min_zoom, MIN_ZOOM, MAX_ZOOM)
                or min_zoom != MIN_ZOOM
                or not _valid_int(max_zoom, MIN_ZOOM, MAX_ZOOM)):
            continue
        result[(x, y)] = {
            "name": name, "md5": digest.lower(), "size": size,
            "min_zoom": min_zoom, "max_zoom": max_zoom,
        }
    if not result:
        raise ValueError("Mapterhorn catalogue contains no valid regional archives")
    return result


def _catalog_path(cache) -> Path:
    return Path(cache) / "terrain" / "mapterhorn" / RELEASE / "download_urls.json"


def load_catalog(cache, refresh=False) -> dict:
    """Read cached metadata; refresh after seven days, keeping stale data on network failure."""
    path = _catalog_path(cache)
    body = None
    if path.is_file() and not refresh:
        try:
            if time.time() - path.stat().st_mtime < MAX_AGE_SECONDS:
                body = path.read_bytes()
        except OSError:
            pass
    if body is None:
        request = urllib.request.Request(LIST_URL, headers={
            "User-Agent": "EarthNG-Plus/NextGen-Terrain (+https://github.com/YoonYoonov/earthng-plus)",
            "Accept": "application/json",
        })
        try:
            with urllib.request.urlopen(request, timeout=30, context=__import__("tls").context()) as response:
                if response.status != 200:
                    raise OSError(f"Mapterhorn catalogue HTTP {response.status}")
                body = response.read(MAX_BYTES + 1)
            if len(body) > MAX_BYTES:
                raise ValueError(f"Mapterhorn catalogue exceeds {MAX_BYTES} bytes")
            # Validate before replacing the last known-good copy.
            parse_catalog(body)
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary = path.with_name(f"{path.name}.{os.getpid()}.part")
            temporary.write_bytes(body)
            os.replace(temporary, path)
        except (OSError, ValueError):
            if path.is_file():
                stale = path.read_bytes()
                return parse_catalog(stale)
            raise
    return parse_catalog(body)


def z6_parent(zoom: int, x: int, y: int) -> tuple[int, int]:
    if not _valid_int(zoom, 6, MAX_ZOOM):
        raise ValueError(f"invalid Web-Mercator zoom: {zoom!r}")
    limit = 1 << zoom
    if not (_valid_int(x, 0, limit - 1) and _valid_int(y, 0, limit - 1)):
        raise ValueError(f"tile coordinate outside z{zoom}: {x}/{y}")
    shift = zoom - 6
    return x >> shift, y >> shift


def max_zoom_for_tile(catalog: dict, zoom: int, x: int, y: int):
    """Deepest regional archive zoom for a tile, or None when its z6 parent has no archive."""
    if zoom <= 12:
        return None
    archive = catalog.get(z6_parent(zoom, x, y))
    if archive is None or zoom > archive["max_zoom"]:
        return None
    return archive["max_zoom"]


def coverage_summary(index: dict, cache) -> dict:
    """Summarize archives intersecting the OSM package's geographic tile coverage."""
    catalog = load_catalog(cache)
    parents = set()
    for entry in index.get("tiles", {}).values():
        west, south, east, north = entry["coverage"]
        south = max(-85.0511287798, min(85.0511287798, south))
        north = max(-85.0511287798, min(85.0511287798, north))
        x0 = max(0, min(63, math.floor((west + 180.0) / 360.0 * 64)))
        x1 = max(0, min(63, math.floor((east + 180.0) / 360.0 * 64)))
        y0 = max(0, min(63, math.floor((1.0 - math.asinh(math.tan(math.radians(north))) / math.pi) / 2.0 * 64)))
        y1 = max(0, min(63, math.floor((1.0 - math.asinh(math.tan(math.radians(south))) / math.pi) / 2.0 * 64)))
        parents.update((x, y) for x in range(min(x0, x1), max(x0, x1) + 1)
                       for y in range(min(y0, y1), max(y0, y1) + 1))
    selected = [catalog[key] for key in sorted(parents) if key in catalog]
    return {
        "release": RELEASE,
        "archives": len(selected),
        "max_zoom": max((item["max_zoom"] for item in selected), default=12),
        "catalog_archives": len(catalog),
    }
