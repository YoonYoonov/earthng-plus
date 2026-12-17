#!/usr/bin/env python3
"""Build source-only ESA WorldCover class summaries for explicit EarthNG game tiles.

This is evidence preparation only: it does not infer habitats, communities or species.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
from typing import Any

import numpy as np
import rasterio
from affine import Affine
from rasterio.enums import Resampling
from rasterio.warp import reproject

WORLD_COVER = {
    10: "tree_cover", 20: "shrubland", 30: "grassland",
    40: "cropland", 50: "built_up", 60: "bare_or_sparse_vegetation",
    70: "snow_and_ice", 80: "permanent_water", 90: "herbaceous_wetland",
    95: "mangroves", 100: "moss_and_lichen",
}
EPSG_UTM = re.compile(r"^EPSG:(326|327)([0-9]{2})$")


def _number(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{label} must be a finite JSON number")
    return float(value)


def _integer(value: Any, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{label} must be an integer")
    return value


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class WorldCoverTileAggregator:
    """Aggregate the pinned WorldCover class codes on the native 500 m tile grid."""

    def __init__(self, region_manifest: Path, rasters: list[Path], sample_resolution_m: int = 10):
        try:
            manifest = json.loads(region_manifest.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"cannot read region manifest: {exc}") from exc
        if not isinstance(manifest, dict):
            raise ValueError("region manifest must be a JSON object")
        self.region_id = manifest.get("id")
        if not isinstance(self.region_id, str) or not self.region_id.strip():
            raise ValueError("region manifest id must be a non-empty string")
        tile_size = _number(manifest.get("tileSize"), "tileSize")
        if tile_size != 500:
            raise ValueError("native EarthNG tileSize must be exactly 500 m")
        frame = manifest.get("frame")
        if not isinstance(frame, dict):
            raise ValueError("WorldCover aggregation requires a schema-v2 projected frame; legacy affine is not sufficient")
        crs = frame.get("crs")
        match = EPSG_UTM.fullmatch(crs) if isinstance(crs, str) else None
        if not match or not 1 <= int(match.group(2)) <= 60:
            raise ValueError("region frame must use a supported northern/southern UTM EPSG code")
        origin = frame.get("origin")
        if not isinstance(origin, list) or len(origin) != 2:
            raise ValueError("region frame origin must contain two numbers")
        self.crs = crs
        self.origin = (_number(origin[0], "frame.origin[0]"),
                       _number(origin[1], "frame.origin[1]"))
        self.tile_size = int(tile_size)
        self.sample_resolution = _integer(sample_resolution_m, "sample_resolution_m")
        if self.sample_resolution != 10 or self.tile_size % self.sample_resolution:
            raise ValueError("WorldCover v200 summaries use the nominal 10 m grid; no resampling scale override")
        if not rasters:
            raise ValueError("at least one local WorldCover GeoTIFF is required")
        self.rasters = sorted({Path(p).resolve() for p in rasters},
                              key=lambda path: (path.name.casefold(), path.name))
        names = [path.name.casefold() for path in self.rasters]
        if len(names) != len(set(names)):
            raise ValueError("WorldCover source filenames must be unique for deterministic mosaic ordering")
        self.sources = []
        self._datasets = []
        try:
            for path in self.rasters:
                digest = _sha256(path)
                ds = rasterio.open(path)
                if not ds.crs or ds.count != 1 or ds.dtypes[0] != "uint8":
                    ds.close()
                    raise ValueError(f"{path.name}: expected a georeferenced single-band uint8 WorldCover raster")
                if ds.width <= 0 or ds.height <= 0:
                    ds.close()
                    raise ValueError(f"{path.name}: empty raster")
                if ds.nodata is not None and not math.isfinite(float(ds.nodata)):
                    ds.close()
                    raise ValueError(f"{path.name}: NoData metadata must be finite or absent")
                bounds = [_number(float(v), f"{path.name}: bounds") for v in ds.bounds]
                pixel_size = [_number(float(v), f"{path.name}: pixel size") for v in ds.res]
                if any(value <= 0 for value in pixel_size):
                    ds.close()
                    raise ValueError(f"{path.name}: pixel dimensions must be positive")
                self._datasets.append(ds)
                self.sources.append({
                    "file": path.name, "sha256": digest, "crs": str(ds.crs),
                    "bounds": bounds,
                    "pixelSize": pixel_size,
                    "width": ds.width, "height": ds.height,
                    "nodata": ds.nodata, "dtype": ds.dtypes[0],
                })
        except Exception:
            self.close()
            raise

    def close(self):
        for ds in self._datasets:
            ds.close()
        self._datasets = []

    def tile_summary(self, i: int, j: int) -> dict[str, Any]:
        i, j = _integer(i, "tile i"), _integer(j, "tile j")
        width = self.tile_size // self.sample_resolution
        total = width * width
        x0, y0 = i * self.tile_size, j * self.tile_size
        x1, y1 = x0 + self.tile_size, y0 + self.tile_size
        # The target grid is exactly the country's native UTM frame and origin.
        transform = Affine(
            self.sample_resolution, 0, x0 + self.origin[0],
            0, -self.sample_resolution, y1 + self.origin[1],
        )
        chosen = np.zeros((width, width), dtype=np.uint8)
        owner = np.full((width, width), -1, dtype=np.int16)
        unrecognized = np.zeros((width, width), dtype=bool)

        for source_index, ds in enumerate(self._datasets):
            candidate = np.zeros((width, width), dtype=np.uint8)
            reproject(
                source=rasterio.band(ds, 1), destination=candidate,
                src_transform=ds.transform, src_crs=ds.crs,
                src_nodata=ds.nodata if ds.nodata is not None else 0,
                dst_transform=transform, dst_crs=self.crs, dst_nodata=0,
                resampling=Resampling.nearest, num_threads=1, warp_mem_limit=16,
            )
            nonzero = candidate != 0
            known = np.isin(candidate, tuple(WORLD_COVER))
            unrecognized |= nonzero & ~known & (chosen == 0)
            take = known & (chosen == 0)
            chosen[take] = candidate[take]
            owner[take] = source_index

        counts = {str(code): int(np.count_nonzero(chosen == code)) for code in WORLD_COVER}
        valid = int(np.count_nonzero(chosen))
        class_fractions = {
            str(code): {
                "name": name,
                "fractionOfTile": counts[str(code)] / total,
                "fractionOfValid": counts[str(code)] / valid if valid else 0.0,
            }
            for code, name in WORLD_COVER.items()
        }
        source_contributions = []
        for source_index, source in enumerate(self.sources):
            pixels = int(np.count_nonzero(owner == source_index))
            if pixels:
                source_contributions.append({
                    "sha256": source["sha256"], "file": source["file"],
                    "assignedPixels": pixels, "fractionOfTile": pixels / total,
                })
        unrecognized &= chosen == 0
        missing = total - valid
        return {
            "tile": {"i": i, "j": j, "tileSizeM": self.tile_size},
            "sampleGrid": {"resolutionM": self.sample_resolution, "width": width, "height": width,
                           "pixelCount": total, "method": "nearest-neighbour on region UTM grid"},
            "validPixelCount": valid,
            "validCoverage": valid / total,
            "uncoveredOrNoDataCoverage": missing / total,
            "unrecognizedNonzeroPixelCount": int(np.count_nonzero(unrecognized)),
            "classPixelCounts": counts,
            "classes": class_fractions,
            "sourceContributions": source_contributions,
        }

    def build(self, tiles: list[tuple[int, int]]) -> dict[str, Any]:
        seen = set()
        summaries = []
        for i, j in tiles:
            key = (_integer(i, "tile i"), _integer(j, "tile j"))
            if key in seen:
                raise ValueError(f"duplicate tile index {key}")
            seen.add(key)
            summaries.append(self.tile_summary(*key))
        summaries.sort(key=lambda item: (item["tile"]["i"], item["tile"]["j"]))
        return {
            "schemaVersion": 1,
            "provider": {"id": "esa-worldcover-tile-summary", "version": "1.0.0"},
            "region": {"id": self.region_id, "crs": self.crs, "origin": list(self.origin),
                       "tileSizeM": self.tile_size},
            "source": {
                "id": "esa-worldcover-2021-v200", "release": "2021 v200",
                "nativeResolutionM": 10, "license": "CC-BY-4.0",
                "url": "https://esa-worldcover.org/en/data-access",
                "attribution": "© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium",
                "resampling": "nearest-neighbour", "mosaicPolicy": "first valid class in ascending case-folded filename order; filenames must be unique",
                "files": self.sources,
            },
            "semantics": {
                "classFractions": "fractions of sampled 10 m pixels, not ecological community probabilities",
                "validCoverage": "recognized WorldCover class pixels divided by all target pixels",
                "uncoveredOrNoDataCoverage": "target pixels without a recognized WorldCover class",
                "communityLabels": "not assigned",
            },
            "tiles": summaries,
        }


def _parse_tile(value: str) -> tuple[int, int]:
    parts = value.split(",")
    if len(parts) != 2 or any(not re.fullmatch(r"-?(0|[1-9][0-9]*)", p) for p in parts):
        raise ValueError(f"invalid --tile {value!r}; expected canonical I,J integers")
    return int(parts[0]), int(parts[1])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("region_manifest", type=Path)
    parser.add_argument("--worldcover", action="append", required=True, type=Path,
                        help="local ESA WorldCover v200 single-band uint8 GeoTIFF; repeat for a mosaic")
    parser.add_argument("--tile", action="append", required=True, metavar="I,J",
                        help="known game tile indices; repeat for each tile")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    aggregator = None
    try:
        tiles = [_parse_tile(value) for value in args.tile]
        aggregator = WorldCoverTileAggregator(args.region_manifest, args.worldcover)
        result = aggregator.build(tiles)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        temporary = args.output.with_name(args.output.name + ".tmp")
        temporary.write_text(json.dumps(result, ensure_ascii=False, sort_keys=True,
                                        separators=(",", ":"), allow_nan=False) + "\n",
                             encoding="utf-8", newline="\n")
        temporary.replace(args.output)
        print(json.dumps({"region": result["region"]["id"], "tileCount": len(result["tiles"]),
                          "sourceCount": len(result["source"]["files"]), "output": str(args.output)},
                         sort_keys=True))
        return 0
    except (OSError, ValueError, TypeError, rasterio.errors.RasterioError) as exc:
        parser.error(str(exc))
    finally:
        if aggregator is not None:
            aggregator.close()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
