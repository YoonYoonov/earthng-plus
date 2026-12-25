"""Download Mapterhorn's 512 px Terrarium WebP tiles and adapt them to EarthNG's offline grid.

EarthNG's terrain readers consume 256 px Terrarium PNG tiles. A Mapterhorn z12/512 tile has
the same ground footprint as a 2x2 set of EarthNG z13/256 tiles, so splitting it preserves
the source pixel spacing without resampling the fine grid. A 256 px z12 overview is also
written for coarse fallback and for consumers that still expect z12.

The game never calls this module. It runs only in the map builder while preparing a ZIP pack.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import time
import urllib.error
import urllib.request

HOST = "https://tiles.mapterhorn.com"
ZOOM = 12
SOURCE_SIZE = 512
EARTHNG_SIZE = 256
MISS_TTL_SECONDS = 30 * 86400
USER_AGENT = "EarthNG-Plus/NextGen-Terrain (+https://github.com/YoonYoonov/earthng-plus)"


def _tile(lon: float, lat: float) -> tuple[float, float]:
    lat = max(-85.0511287798, min(85.0511287798, lat))
    return ((lon + 180.0) / 360.0 * (1 << ZOOM),
            (1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2.0 * (1 << ZOOM))


def _keys(index: dict) -> list[tuple[int, int]]:
    keys: set[tuple[int, int]] = set()
    for entry in index.get("tiles", {}).values():
        west, south, east, north = entry["coverage"]
        x0, y0 = _tile(west, north)
        x1, y1 = _tile(east, south)
        keys.update((x, y) for x in range(math.floor(x0) - 1, math.floor(x1) + 2)
                    for y in range(math.floor(y0) - 1, math.floor(y1) + 2))
    limit = 1 << ZOOM
    return sorted((x, y) for x, y in keys if 0 <= x < limit and 0 <= y < limit)


def _paths(cache: Path, x: int, y: int):
    raw = cache / "terrain" / "mapterhorn" / str(ZOOM) / str(x) / f"{y}.webp"
    miss = raw.with_suffix(".miss.json")
    coarse = cache / "terrain" / str(ZOOM) / str(x) / f"{y}.png"
    fine = [cache / "terrain" / str(ZOOM + 1) / str(2 * x + dx) / f"{2 * y + dy}.png"
            for dx in (0, 1) for dy in (0, 1)]
    return raw, miss, coarse, fine


def _fresh_miss(path: Path) -> bool:
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
        return time.time() - float(doc["checked_at"]) < MISS_TTL_SECONDS
    except (OSError, ValueError, KeyError, TypeError):
        return False


def audit(index: dict, cache) -> list[Path]:
    """Return source-tile jobs missing either normalized output or a current coverage miss."""
    cache = Path(cache)
    jobs = []
    for x, y in _keys(index):
        raw, miss, coarse, fine = _paths(cache, x, y)
        if raw.is_file() and coarse.is_file() and all(p.is_file() for p in fine):
            continue
        if _fresh_miss(miss) and coarse.is_file():
            continue
        jobs.append(raw)
    return jobs


def _terrarium_rgb(heights):
    import numpy as np
    value = np.rint((np.asarray(heights, dtype=np.float64) + 32768.0) * 256.0).astype(np.int64)
    value = np.clip(value, 0, (1 << 24) - 1)
    return np.stack((value >> 16, (value >> 8) & 255, value & 255), axis=-1).astype("uint8")


def _atomic_png(image, target: Path):
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(f"{target.stem}.{os.getpid()}.part.png")
    image.save(temporary, format="PNG", optimize=False)
    os.replace(temporary, target)


def _fallback(x: int, y: int, coarse: Path):
    import fast_dem
    fast_dem.fetch(coarse)


def fetch(path: Path):
    """Fetch one Mapterhorn z12 source tile and materialize its EarthNG z12/z13 PNGs.

    Mapterhorn 404s (mostly ocean) fall back to the existing AWS Terrarium source.
    Transient errors are raised to country_fetch's bounded retry loop.
    """
    from PIL import Image
    path = Path(path)
    y, x = int(path.stem), int(path.parent.name)
    cache = path.parents[4]
    raw, miss, coarse, fine = _paths(cache, x, y)

    if _fresh_miss(miss):
        if not coarse.is_file():
            _fallback(x, y, coarse)
        return

    if raw.is_file():
        with Image.open(raw) as image:
            image.load()
            rgb = image.convert("RGB")
    else:
        url = f"{HOST}/{ZOOM}/{x}/{y}.webp"
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "image/webp"})
        try:
            with urllib.request.urlopen(request, timeout=30, context=__import__("tls").context()) as response:
                if response.status != 200:
                    raise OSError(f"Mapterhorn HTTP {response.status}: {url}")
                payload = response.read(16 * 1024 * 1024 + 1)
        except urllib.error.HTTPError as exc:
            if exc.code != 404:
                raise
            miss.parent.mkdir(parents=True, exist_ok=True)
            temporary = miss.with_name(f"{miss.name}.{os.getpid()}.part")
            temporary.write_text(json.dumps({"checked_at": time.time(), "url": url}), encoding="utf-8")
            os.replace(temporary, miss)
            _fallback(x, y, coarse)
            return
        if len(payload) > 16 * 1024 * 1024:
            raise ValueError(f"Mapterhorn tile is unexpectedly large: {url}")
        raw.parent.mkdir(parents=True, exist_ok=True)
        temporary = raw.with_name(f"{raw.stem}.{os.getpid()}.part.webp")
        temporary.write_bytes(payload)
        with Image.open(temporary) as image:
            image.load()
            if image.size != (SOURCE_SIZE, SOURCE_SIZE):
                temporary.unlink(missing_ok=True)
                raise ValueError(f"Mapterhorn tile has size {image.size}, expected 512x512: {url}")
            rgb = image.convert("RGB")
        os.replace(temporary, raw)
        miss.unlink(missing_ok=True)

    if rgb.size != (SOURCE_SIZE, SOURCE_SIZE):
        raise ValueError(f"invalid Mapterhorn tile dimensions: {raw}")
    import numpy as np
    from PIL import Image as PILImage
    pixels = np.asarray(rgb, dtype=np.uint8)

    # A 512 px z12 tile is exactly four 256 px z13 tiles. Cropping does not interpolate
    # or discard any source sample; each fine output keeps the original Terrarium RGB values.
    for dx in (0, 1):
        for dy in (0, 1):
            target = fine[dx * 2 + dy]
            if not target.is_file():
                crop = pixels[dy * EARTHNG_SIZE:(dy + 1) * EARTHNG_SIZE,
                              dx * EARTHNG_SIZE:(dx + 1) * EARTHNG_SIZE]
                _atomic_png(PILImage.fromarray(crop, mode="RGB"), target)

    if not coarse.is_file():
        # Coarse overview only. Fine sampling always prefers the lossless z13 children.
        source = np.asarray(rgb, dtype=np.float64)
        heights = source[..., 0] * 256.0 + source[..., 1] + source[..., 2] / 256.0 - 32768.0
        overview_heights = heights.reshape(EARTHNG_SIZE, 2, EARTHNG_SIZE, 2).mean(axis=(1, 3))
        overview = PILImage.fromarray(_terrarium_rgb(overview_heights), mode="RGB")
        _atomic_png(overview, coarse)


def fetch_all(index: dict, cache, emit=print, cancel=None, jobs=16):
    pending = audit(index, cache)
    emit(f"Mapterhorn: {len(pending)} source tiles")
    if not pending:
        return
    from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

    def one(path):
        for attempt in range(6):
            if cancel is not None and cancel.is_set():
                raise InterruptedError("build stopped")
            try:
                fetch(path)
                return
            except Exception:
                if attempt == 5:
                    raise
                if cancel is not None:
                    if cancel.wait(2 + attempt * 2):
                        raise InterruptedError("build stopped")
                else:
                    time.sleep(2 + attempt * 2)

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        remaining = iter(pending)
        active = {pool.submit(one, p) for p in pending[:2 * jobs]}
        iterator = iter(pending[2 * jobs:])
        completed = 0
        try:
            while active:
                if cancel is not None and cancel.is_set():
                    raise InterruptedError("build stopped")
                done, active = wait(active, timeout=0.2, return_when=FIRST_COMPLETED)
                for future in done:
                    future.result()
                    completed += 1
                if done:
                    emit(f"Elevation: {completed}/{len(pending)} Mapterhorn tiles")
                for path in [next(iterator, None) for _ in range(len(done))]:
                    if path is not None:
                        active.add(pool.submit(one, path))
        finally:
            for future in active:
                future.cancel()
