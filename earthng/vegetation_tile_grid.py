#!/usr/bin/env python3
"""Export exact EarthNG game-tile footprints from a country region manifest.

The runtime grid is local projected metres: x=i*tileSize, y=j*tileSize.
Schema-v2 region manifests carry the authoritative EPSG UTM frame and origin.
Legacy manifests without a frame use the same eight-number affine geo transform
as native.lua; that fallback is approximate away from its reference point.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import re
from typing import Any

import pyproj
from shapely.geometry import Polygon, mapping

_EPSG = re.compile(r"^EPSG:(326|327)([0-9]{2})$")


def _number(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{label} must be a finite JSON number")
    return float(value)


def _integer(value: Any, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{label} must be an integer")
    return value


class RegionGrid:
    """The same tile-index-to-geography contract used by e2r/native.lua."""

    def __init__(self, manifest: dict[str, Any]):
        if not isinstance(manifest, dict):
            raise ValueError("region manifest must be a JSON object")
        self.region_id = manifest.get("id")
        if not isinstance(self.region_id, str) or not self.region_id.strip():
            raise ValueError("region manifest id must be a non-empty string")
        self.tile_size = _number(manifest.get("tileSize"), "tileSize")
        if self.tile_size != 500:
            raise ValueError("EarthNG native runtime currently requires tileSize=500")
        frame = manifest.get("frame")
        self.crs = None
        self.origin = None
        if frame is not None:
            if not isinstance(frame, dict):
                raise ValueError("frame must be an object")
            crs = frame.get("crs")
            match = _EPSG.fullmatch(crs) if isinstance(crs, str) else None
            if not match or not 1 <= int(match.group(2)) <= 60:
                raise ValueError("frame.crs must be a supported northern/southern UTM EPSG code")
            origin = frame.get("origin")
            if not isinstance(origin, list) or len(origin) != 2:
                raise ValueError("frame.origin must contain two numbers")
            ox, oy = (_number(origin[0], "frame.origin[0]"),
                      _number(origin[1], "frame.origin[1]"))
            self.crs, self.origin = crs, (ox, oy)
            self._inverse = pyproj.Transformer.from_crs(
                crs, "EPSG:4326", always_xy=True
            )
            self._geo = None
        else:
            geo = manifest.get("geo")
            if not isinstance(geo, list) or len(geo) != 8:
                raise ValueError("legacy region manifest needs an eight-number geo affine")
            self._geo = tuple(_number(v, f"geo[{i}]") for i, v in enumerate(geo))
            determinant = self._geo[4] * self._geo[7] - self._geo[5] * self._geo[6]
            if abs(determinant) < 1e-18:
                raise ValueError("geo affine is singular")
            self._inverse = None
            self.crs = "legacy-affine"
            self.origin = (self._geo[0], self._geo[1])

    @classmethod
    def from_file(cls, path: Path) -> "RegionGrid":
        try:
            manifest = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"cannot read region manifest {path}: {exc}") from exc
        return cls(manifest)

    def geographic(self, x: float, y: float) -> tuple[float, float]:
        x, y = _number(x, "local x"), _number(y, "local y")
        if self._inverse is not None:
            lon, lat = self._inverse.transform(x + self.origin[0], y + self.origin[1])
        else:
            g = self._geo
            dx, dy = x - g[0], y - g[1]
            lon = g[2] + g[4] * dx + g[5] * dy
            lat = g[3] + g[6] * dx + g[7] * dy
        if not (math.isfinite(lon) and math.isfinite(lat)
                and -180.000001 <= lon <= 180.000001
                and -90.000001 <= lat <= 90.000001):
            raise ValueError("tile transform produced coordinates outside WGS84 bounds")
        return float(lon), float(lat)

    def tile_ring(self, i: int, j: int, edge_step_m: float = 25.0) -> list[list[float]]:
        i, j = _integer(i, "tile i"), _integer(j, "tile j")
        step = _number(edge_step_m, "edge_step_m")
        if step <= 0 or step > self.tile_size:
            raise ValueError("edge_step_m must be in (0, tileSize]")
        x0, y0 = i * self.tile_size, j * self.tile_size
        x1, y1 = x0 + self.tile_size, y0 + self.tile_size
        segments = max(1, math.ceil(self.tile_size / step))
        local = []
        for k in range(segments):
            f = k / segments
            local.append((x0 + (x1 - x0) * f, y0))
        for k in range(segments):
            f = k / segments
            local.append((x1, y0 + (y1 - y0) * f))
        for k in range(segments):
            f = k / segments
            local.append((x1 - (x1 - x0) * f, y1))
        for k in range(segments):
            f = k / segments
            local.append((x0, y1 - (y1 - y0) * f))
        ring = [list(self.geographic(x, y)) for x, y in local]
        ring.append(ring[0])
        polygon = Polygon(ring)
        if polygon.is_empty or not polygon.is_valid or polygon.area <= 0:
            raise ValueError(f"tile {i}_{j} produced an invalid WGS84 footprint")
        return ring

    def feature(self, i: int, j: int, edge_step_m: float = 25.0) -> dict[str, Any]:
        ring = self.tile_ring(i, j, edge_step_m)
        return {
            "type": "Feature",
            "properties": {
                "regionId": self.region_id, "tileI": i, "tileJ": j,
                "tileSizeM": self.tile_size, "frame": self.crs,
                "origin": list(self.origin), "edgeStepM": edge_step_m,
            },
            "geometry": {"type": "Polygon", "coordinates": [ring]},
        }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("region_manifest", type=Path)
    parser.add_argument("--tile", action="append", required=True, metavar="I,J",
                        help="game tile indices; repeat for each tile")
    parser.add_argument("--edge-step-m", type=float, default=25.0)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        grid = RegionGrid.from_file(args.region_manifest)
        features = []
        for item in args.tile:
            parts = item.split(",")
            if len(parts) != 2:
                raise ValueError(f"invalid --tile {item!r}; expected I,J")
            if any(not re.fullmatch(r"-?(0|[1-9][0-9]*)", part) for part in parts):
                raise ValueError(f"non-canonical integer in --tile {item!r}")
            features.append(grid.feature(int(parts[0]), int(parts[1]), args.edge_step_m))
        output = {"type": "FeatureCollection", "features": features}
        args.output.parent.mkdir(parents=True, exist_ok=True)
        temporary = args.output.with_name(args.output.name + ".tmp")
        temporary.write_text(json.dumps(output, separators=(",", ":"), allow_nan=False) + "\n",
                             encoding="utf-8", newline="\n")
        temporary.replace(args.output)
        print(json.dumps({"region": grid.region_id, "frame": grid.crs,
                          "tileCount": len(features), "output": str(args.output)},
                         sort_keys=True))
        return 0
    except (OSError, ValueError, TypeError, pyproj.exceptions.ProjError) as exc:
        parser.error(str(exc))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
