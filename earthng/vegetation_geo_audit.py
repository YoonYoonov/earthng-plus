#!/usr/bin/env python3
"""Sample EarthNG's EKG1 climate blocks with biome.lua's dither/regional rules.

This is an offline audit utility, not a game runtime module. It reads the generated
<col>_<row>.bin files and reproduces biome.lua's point sampling and climate flags.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import struct
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parents[1]
GROUPS = (
    "rainforest", "rainforest", "savanna", "desert", "desert", "steppe", "steppe",
    "mediterranean", "mediterranean", "mediterranean",
    "temperate", "temperate", "temperate", "temperate", "temperate", "temperate",
    "temperate", "temperate", "boreal", "boreal", "temperate", "temperate",
    "boreal", "boreal", "temperate", "temperate", "boreal", "boreal", "tundra", "ice",
)
SYMBOLS = (
    "Af", "Am", "Aw", "BWh", "BWk", "BSh", "BSk", "Csa", "Csb", "Csc",
    "Cwa", "Cwb", "Cwc", "Cfa", "Cfb", "Cfc", "Dsa", "Dsb", "Dsc", "Dsd",
    "Dwa", "Dwb", "Dwc", "Dwd", "Dfa", "Dfb", "Dfc", "Dfd", "ET", "EF",
)
HMOD = 2147483647
JITTER = 0.016
JITTER_SIZE = 0.04
RINGS = (0.04, 0.1, 0.2, 0.35, 0.5)


@dataclass(frozen=True)
class ClimateBlock:
    width: int
    height: int
    data: bytes


class EKG1Grid:
    """Reader for build_climate.py's EKG1 block format."""

    def __init__(self, directory: str | Path):
        self.directory = Path(directory)
        self._blocks: dict[tuple[int, int], ClimateBlock | None] = {}

    def block(self, col: int, row: int) -> ClimateBlock | None:
        key = (col, row)
        if key in self._blocks:
            return self._blocks[key]
        path = self.directory / f"{col}_{row}.bin"
        try:
            raw = path.read_bytes()
        except OSError:
            self._blocks[key] = None
            return None
        if len(raw) < 8 or raw[:4] != b"EKG1":
            self._blocks[key] = None
            return None
        width, height = struct.unpack_from("<HH", raw, 4)
        if width <= 0 or height <= 0 or len(raw) != 8 + width * height:
            self._blocks[key] = None
            return None
        block = ClimateBlock(width, height, raw[8:])
        self._blocks[key] = block
        return block

    def class_at(self, lon: float, lat: float) -> int:
        lon = (lon + 180.0) % 360.0 - 180.0
        lat = max(-89.9999, min(89.9999, lat))
        col, row = math.floor((lon + 180.0) / 10.0), math.floor((lat + 90.0) / 10.0)
        block = self.block(col, row)
        if block is None:
            return 0
        x = min(block.width - 1, math.floor((lon + 180.0 - col * 10.0) / 10.0 * block.width))
        y = min(block.height - 1, math.floor((lat + 90.0 - row * 10.0) / 10.0 * block.height))
        return block.data[y * block.width + x]


def _hash(a: int, b: int, seed: int) -> float:
    h = (seed * 1000003 + a) % HMOD
    h = (h * 1000003 + b) % HMOD
    h = (h * 48271 + 11) % HMOD
    return ((h * 48271 + 7) % HMOD) % 1000 / 1000.0


def _noise(lon: float, lat: float, size: float, seed: int) -> float:
    fx, fy = lon / size, lat / size
    gx, gy = math.floor(fx), math.floor(fy)
    tx, ty = fx - gx, fy - gy
    tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
    h00, h10 = _hash(gx, gy, seed), _hash(gx + 1, gy, seed)
    h01, h11 = _hash(gx, gy + 1, seed), _hash(gx + 1, gy + 1, seed)
    a = h00 + (h10 - h00) * tx
    b = h01 + (h11 - h01) * tx
    return a + (b - a) * ty


def dithered_class(grid: EKG1Grid, lon: float, lat: float) -> int:
    dx = (_noise(lon, lat, JITTER_SIZE, 41) - 0.5) * 2 * JITTER
    dy = (_noise(lon, lat, JITTER_SIZE, 43) - 0.5) * 2 * JITTER
    return grid.class_at(lon + dx, lat + dy)


def regional_class(grid: EKG1Grid, lon: float, lat: float, climate_class: int) -> int:
    if climate_class != 0 and ((climate_class not in (29, 30)) or abs(lat) >= 60):
        return climate_class
    counts: dict[int, int] = {}
    best, best_n = climate_class, 0
    polar = abs(lat) >= 60
    for radius in RINGS:
        for k in range(16):
            angle = k * math.pi / 8
            sample_lon = lon + radius * math.cos(angle) / max(0.2, math.cos(math.radians(lat)))
            sample_lat = lat + radius * math.sin(angle)
            value = grid.class_at(sample_lon, sample_lat)
            if value != 0 and (polar or value not in (29, 30)):
                counts[value] = counts.get(value, 0) + 1
                if counts[value] > best_n or (counts[value] == best_n and value < best):
                    best, best_n = value, counts[value]
        if best_n >= 6:
            break
    return best


def classify_point(grid: EKG1Grid, lon: float, lat: float) -> dict:
    dithered = dithered_class(grid, lon, lat)
    raw = dithered if dithered != 0 else grid.class_at(lon, lat)
    regional = regional_class(grid, lon, lat, raw)
    group = GROUPS[regional - 1] if 1 <= regional <= 30 else "temperate"
    abs_lat = abs(lat)
    palms = (
        group in ("rainforest", "savanna")
        or (regional in (4, 6) and abs_lat < 38)
        or (regional == 8 and abs_lat < 44)
        or (regional == 9 and abs_lat < 40)
        or (regional in (11, 14) and abs_lat < 32)
    )
    return {
        "longitude": round(lon, 7),
        "latitude": round(lat, 7),
        "base_class": grid.class_at(lon, lat),
        "dithered_class": dithered,
        "raw_class_after_ocean_fallback": raw,
        "regional_class": regional,
        "regional_symbol": SYMBOLS[regional - 1] if 1 <= regional <= 30 else "N/A",
        "climate_group": group,
        "west": lon < -30,
        "pacific_northwest": -125.0 <= lon <= -116.5 and 42.0 <= lat <= 49.5,
        "australia": 112.0 < lon < 155.0 and -45.0 < lat < -10.0,
        "palms": palms,
        "arid": group in ("desert", "steppe"),
    }


def neighbourhood(grid: EKG1Grid, lon: float, lat: float, radius: int = 2, spacing_km: float = 1.0) -> list[dict]:
    lat_step = spacing_km / 111.32
    lon_step = spacing_km / (111.32 * max(0.2, math.cos(math.radians(lat))))
    rows = []
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            rows.append(classify_point(grid, lon + dx * lon_step, lat + dy * lat_step))
    return rows


TEST_POINTS = (
    ("Sacramento_CA", -121.4944, 38.5816),
    ("Santiago_CL", -70.6483, -33.4569),
    ("Reno_NV", -119.8138, 39.5296),
    ("Las_Vegas_NV", -115.1372, 36.1750),
    ("Seattle_WA", -122.3321, 47.6062),
    ("Vancouver_BC", -123.1193, 49.2497),
    ("Spokane_WA", -117.4291, 47.6597),
    ("Cape_Town_ZA", 18.4232, -33.9258),
    ("Perth_AU", 115.8614, -31.9522),
    ("Riyadh_SA", 46.6753, 24.7136),
    ("Denpasar_ID", 115.2167, -8.6500),
    ("Manaus_BR", -60.0200, -3.1200),
)


def run(grid: EKG1Grid, radius: int = 2, spacing_km: float = 1.0) -> list[dict]:
    output = []
    for name, lon, lat in TEST_POINTS:
        for sample in neighbourhood(grid, lon, lat, radius, spacing_km):
            sample["site"] = name
            sample["offset_km_x"] = round((sample["longitude"] - lon) * 111.32 * math.cos(math.radians(lat)), 3)
            sample["offset_km_y"] = round((sample["latitude"] - lat) * 111.32, 3)
            output.append(sample)
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--climate-dir", required=True, help="directory containing generated <col>_<row>.bin blocks")
    parser.add_argument("--radius", type=int, default=2, help="neighbourhood radius; 2 gives a 5x5 grid")
    parser.add_argument("--spacing-km", type=float, default=1.0)
    parser.add_argument("--format", choices=("json", "csv"), default="csv")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.radius < 0 or args.spacing_km <= 0:
        parser.error("--radius must be >= 0 and --spacing-km must be > 0")
    rows = run(EKG1Grid(args.climate_dir), args.radius, args.spacing_km)
    if args.format == "json":
        rendered = json.dumps(rows, indent=2)
    else:
        import io
        stream = io.StringIO()
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
        rendered = stream.getvalue()
    if args.output:
        args.output.write_text(rendered + ("\n" if not rendered.endswith("\n") else ""), encoding="utf-8")
    else:
        print(rendered, end="" if rendered.endswith("\n") else "\n")
    missing = sum(row["base_class"] == 0 for row in rows)
    print(f"# samples={len(rows)} base_class_zero={missing}", file=__import__("sys").stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
