#!/usr/bin/env python3
"""Compute WorldCover zonal statistics inside each tile/RESOLVE intersection.

Sampling uses the same region-aligned 10 m UTM grid and deterministic raster
mosaic precedence as build_worldcover_tile_summaries.py. Pixel membership is
defined by pixel-centre inclusion (all_touched=False).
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
from shapely.geometry import shape
from shapely.geometry import shape
from affine import Affine
from rasterio.enums import Resampling
from rasterio.features import geometry_mask
from rasterio.warp import reproject

WORLD_COVER = {
    10: "tree_cover", 20: "shrubland", 30: "grassland",
    40: "cropland", 50: "built_up", 60: "bare_or_sparse_vegetation",
    70: "snow_and_ice", 80: "permanent_water", 90: "herbaceous_wetland",
    95: "mangroves", 100: "moss_and_lichen",
}
EPSG_UTM = re.compile(r"^EPSG:(326|327)([0-9]{2})$")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _number(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{label} must be a finite number")
    return float(value)


def _integer(value: Any, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{label} must be an integer")
    return value


class ResolveWorldCoverZonalAggregator:
    def __init__(self, region_manifest: Path, resolve_join_path: Path,
                 rasters: list[Path], sample_resolution_m: int = 10):
        self.region = self._read_json(region_manifest, "region manifest")
        self.join = self._read_json(resolve_join_path, "RESOLVE tile join")
        if not isinstance(self.join.get("provider"), dict) or self.join["provider"].get("id") != "earthng-resolve-tile-intersection-join":
            raise ValueError("unsupported RESOLVE tile join provider")
        if self.join.get("schemaVersion") != 1:
            raise ValueError("unsupported RESOLVE tile join schema")
        frame = self.region.get("frame")
        if not isinstance(frame, dict):
            raise ValueError("zonal aggregation requires a projected schema-v2 region frame")
        self.region_id = self.region.get("id")
        self.crs = frame.get("crs")
        match = EPSG_UTM.fullmatch(self.crs) if isinstance(self.crs, str) else None
        if not match or not 1 <= int(match.group(2)) <= 60:
            raise ValueError("region frame must use a supported UTM EPSG code")
        origin = frame.get("origin")
        if not isinstance(origin, list) or len(origin) != 2:
            raise ValueError("region frame origin must contain two numbers")
        self.origin = (_number(origin[0], "frame.origin[0]"), _number(origin[1], "frame.origin[1]"))
        if self.region.get("tileSize") != 500:
            raise ValueError("native EarthNG tileSize must be exactly 500 m")
        join_region = self.join.get("region")
        if not isinstance(join_region, dict):
            raise ValueError("RESOLVE join region metadata missing")
        for key, expected in (("id", self.region_id), ("crs", self.crs),
                              ("origin", list(self.origin)), ("tileSizeM", 500)):
            if join_region.get(key) != expected:
                raise ValueError(f"RESOLVE join region {key} mismatch")
        if sample_resolution_m != 10:
            raise ValueError("WorldCover v200 zonal sampling is fixed to 10 m")
        self.resolution = sample_resolution_m
        self.width = 500 // sample_resolution_m
        if not self.rasters:
            raise ValueError("at least one local WorldCover GeoTIFF is required")
        self.rasters = sorted({Path(p).resolve() for p in rasters},
                              key=lambda p: (p.name.casefold(), p.name))
        names = [p.name.casefold() for p in self.rasters]
        if len(names) != len(set(names)):
            raise ValueError("WorldCover source filenames must be unique")
        self.datasets, self.sources = [], []
        try:
            for path in self.rasters:
                digest = _sha256(path)
                ds = rasterio.open(path)
                if not ds.crs or ds.count != 1 or ds.dtypes[0] != "uint8" or ds.width <= 0 or ds.height <= 0:
                    ds.close()
                    raise ValueError(f"{path.name}: expected a non-empty georeferenced single-band uint8 raster")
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
    def _read_json(path: Path, label: str) -> dict:
        try:
            value = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"cannot read {label}: {exc}") from exc
        if not isinstance(value, dict):
            raise ValueError(f"{label} must be an object")
        return value

    def close(self):
        for ds in self.datasets:
            ds.close()
        self.datasets = []

    def _validate_tiles(self):
        rows = self.join.get("tiles")
        if not isinstance(rows, list) or not rows:
            raise ValueError("RESOLVE join must contain explicit tiles")
        result, seen = [], set()
        for tile_index, row in enumerate(rows):
            if not isinstance(row, dict) or not isinstance(row.get("tile"), dict):
                raise ValueError(f"RESOLVE tile {tile_index} is malformed")
            tile = row["tile"]
            i, j = _integer(tile.get("i"), "tile i"), _integer(tile.get("j"), "tile j")
            key = (i, j)
            if key in seen:
                raise ValueError(f"duplicate RESOLVE tile {key}")
            seen.add(key)
            if tile.get("tileSizeM") != 500:
                raise ValueError(f"RESOLVE tile {key} has wrong tile size")
            intersections = row.get("intersections")
            if not isinstance(intersections, list):
                raise ValueError(f"RESOLVE tile {key} intersections must be a list")
            checked = []
            for index, hit in enumerate(intersections):
                if not isinstance(hit, dict) or hit.get("intersectionCrs") != self.crs:
                    raise ValueError(f"RESOLVE tile {key} intersection {index} lacks expected UTM geometry")
                geom = hit.get("intersectionGeometry")
                if not isinstance(geom, dict) or geom.get("type") not in ("Polygon", "MultiPolygon"):
                    raise ValueError(f"RESOLVE tile {key} intersection {index} has no clipped polygon")
                eco_id = _integer(hit.get("ecoId"), "ecoId")
                feature_index = _integer(hit.get("featureIndex"), "featureIndex")
                if not 1 <= eco_id <= 65535 or feature_index < 0:
                    raise ValueError("RESOLVE intersection identity is invalid")
                area = _number(hit.get("intersectionAreaM2"), "intersection area")
                fraction = _number(hit.get("fractionOfTile"), "intersection fraction")
                if area <= 0 or not 0 < fraction <= 1.000001:
                    raise ValueError("RESOLVE intersection area/fraction is invalid")
                try:
                    polygon = shape(geom)
                except Exception as exc:
                    raise ValueError("RESOLVE intersection geometry cannot be decoded") from exc
                if polygon.is_empty or not polygon.is_valid or polygon.area <= 0:
                    raise ValueError("RESOLVE intersection geometry is empty or invalid")
                if not math.isclose(polygon.area, area, rel_tol=1e-6, abs_tol=0.01):
                    raise ValueError("RESOLVE intersection geometry area does not match stored area")
                checked.append(hit)
            result.append({"i": i, "j": j, "intersections": checked})
        return sorted(result, key=lambda x: (x["i"], x["j"]))

    def _tile_grid(self, i: int, j: int):
        x0 = self.origin[0] + i * 500
        y1 = self.origin[1] + (j + 1) * 500
        return Affine(self.resolution, 0, x0, 0, -self.resolution, y1)

    def _mosaic_tile(self, i: int, j: int):
        transform = self._tile_grid(i, j)
        shape = (self.width, self.width)
        chosen = np.zeros(shape, dtype=np.uint8)
        owner = np.full(shape, -1, dtype=np.int16)
        unrecognized = np.zeros(shape, dtype=bool)
        for source_index, ds in enumerate(self.datasets):
            candidate = np.zeros(shape, dtype=np.uint8)
            reproject(source=rasterio.band(ds, 1), destination=candidate,
                      src_transform=ds.transform, src_crs=ds.crs,
                      src_nodata=ds.nodata if ds.nodata is not None else 0,
                      dst_transform=transform, dst_crs=self.crs, dst_nodata=0,
                      resampling=Resampling.nearest, num_threads=1, warp_mem_limit=16)
            nonzero = candidate != 0
            known = np.isin(candidate, tuple(WORLD_COVER))
            unrecognized |= nonzero & ~known & (chosen == 0)
            take = known & (chosen == 0)
            chosen[take] = candidate[take]
            owner[take] = source_index
        unrecognized &= chosen == 0
        return chosen, owner, unrecognized, transform

    def build(self):
        output = []
        source_digests = [source["sha256"] for source in self.sources]
        for tile in self.tiles:
            i, j = tile["i"], tile["j"]
            chosen, owner, unrecognized, grid_transform = self._mosaic_tile(i, j)
            tile_record = {"tile": {"i": i, "j": j, "tileSizeM": 500}, "intersections": []}
            for hit in tile["intersections"]:
                geometry = hit["intersectionGeometry"]
                inside = geometry_mask([geometry], out_shape=chosen.shape, transform=grid_transform,
                                       all_touched=False, invert=True)
                sampled = int(np.count_nonzero(inside))
                values = chosen[inside]
                valid = int(np.count_nonzero(values))
                counts = {str(code): int(np.count_nonzero(values == code)) for code in WORLD_COVER}
                class_rows = {
                    str(code): {
                        "name": name, "pixelCount": counts[str(code)],
                        "fractionOfIntersectionSamples": counts[str(code)] / sampled if sampled else 0.0,
                        "fractionOfValidSamples": counts[str(code)] / valid if valid else 0.0,
                    }
                    for code, name in WORLD_COVER.items()
                }
                contribution = []
                for source_index, source in enumerate(self.sources):
                    pixels = int(np.count_nonzero((owner == source_index) & inside))
                    if pixels:
                        contribution.append({"file": source["file"], "sha256": source["sha256"],
                                             "assignedPixels": pixels})
                output_intersection = {
                    "featureIndex": hit["featureIndex"], "ecoId": hit["ecoId"],
                    "ecoName": hit.get("ecoName"), "biomeName": hit.get("biomeName"),
                    "realm": hit.get("realm"),
                    "intersectionAreaM2": hit["intersectionAreaM2"],
                    "fractionOfTile": hit["fractionOfTile"],
                    "sampling": {"method": "10 m region-aligned UTM grid; pixel-centre inclusion",
                                 "pixelCountInsideGeometry": sampled,
                                 "validRecognizedPixelCount": valid,
                                 "validCoverage": valid / sampled if sampled else 0.0,
                                 "unrecognizedNonzeroPixelCount": int(np.count_nonzero(unrecognized & inside)),
                                 "classes": class_rows, "sourceContributions": contribution},
                }
                tile_record["intersections"].append(output_intersection)
            output.append(tile_record)
        if any(_sha256(ds.name) != digest for ds, digest in zip(self.datasets, source_digests)):
            raise ValueError("a WorldCover source raster changed during zonal aggregation")
        if any(_sha256(ds.name) != digest for ds, digest in zip(self.datasets, source_digests)):
            raise ValueError("a WorldCover source raster changed during zonal aggregation")
        return {
            "schemaVersion": 1,
            "provider": {"id": "earthng-worldcover-resolve-zonal-statistics", "version": "1.0.0"},
            "region": {"id": self.region_id, "crs": self.crs, "origin": list(self.origin), "tileSizeM": 500},
            "source": {"id": "esa-worldcover-2021-v200", "nativeResolutionM": 10,
                       "resampling": "nearest-neighbour", "mosaicPolicy": "first valid class in ascending case-folded filename order",
                       "files": self.sources},
            "resolveJoin": {"file": self.resolve_join_path.name, "sha256": self.resolve_join_sha256,
                            "sourceResolve": self.join.get("sources", {}).get("resolveGeoJSON")},
            "semantics": {
                "spatialUnit": "individual positive-area intersection of a 500 m game tile and one RESOLVE ecoregion feature",
                "pixelMembership": "pixel centre lies inside the projected intersection polygon",
                "fractions": "class fractions are based on sampled pixel centres, not polygon area",
                "communityClassification": "not assigned",
                "confidence": "not assigned",
            },
            "tiles": output,
        }

    def set_join_source(self, path: Path):
        self.resolve_join_path = path
        self.resolve_join_sha256 = _sha256(path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("region_manifest", type=Path)
    parser.add_argument("--resolve-join", required=True, type=Path)
    parser.add_argument("--worldcover", action="append", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    aggregator = None
    try:
        aggregator = ResolveWorldCoverZonalAggregator(args.region_manifest, args.resolve_join, args.worldcover)
        aggregator.set_join_source(args.resolve_join)
        result = aggregator.build()
        if _sha256(args.resolve_join) != result["resolveJoin"]["sha256"]:
            raise ValueError("RESOLVE join changed during zonal aggregation")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        temporary = args.output.with_name(args.output.name + ".tmp")
        temporary.write_text(json.dumps(result, ensure_ascii=False, sort_keys=True,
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
