"""Build-time ground filtering for Mapterhorn's explicitly classified global DSM tiles.

This module processes only global z12 tiles classified as GLO30 DSM by the pinned class map.
It never filters regional PMTiles, confirmed/possible DTM, AWS fallback tiles, or unknown sources.
The original WebP source tiles remain untouched in the generator cache.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path

import numpy as np

VERSION = 1
ZOOM = 12
TILE = 512
MARGIN = 96

WINDOW_M = 400.0
THRESHOLD_M = 2.0
SLOPE_K = 0.35
MAX_CUT_M = 45.0
RELIEF_M = 600.0
RELIEF_OPEN_M = 150.0
RELIEF_HILLS_M = 90.0
RELIEF_FLAT_M = 40.0
TERRAIN_CUT_M = (35.0, 55.0)


def _odd_window(metres: float, px_m: float) -> int:
    return max(3, int(round(metres / max(px_m, 1e-3))) | 1)


def _extreme_axis(array: np.ndarray, width: int, axis: int, maximum: bool) -> np.ndarray:
    """Linear-time van Herk/Gil-Werman running min/max with edge-replicated padding."""
    if width <= 1:
        return array
    radius = width // 2
    length = array.shape[axis]
    base = length + 2 * radius
    padded_length = base + (-base % width)
    pads = [(0, 0)] * array.ndim
    pads[axis] = (radius, radius + padded_length - base)
    padded = np.moveaxis(np.pad(array, pads, mode="edge"), axis, -1)
    blocks = padded.reshape(*padded.shape[:-1], padded_length // width, width)
    op = np.maximum if maximum else np.minimum
    prefix = op.accumulate(blocks, axis=-1).reshape(padded.shape)
    suffix = op.accumulate(blocks[..., ::-1], axis=-1)[..., ::-1].reshape(padded.shape)
    result = op(suffix[..., :length], prefix[..., width - 1:width - 1 + length])
    return np.moveaxis(result, -1, axis)


def _erode(array: np.ndarray, width: int) -> np.ndarray:
    return _extreme_axis(_extreme_axis(array, width, 0, False), width, 1, False)


def _dilate(array: np.ndarray, width: int) -> np.ndarray:
    return _extreme_axis(_extreme_axis(array, width, 0, True), width, 1, True)


def _opening(array: np.ndarray, width: int) -> np.ndarray:
    return _dilate(_erode(array, width), width)


def _box_mean(array: np.ndarray, width: int) -> np.ndarray:
    radius = width // 2
    padded = np.pad(array, ((radius, radius), (radius, radius)), mode="edge").astype(np.float64, copy=False)
    integral = np.pad(padded, ((1, 0), (1, 0))).cumsum(axis=0).cumsum(axis=1)
    total = (integral[width:, width:] - integral[:-width, width:]
             - integral[width:, :-width] + integral[:-width, :-width])
    return (total / float(width * width)).astype(np.float32)


def ground(array: np.ndarray, px_m: float) -> np.ndarray:
    """Remove narrow DSM objects using a slope- and relief-aware morphological opening."""
    source = np.ascontiguousarray(array, dtype=np.float32)
    if source.ndim != 2 or not np.isfinite(source).all():
        raise ValueError("ground filter expects a finite 2D elevation array")
    w = _odd_window(WINDOW_M, px_m)
    wr = _odd_window(RELIEF_M, px_m)
    w_small = _odd_window(RELIEF_OPEN_M, px_m)
    w_half = max(3, (w // 2) | 1)
    needed = max(w // 2, wr // 2 + w_small // 2, w_half // 2)
    if needed > MARGIN:
        raise ValueError(f"ground-filter halo {MARGIN}px is too small for this latitude ({needed}px required)")

    opened = _opening(source, w)
    cut = source - opened
    mean = _box_mean(opened, w_half)
    gy, gx = np.gradient(mean, px_m, px_m)
    rise = np.hypot(gx, gy) * (WINDOW_M * 0.5)
    threshold = THRESHOLD_M + SLOPE_K * rise
    soft = max(THRESHOLD_M, 0.5)
    strength = np.clip((cut - threshold) / soft, 0.0, 1.0)

    small_opened = _opening(source, w_small)
    relief = _dilate(small_opened, wr) - _erode(small_opened, wr)
    strength *= np.clip((RELIEF_HILLS_M - relief) / (RELIEF_HILLS_M - RELIEF_FLAT_M), 0.0, 1.0)
    deep = _dilate(cut, w)
    strength *= np.clip((TERRAIN_CUT_M[1] - deep) / (TERRAIN_CUT_M[1] - TERRAIN_CUT_M[0]), 0.0, 1.0)
    lowering = np.minimum(cut * strength, MAX_CUT_M)
    return np.ascontiguousarray(source - lowering, dtype=np.float32)


def _pixel_size(y: int) -> float:
    n = 1 << ZOOM
    latitude = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * (y + 0.5) / n))))
    return 40075016.686 * math.cos(math.radians(latitude)) / n / TILE


def _raw_path(cache: Path, x: int, y: int) -> Path:
    return cache / "terrain" / "mapterhorn" / str(ZOOM) / str(x) / f"{y}.webp"


def _miss_path(cache: Path, x: int, y: int) -> Path:
    return _raw_path(cache, x, y).with_suffix(".miss.json")


def _read_heights(path: Path) -> tuple[np.ndarray, str]:
    from PIL import Image
    payload = path.read_bytes()
    with Image.open(path) as image:
        image.load()
        if image.size != (TILE, TILE):
            raise ValueError(f"Mapterhorn DSM tile has dimensions {image.size}, expected 512x512: {path}")
        rgb = np.asarray(image.convert("RGB"), dtype=np.uint8)
    heights = (rgb[..., 0].astype(np.float32) * 256.0
               + rgb[..., 1].astype(np.float32)
               + rgb[..., 2].astype(np.float32) / 256.0 - 32768.0)
    return heights, hashlib.sha256(payload).hexdigest()


def _load_context(cache: Path, x: int, y: int, centre: np.ndarray):
    n = 1 << ZOOM
    mosaic = np.empty((TILE + 2 * MARGIN, TILE + 2 * MARGIN), dtype=np.float32)
    hashes = []
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            nx, ny = (x + dx) % n, y + dy
            r0, r1 = (0, MARGIN) if dy < 0 else (MARGIN + TILE, 2 * MARGIN + TILE) if dy > 0 else (MARGIN, MARGIN + TILE)
            c0, c1 = (0, MARGIN) if dx < 0 else (MARGIN + TILE, 2 * MARGIN + TILE) if dx > 0 else (MARGIN, MARGIN + TILE)
            if dx == 0 and dy == 0:
                tile, digest = centre, "centre"
            elif not 0 <= ny < n:
                tile, digest = None, "edge"
            else:
                path = _raw_path(cache, nx, ny)
                if path.is_file():
                    tile, digest = _read_heights(path)
                elif _miss_path(cache, nx, ny).is_file():
                    tile, digest = None, "mapterhorn-404"
                else:
                    return None, None
            if tile is None and digest == "mapterhorn-404":
                mosaic[r0:r1, c0:c1] = 0.0
            elif tile is None:
                if dy == 0:
                    rr = np.clip(np.arange(r0, r1) - MARGIN, 0, TILE - 1)
                    cc = np.clip(np.arange(c0, c1) - MARGIN, 0, TILE - 1)
                    mosaic[r0:r1, c0:c1] = centre[np.ix_(rr, cc)]
                elif dy < 0:
                    if dx == 0:
                        mosaic[r0:r1, c0:c1] = centre[:MARGIN, :]
                    elif dx < 0:
                        mosaic[r0:r1, c0:c1] = centre[:MARGIN, :MARGIN]
                    else:
                        mosaic[r0:r1, c0:c1] = centre[:MARGIN, -MARGIN:]
                else:
                    if dx == 0:
                        mosaic[r0:r1, c0:c1] = centre[-MARGIN:, :]
                    elif dx < 0:
                        mosaic[r0:r1, c0:c1] = centre[-MARGIN:, :MARGIN]
                    else:
                        mosaic[r0:r1, c0:c1] = centre[-MARGIN:, -MARGIN:]
            else:
                sr = slice(TILE - MARGIN, TILE) if dy < 0 else slice(0, MARGIN) if dy > 0 else slice(0, TILE)
                sc = slice(TILE - MARGIN, TILE) if dx < 0 else slice(0, MARGIN) if dx > 0 else slice(0, TILE)
                mosaic[r0:r1, c0:c1] = tile[sr, sc]
            hashes.append(digest)
    return mosaic, hashes


def _marker_path(raw: Path) -> Path:
    return raw.with_suffix(".ground.json")


def _atomic_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + f".{os.getpid()}.part")
    temporary.write_text(json.dumps(value, sort_keys=True, separators=(",", ":")), encoding="utf-8")
    os.replace(temporary, path)


def apply(index: dict, cache, emit=print) -> tuple[int, int]:
    """Filter cached global DSM tiles after acquisition; returns (filtered, skipped)."""
    import mapterhorn_class
    import mapterhorn_dem

    cache = Path(cache)
    class_map = mapterhorn_class.load(cache)
    keys = sorted(mapterhorn_dem._keys(index))
    filtered = skipped = 0
    for x, y in keys:
        if class_map.tile_class(ZOOM, x, y) != "glo30_dsm":
            continue
        raw = _raw_path(cache, x, y)
        if not raw.is_file() or _miss_path(cache, x, y).is_file():
            skipped += 1
            continue
        try:
            centre, centre_hash = _read_heights(raw)
            context, hashes = _load_context(cache, x, y, centre)
        except (OSError, ValueError) as exc:
            emit(f"Ground filter skipped z12/{x}/{y}: {exc}")
            skipped += 1
            continue
        if context is None:
            skipped += 1
            continue
        marker = _marker_path(raw)
        expected = {"version": VERSION, "class_sha256": mapterhorn_class.SHA256,
                    "inputs": hashes, "centre_sha256": centre_hash}
        targets = [cache / "terrain" / "13" / str(2 * x + dx) / f"{2 * y + dy}.png"
                   for dx in (0, 1) for dy in (0, 1)]
        coarse_path = cache / "terrain" / "12" / str(x) / f"{y}.png"
        try:
            if json.loads(marker.read_text(encoding="utf-8")) == expected and coarse_path.is_file() and all(p.is_file() for p in targets):
                continue
        except (OSError, ValueError):
            pass
        try:
            result = ground(context, _pixel_size(y))[MARGIN:MARGIN + TILE, MARGIN:MARGIN + TILE]
        except (ValueError, FloatingPointError) as exc:
            emit(f"Ground filter skipped z12/{x}/{y}: {exc}")
            skipped += 1
            continue

        from PIL import Image
        rgb = mapterhorn_dem._terrarium_rgb(result)
        for dx in (0, 1):
            for dy in (0, 1):
                crop = rgb[dy * 256:(dy + 1) * 256, dx * 256:(dx + 1) * 256]
                target = targets[dx * 2 + dy]
                mapterhorn_dem._atomic_png(Image.fromarray(crop, mode="RGB"), target)
        overview = result.reshape(256, 2, 256, 2).mean(axis=(1, 3))
        coarse = Image.fromarray(mapterhorn_dem._terrarium_rgb(overview), mode="RGB")
        mapterhorn_dem._atomic_png(coarse, coarse_path)
        _atomic_json(marker, expected)
        filtered += 1
    return filtered, skipped
