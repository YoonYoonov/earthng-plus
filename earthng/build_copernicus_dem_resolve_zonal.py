#!/usr/bin/env python3
"""Summarize Copernicus DEM elevation evidence per tile/RESOLVE intersection.

The source is treated as a DSM, not bare-earth terrain. Each tile is warped to
a region-aligned nominal 30 m UTM grid; statistics use pixel centres inside
both the native 500 m tile and the clipped RESOLVE intersection.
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
from rasterio.features import geometry_mask
from rasterio.warp import reproject
from shapely.geometry import box, shape

EPSG_UTM = re.compile(r"^EPSG:(326|327)([0-9]{2})$")
NODATA = np.nan


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def number(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{label} must be a finite number")
    return float(value)


def integer(value: Any, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{label} must be an integer")
    return value


class CopernicusDemZonal:
    def __init__(self, region_path: Path, join_path: Path, dem_paths: list[Path]):
        self.region = self._json(region_path, "region manifest")
        self.join = self._json(join_path, "RESOLVE join")
        self.join_path = join_path
        self.join_digest = sha256(join_path)
        provider = self.join.get("provider")
        if not isinstance(provider, dict) or provider.get("id") != "earthng-resolve-tile-intersection-join":
            raise ValueError("unsupported RESOLVE join provider")
        if self.join.get("schemaVersion") != 1:
            raise ValueError("unsupported RESOLVE join schema")
        frame = self.region.get("frame")
        if not isinstance(frame, dict):
            raise ValueError("DEM zonal summary requires a projected schema-v2 region frame")
        self.region_id, self.crs = self.region.get("id"), frame.get("crs")
        match = EPSG_UTM.fullmatch(self.crs) if isinstance(self.crs, str) else None
        if not match or not 1 <= int(match.group(2)) <= 60:
            raise ValueError("region frame must use a supported UTM EPSG code")
        origin = frame.get("origin")
        if not isinstance(origin, list) or len(origin) != 2:
            raise ValueError("region frame origin must contain two numbers")
        self.origin = (number(origin[0], "frame.origin[0]"), number(origin[1], "frame.origin[1]"))
        if self.region.get("tileSize") != 500:
            raise ValueError("native EarthNG tileSize must be exactly 500 m")
        joined = self.join.get("region")
        if not isinstance(joined, dict):
            raise ValueError("RESOLVE join region metadata missing")
        for key, expected in (("id", self.region_id), ("crs", self.crs),
                              ("origin", list(self.origin)), ("tileSizeM", 500)):
            if joined.get(key) != expected:
                raise ValueError(f"RESOLVE join region {key} mismatch")
        if not dem_paths:
            raise ValueError("at least one local Copernicus DEM GeoTIFF is required")
        self.paths = sorted({Path(p).resolve() for p in dem_paths},
                            key=lambda p: (p.name.casefold(), p.name))
        names = [p.name.casefold() for p in self.paths]
        if len(names) != len(set(names)):
            raise ValueError("DEM source filenames must be unique")
        self.datasets, self.sources = [], []
        try:
            for path in self.paths:
                digest = sha256(path)
                ds = rasterio.open(path)
                if not ds.crs or ds.count != 1 or ds.width <= 0 or ds.height <= 0:
                    ds.close()
                    raise ValueError(f"{path.name}: expected a non-empty georeferenced single-band DEM")
                if not np.issubdtype(np.dtype(ds.dtypes[0]), np.number):
                    ds.close()
                    raise ValueError(f"{path.name}: DEM data must be numeric")
                self.datasets.append(ds)
                self.sources.append({"file": path.name, "sha256": digest, "crs": str(ds.crs),
                                     "bounds": [float(v) for v in ds.bounds],
                                     "pixelSize": [float(v) for v in ds.res],
                                     "width": ds.width, "height": ds.height,
                                     "nodata": ds.nodata, "dtype": ds.dtypes[0]})
        except Exception:
            self.close()
            raise
        self.tiles = self._validate_tiles()

    @staticmethod
    def _json(path: Path, label: str) -> dict:
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"cannot read {label}: {exc}") from exc
        if not isinstance(data, dict):
            raise ValueError(f"{label} must be an object")
        return data

    def close(self):
        for ds in self.datasets:
            ds.close()
        self.datasets = []

    def _validate_tiles(self):
        rows, seen = [], set()
        for row in self.join.get("tiles", []):
            tile = row.get("tile") if isinstance(row, dict) else None
            if not isinstance(tile, dict):
                raise ValueError("malformed RESOLVE tile record")
            i, j = integer(tile.get("i"), "tile i"), integer(tile.get("j"), "tile j")
            if (i, j) in seen:
                raise ValueError(f"duplicate RESOLVE tile {(i, j)}")
            seen.add((i, j))
            if tile.get("tileSizeM") != 500:
                raise ValueError("RESOLVE tile size mismatch")
            hits = row.get("intersections")
            if not isinstance(hits, list):
                raise ValueError("RESOLVE intersections must be a list")
            checked = []
            for hit in hits:
                if not isinstance(hit, dict) or hit.get("intersectionCrs") != self.crs:
                    raise ValueError("intersection geometry CRS mismatch")
                geom_data = hit.get("intersectionGeometry")
                if not isinstance(geom_data, dict):
                    raise ValueError("intersection polygon missing")
                geom = shape(geom_data)
                area = number(hit.get("intersectionAreaM2"), "intersection area")
                if geom.geom_type not in ("Polygon", "MultiPolygon") or geom.is_empty or not geom.is_valid or geom.area <= 0:
                    raise ValueError("intersection polygon is invalid")
                if not math.isclose(geom.area, area, rel_tol=1e-6, abs_tol=0.01):
                    raise ValueError("intersection geometry area mismatch")
                checked.append(hit)
            rows.append({"i": i, "j": j, "intersections": checked})
        if not rows:
            raise ValueError("RESOLVE join contains no tile records")
        return sorted(rows, key=lambda x: (x["i"], x["j"]))

    def _tile_dsm(self, i: int, j: int):
        # A 17x17 grid covers the 500 m tile at nominal 30 m spacing.
        # The explicit tile mask excludes pixel centres in the final 10 m overhang.
        size, width = 30, math.ceil(500 / 30)
        x0, y1 = self.origin[0] + i * 500, self.origin[1] + (j + 1) * 500
        transform = Affine(size, 0, x0, 0, -size, y1)
        values = np.full((width, width), np.nan, dtype=np.float32)
        owner = np.full((width, width), -1, dtype=np.int16)
        for source_index, ds in enumerate(self.datasets):
            candidate = np.full((width, width), np.nan, dtype=np.float32)
            reproject(source=rasterio.band(ds, 1), destination=candidate,
                      src_transform=ds.transform, src_crs=ds.crs, src_nodata=ds.nodata,
                      dst_transform=transform, dst_crs=self.crs, dst_nodata=np.nan,
                      resampling=Resampling.bilinear, num_threads=1, warp_mem_limit=16)
            valid = np.isfinite(candidate) & (owner < 0)
            values[valid] = candidate[valid]
            owner[valid] = source_index
        tile_polygon = box(x0, y1 - 500, x0 + 500, y1)
        inside_tile = geometry_mask([tile_polygon.__geo_interface__], out_shape=values.shape,
                                    transform=transform, all_touched=False, invert=True)
        values[~inside_tile] = np.nan
        owner[~inside_tile] = -1
        return values, owner, transform, inside_tile

    def build(self):
        rows = []
        source_hashes = [item["sha256"] for item in self.sources]
        for tile in self.tiles:
            i, j = tile["i"], tile["j"]
            values, owner, affine, tile_mask = self._tile_dsm(i, j)
            output_hits = []
            for hit in tile["intersections"]:
                geom = hit["intersectionGeometry"]
                mask = geometry_mask([geom], out_shape=values.shape, transform=affine,
                                     all_touched=False, invert=True) & tile_mask
                sampled = int(np.count_nonzero(mask))
                data = values[mask]
                valid_data = data[np.isfinite(data)]
                count = int(valid_data.size)
                if count:
                    stats = {
                        "minimumM": float(np.min(valid_data)),
                        "maximumM": float(np.max(valid_data)),
                        "meanM": float(np.mean(valid_data, dtype=np.float64)),
                        "medianM": float(np.median(valid_data)),
                        "p10M": float(np.percentile(valid_data, 10)),
                        "p90M": float(np.percentile(valid_data, 90)),
                    }
                else:
                    stats = None
                contributions = []
                for source_index, source in enumerate(self.sources):
                    n = int(np.count_nonzero((owner == source_index) & mask))
                    if n:
                        contributions.append({"file": source["file"], "sha256": source["sha256"],
                                              "validSampleCount": n})
                output_hits.append({
                    "featureIndex": hit["featureIndex"], "ecoId": hit["ecoId"],
                    "intersectionAreaM2": hit["intersectionAreaM2"],
                    "sampling": {"nominalResolutionM": 30, "method": "bilinear warp to region UTM grid; pixel-centre inclusion",
                                 "pixelCentreCountInsideIntersection": sampled,
                                 "validElevationSampleCount": count,
                                 "validCoverage": count / sampled if sampled else 0.0,
                                 "statistics": stats, "sourceContributions": contributions},
                })
            rows.append({"tile": {"i": i, "j": j, "tileSizeM": 500}, "intersections": output_hits})
        if _hash_changed(self.paths, source_hashes):
            raise ValueError("a Copernicus DEM source changed during aggregation")
        if sha256(self.join_path) != self.join_digest:
            raise ValueError("RESOLVE join changed during DEM aggregation")
        return {
            "schemaVersion": 1,
            "provider": {"id": "earthng-copernicus-dem-resolve-zonal", "version": "1.0.0"},
            "region": {"id": self.region_id, "crs": self.crs, "origin": list(self.origin), "tileSizeM": 500},
            "source": {"id": "copernicus-dem-glo-30", "product": "GLO-30", "verticalSemantics": "DSM, not bare-earth DTM",
                       "nominalNativeResolutionM": 30, "resampling": "bilinear to region-aligned 30 m grid",
                       "files": self.sources},
            "resolveJoin": {"file": self.join_path.name, "sha256": self.join_digest},
            "semantics": {"elevation": "surface elevation; may include vegetation/buildings/infrastructure",
                          "statistics": "sample statistics over valid 30 m grid pixel centres; not exact area-weighted percentiles",
                          "habitatClassification": "not assigned"},
            "tiles": rows,
        }


def _hash_changed(paths, expected):
    return any(sha256(path) != digest for path, digest in zip(paths, expected))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("region_manifest", type=Path)
    parser.add_argument("--resolve-join", required=True, type=Path)
    parser.add_argument("--dem", required=True, action="append", type=Path,
                        help="local Copernicus DEM GLO-30 GeoTIFF; repeat for deterministic mosaic")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    aggregator = None
    try:
        aggregator = CopernicusDemZonal(args.region_manifest, args.resolve_join, args.dem)
        result = aggregator.build()
        args.output.parent.mkdir(parents=True, exist_ok=True)
        temporary = args.output.with_name(args.output.name + ".tmp")
        temporary.write_text(json.dumps(result, sort_keys=True, ensure_ascii=False,
                                        separators=(",", ":"), allow_nan=False) + "\n",
                             encoding="utf-8", newline="\n")
        temporary.replace(args.output)
        print(json.dumps({"region": result["region"]["id"], "tileCount": len(result["tiles"]),
                          "intersectionCount": sum(len(t["intersections"]) for t in result["tiles"]),
                          "output": str(args.output)}, sort_keys=True))
        return 0
    except (OSError, ValueError, TypeError, rasterio.errors.RasterioError) as exc:
        parser.error(str(exc))
    finally:
        if aggregator is not None:
            aggregator.close()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
