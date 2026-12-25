"""Conservative overlap-based vertical alignment for regional Mapterhorn tiles.

The regional archive catalogue does not publish per-tile vertical datum metadata. We therefore
never apply a guessed geoid conversion. Instead, this module estimates only small, high-confidence
local offsets against the already-normalized global surface, and smooths those offsets between
neighbouring regional tiles. Large or ambiguous differences are left untouched.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path

import numpy as np

VERSION = 1
GLOBAL_ZOOM = 13
MIN_SAMPLES = 256
MAX_ABS_OFFSET_M = 3.0
MIN_APPLY_OFFSET_M = 0.15
MAX_RESIDUAL_M = 20.0
MAX_SLOPE = 0.35
MAX_MAD_M = 2.5


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _global_reference(cache: Path, zoom: int, x: int, y: int, class_map):
    """Return a trusted global z13 reference tile and its source fingerprint, or None."""
    import mapterhorn_dem

    shift = zoom - GLOBAL_ZOOM
    gx, gy = x >> shift, y >> shift
    z12x, z12y = gx >> 1, gy >> 1
    source_class = class_map.tile_class(12, z12x, z12y)
    if source_class not in ("glo30_dsm", "confirmed_dtm"):
        return None

    raw, miss, coarse, fine = mapterhorn_dem._paths(cache, z12x, z12y)
    if not raw.is_file() or miss.is_file():
        return None
    if source_class == "glo30_dsm":
        # Compare against the filtered ground surface, never the unfiltered DSM.
        if not raw.with_suffix(".ground.json").is_file():
            return None

    reference = cache / "terrain" / "13" / str(gx) / f"{gy}.png"
    if not reference.is_file():
        return None
    from PIL import Image
    with Image.open(reference) as image:
        image.load()
        if image.size != (256, 256):
            return None
        rgb = np.asarray(image.convert("RGB"), dtype=np.float32)
    heights = rgb[..., 0] * 256.0 + rgb[..., 1] + rgb[..., 2] / 256.0 - 32768.0

    # A regional z>13 tile occupies one sub-quadrant of its z13 global ancestor.
    if shift:
        side = 256 >> shift
        if side < 1:
            return None
        sx, sy = x - (gx << shift), y - (gy << shift)
        crop = heights[sy * side:(sy + 1) * side, sx * side:(sx + 1) * side]
        if crop.size == 0:
            return None
        with Image.fromarray(crop.astype(np.float32), mode="F") as image:
            heights = np.asarray(image.resize((256, 256), Image.Resampling.BILINEAR), dtype=np.float32)
    return heights, _sha(reference), source_class


def _estimate(regional: np.ndarray, reference: np.ndarray):
    """Estimate global-minus-regional bias on stable, low-slope overlap samples."""
    # Compare both surfaces on a common 256x256 lattice.
    coarse = regional.reshape(256, 2, 256, 2).mean(axis=(1, 3))
    rg_y, rg_x = np.gradient(coarse)
    ref_y, ref_x = np.gradient(reference)
    rg_slope = np.hypot(rg_x, rg_y)
    ref_slope = np.hypot(ref_x, ref_y)
    residual = reference - coarse
    valid = (np.isfinite(residual) & (rg_slope <= MAX_SLOPE) & (ref_slope <= MAX_SLOPE)
             & (np.abs(residual) <= MAX_RESIDUAL_M))
    values = residual[valid]
    if values.size < MIN_SAMPLES:
        return None
    offset = float(np.median(values))
    mad = float(np.median(np.abs(values - offset)))
    if mad > MAX_MAD_M or abs(offset) > MAX_ABS_OFFSET_M:
        return None
    return {"offset_m": round(offset, 4), "mad_m": round(mad, 4), "samples": int(values.size)}


def _offset_field(offsets: dict, zoom: int, x: int, y: int, fallback: float):
    """Bilinearly interpolate tile-centre offsets so adjacent calibrated tiles meet continuously."""
    def value(tx, ty):
        item = offsets.get((zoom, tx, ty))
        return float(item["offset_m"]) if item is not None else fallback

    rows = np.arange(512, dtype=np.float32)
    cols = np.arange(512, dtype=np.float32)
    # Tile centres sit at local coordinate 0.5. Interpolate independently on each side.
    wx = np.where(cols < 256, (cols + 0.5) / 512.0, (cols - 255.5) / 512.0)
    wy = np.where(rows < 256, (rows + 0.5) / 512.0, (rows - 255.5) / 512.0)
    left = np.where(cols < 256, value(x - 1, y), value(x, y))
    right = np.where(cols < 256, value(x, y), value(x + 1, y))
    top_left = value(x - 1, y - 1)
    top = value(x, y - 1)
    top_right = value(x + 1, y - 1)
    bottom_left = value(x - 1, y + 1)
    bottom = value(x, y + 1)
    bottom_right = value(x + 1, y + 1)

    # Interpolate horizontal offset at the upper and lower tile-centre rows.
    upper = np.empty(512, dtype=np.float32)
    lower = np.empty(512, dtype=np.float32)
    for col in range(512):
        if col < 256:
            upper[col] = top_left + wx[col] * (top - top_left)
            lower[col] = bottom_left + wx[col] * (bottom - bottom_left)
        else:
            upper[col] = top + wx[col] * (top_right - top)
            lower[col] = bottom + wx[col] * (bottom_right - bottom)
    field = np.empty((512, 512), dtype=np.float32)
    for row in range(512):
        if row < 256:
            field[row] = upper + wy[row] * (np.where(cols < 256, left, right) - upper)
        else:
            field[row] = lower + wy[row] * (np.where(cols < 256, left, right) - lower)
    return field


def _atomic_json(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + f".{os.getpid()}.part")
    temporary.write_text(json.dumps(value, sort_keys=True, separators=(",", ":")), encoding="utf-8")
    os.replace(temporary, path)


def apply(index: dict, cache, emit=print):
    """Estimate and apply small vertical offsets to cached regional tiles; return counts."""
    import mapterhorn_class
    import mapterhorn_coverage as coverage
    import mapterhorn_regional as regional
    import mapterhorn_dem

    cache = Path(cache)
    class_map = mapterhorn_class.load(cache)
    catalog = coverage.load_catalog(cache)
    candidates = {}
    raw_tiles = {}
    references = {}

    for zoom in range(regional.SOURCE_MIN_ZOOM, regional.SOURCE_MAX_ZOOM + 1):
        keys = regional._tile_keys(index, zoom, catalog, regional.MAX_SOURCE_TILES[zoom])
        if len(keys) > regional.MAX_SOURCE_TILES[zoom]:
            continue
        for x, y in sorted(keys):
            raw, miss, outputs, provenance = regional._paths(cache, zoom, x, y)
            if not raw.is_file() or miss.is_file():
                continue
            try:
                payload = raw.read_bytes()
                from PIL import Image
                with Image.open(raw) as image:
                    image.load()
                    if image.size != (512, 512):
                        continue
                    rgb = np.asarray(image.convert("RGB"), dtype=np.float32)
                regional_heights = (rgb[..., 0] * 256.0 + rgb[..., 1]
                                    + rgb[..., 2] / 256.0 - 32768.0)
                reference = _global_reference(cache, zoom, x, y, class_map)
                if reference is None:
                    continue
                reference_heights, reference_sha, source_class = reference
                estimate = _estimate(regional_heights, reference_heights)
                if estimate is None or abs(estimate["offset_m"]) < MIN_APPLY_OFFSET_M:
                    continue
                key = (zoom, x, y)
                estimate.update({"raw_sha256": hashlib.sha256(payload).hexdigest(),
                                 "reference_sha256": reference_sha, "global_class": source_class})
                candidates[key] = estimate
                raw_tiles[key] = regional_heights
                references[key] = (raw, outputs, provenance)
            except (OSError, ValueError):
                continue

    adjusted = skipped = 0
    for key, estimate in sorted(candidates.items()):
        zoom, x, y = key
        raw, outputs, provenance = references[key]
        neighbourhood = []
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                item = candidates.get((zoom, x + dx, y + dy))
                neighbourhood.append(item["offset_m"] if item else estimate["offset_m"])
        marker = raw.with_suffix(".vertical.json")
        expected = {"version": VERSION, "estimate": estimate, "neighbour_offsets": neighbourhood}
        try:
            if json.loads(marker.read_text(encoding="utf-8")) == expected and all(p.is_file() for p in outputs):
                continue
        except (OSError, ValueError):
            pass

        regional_heights = raw_tiles[key]
        field = _offset_field(candidates, zoom, x, y, estimate["offset_m"])
        corrected = regional_heights + field
        rgb = mapterhorn_dem._terrarium_rgb(corrected)
        from PIL import Image
        for dx in (0, 1):
            for dy in (0, 1):
                crop = rgb[dy * 256:(dy + 1) * 256, dx * 256:(dx + 1) * 256]
                target = outputs[dx * 2 + dy]
                mapterhorn_dem._atomic_png(Image.fromarray(crop, mode="RGB"), target)
        _atomic_json(marker, expected)
        adjusted += 1

    return adjusted, skipped
