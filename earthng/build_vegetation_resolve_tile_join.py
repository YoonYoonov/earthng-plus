#!/usr/bin/env python3
"""Join explicit EarthNG game tiles to every intersecting RESOLVE ecoregion.

The join is performed in the region's projected UTM CRS using polygon
intersection area. It never assigns an ECO_ID from a tile centroid.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import pyproj
from shapely.geometry import mapping, shape
from shapely.ops import transform
from shapely.strtree import STRtree

from build_ecoregion_geometry import iter_feature_collection

_EPSG_UTM = __import__("re").compile(r"^EPSG:(326|327)([0-9]{2})$")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _integer(value: Any, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{label} must be an integer")
    return value


def _eco_id(value: Any, feature_index: int) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"RESOLVE feature {feature_index}: ECO_ID must be numeric")
    if isinstance(value, float) and (not math.isfinite(value) or not value.is_integer()):
        raise ValueError(f"RESOLVE feature {feature_index}: ECO_ID must be a finite integer")
    result = int(value)
    if not 0 <= result <= 65535:
        raise ValueError(f"RESOLVE feature {feature_index}: ECO_ID outside uint16 range")
    return result


def _crosses_antimeridian(geometry) -> bool:
    polygons = list(geometry.geoms) if geometry.geom_type == "MultiPolygon" else [geometry]
    for polygon in polygons:
        for ring in [polygon.exterior, *polygon.interiors]:
            coords = list(ring.coords)
            if any(abs(coords[i][0] - coords[i - 1][0]) > 180.0
                   for i in range(1, len(coords))):
                return True
    return False


def load_tiles(path: Path, region_id: str, crs: str, origin: list, tile_size: int):
    try:
        collection = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read tile footprint GeoJSON: {exc}") from exc
    if not isinstance(collection, dict) or collection.get("type") != "FeatureCollection":
        raise ValueError("tile footprint input must be a GeoJSON FeatureCollection")
    project = pyproj.Transformer.from_crs("EPSG:4326", crs, always_xy=True).transform
    rows, seen = [], set()
    for index, feature in enumerate(collection.get("features", [])):
        if not isinstance(feature, dict) or feature.get("type") != "Feature":
            raise ValueError(f"tile footprint {index} is not a Feature")
        props = feature.get("properties")
        if not isinstance(props, dict):
            raise ValueError(f"tile footprint {index} has no properties")
        if props.get("regionId") != region_id or props.get("tileSizeM") != tile_size:
            raise ValueError(f"tile footprint {index} does not match region/tile size")
        if props.get("frame") != crs:
            raise ValueError(f"tile footprint {index} frame does not match region CRS")
        if props.get("origin") != origin:
            raise ValueError(f"tile footprint {index} origin does not match region frame")
        i, j = _integer(props.get("tileI"), "tileI"), _integer(props.get("tileJ"), "tileJ")
        key = (i, j)
        if key in seen:
            raise ValueError(f"duplicate tile footprint {key}")
        seen.add(key)
        geometry_data = feature.get("geometry")
        if not isinstance(geometry_data, dict):
            raise ValueError(f"tile footprint {index} has no geometry")
        geom = transform(project, shape(geometry_data))
        if geom.is_empty or not geom.is_valid or geom.area <= 0:
            raise ValueError(f"tile footprint {index} is empty or invalid after UTM projection")
        rows.append({"i": i, "j": j, "geometry": geom, "areaM2": float(geom.area)})
    if not rows:
        raise ValueError("tile footprint collection is empty")
    rows.sort(key=lambda row: (row["i"], row["j"]))
    return rows


def build_join(region_manifest: Path, tile_geojson: Path, resolve_geojson: Path) -> dict:
    try:
        manifest = json.loads(region_manifest.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read region manifest: {exc}") from exc
    if not isinstance(manifest, dict):
        raise ValueError("region manifest must be an object")
    region_id = manifest.get("id")
    if not isinstance(region_id, str) or not region_id.strip():
        raise ValueError("region manifest id must be a non-empty string")
    tile_size = manifest.get("tileSize")
    if isinstance(tile_size, bool) or tile_size != 500:
        raise ValueError("native EarthNG tileSize must be exactly 500 m")
    frame = manifest.get("frame")
    crs = frame.get("crs") if isinstance(frame, dict) else None
    match = _EPSG_UTM.fullmatch(crs) if isinstance(crs, str) else None
    if not match or not 1 <= int(match.group(2)) <= 60:
        raise ValueError("region manifest must provide a supported projected UTM frame")
    origin = frame.get("origin")
    if not isinstance(origin, list) or len(origin) != 2 or any(
        isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)
        for v in origin
    ):
        raise ValueError("region frame origin must contain two finite numbers")

    tile_digest = _sha256(tile_geojson)
    resolve_digest = _sha256(resolve_geojson)
    tiles = load_tiles(tile_geojson, region_id, crs, origin, tile_size)
    tile_geometries = [row["geometry"] for row in tiles]
    tree = STRtree(tile_geometries)
    identity = {id(geom): index for index, geom in enumerate(tile_geometries)}
    project = pyproj.Transformer.from_crs("EPSG:4326", crs, always_xy=True).transform
    joined = [[] for _ in tiles]
    stats = {
        "sourceFeatureCount": 0, "sentinelFeaturesExcluded": 0,
        "invalidGeometriesSkipped": 0, "antimeridianGeometriesSkipped": 0,
        "featuresWithTileIntersections": 0, "intersectionCount": 0,
        "zeroAreaTouches": 0,
    }

    with resolve_geojson.open("rb") as stream:
        for feature_index, feature in enumerate(iter_feature_collection(stream)):
            stats["sourceFeatureCount"] += 1
            properties = feature.get("properties")
            if not isinstance(properties, dict):
                raise ValueError(f"RESOLVE feature {feature_index}: properties must be an object")
            eco_id = _eco_id(properties.get("ECO_ID"), feature_index)
            if eco_id == 0:
                stats["sentinelFeaturesExcluded"] += 1
                continue
            geometry_data = feature.get("geometry")
            if not isinstance(geometry_data, dict):
                stats["invalidGeometriesSkipped"] += 1
                continue
            try:
                source_geom = shape(geometry_data)
                if source_geom.is_empty or not source_geom.is_valid:
                    stats["invalidGeometriesSkipped"] += 1
                    continue
                if source_geom.geom_type not in ("Polygon", "MultiPolygon"):
                    stats["invalidGeometriesSkipped"] += 1
                    continue
                if _crosses_antimeridian(source_geom):
                    stats["antimeridianGeometriesSkipped"] += 1
                    continue
                projected = transform(project, source_geom)
                if projected.is_empty or not projected.is_valid:
                    stats["invalidGeometriesSkipped"] += 1
                    continue
            except Exception:
                stats["invalidGeometriesSkipped"] += 1
                continue

            candidates = tree.query(projected)
            feature_hits = 0
            for candidate in candidates:
                # Shapely 1.x returns geometry objects; Shapely 2.x returns indices.
                if isinstance(candidate, int) or getattr(candidate, "dtype", None) is not None:
                    tile_index = int(candidate)
                else:
                    tile_index = identity.get(id(candidate))
                    if tile_index is None:
                        # Defensive compatibility for geometry wrappers returned by STRtree.
                        tile_index = next((k for k, item in enumerate(tile_geometries)
                                           if item.equals(candidate)), None)
                if tile_index is None:
                    raise RuntimeError("STRtree returned a tile geometry that cannot be mapped")
                tile = tiles[tile_index]
                intersection = projected.intersection(tile["geometry"])
                area = float(intersection.area)
                if area <= 0:
                    stats["zeroAreaTouches"] += 1
                    continue
                joined[tile_index].append({
                    "featureIndex": feature_index,
                    "ecoId": eco_id,
                    "ecoName": properties.get("ECO_NAME"),
                    "biomeName": properties.get("BIOME_NAME"),
                    "realm": properties.get("REALM"),
                    "intersectionAreaM2": area,
                    "fractionOfTile": area / tile["areaM2"],
                    "intersectionGeometry": mapping(intersection),
                    "intersectionCrs": crs,
                })
                feature_hits += 1
                stats["intersectionCount"] += 1
            if feature_hits:
                stats["featuresWithTileIntersections"] += 1

    if _sha256(tile_geojson) != tile_digest or _sha256(resolve_geojson) != resolve_digest:
        raise ValueError("a spatial-join source changed while the join was being built")

    output_tiles = []
    for tile, intersections in zip(tiles, joined):
        intersections.sort(key=lambda item: (item["featureIndex"], item["ecoId"]))
        summed = sum(item["fractionOfTile"] for item in intersections)
        output_tiles.append({
            "tile": {"i": tile["i"], "j": tile["j"], "tileSizeM": tile_size},
            "tileAreaM2": tile["areaM2"],
            "intersections": intersections,
            "summedEcoregionFraction": summed,
            "semantics": "sum of individual polygon intersections; may exceed 1 where source ecoregions overlap",
        })

    return {
        "schemaVersion": 1,
        "provider": {"id": "earthng-resolve-tile-intersection-join", "version": "1.0.0"},
        "region": {"id": region_id, "crs": crs, "origin": origin, "tileSizeM": tile_size},
        "sources": {
            "tileFootprints": {"file": tile_geojson.name, "sha256": tile_digest},
            "resolveGeoJSON": {"file": resolve_geojson.name, "sha256": resolve_digest,
                               "id": "resolve-ecoregions-2017", "crs": "EPSG:4326"},
        },
        "method": {
            "operation": "project both datasets to region UTM and calculate exact polygon intersections",
            "assignment": "all positive-area intersections; no centroid assignment or nearest-region fallback",
            "areaUnits": "square metres",
            "intersectionGeometry": "per-feature intersection polygons serialized in region UTM CRS",
            "fractionDenominator": "projected tile polygon area",
            "geometryPolicy": "invalid, non-polygon and antimeridian-crossing RESOLVE geometries are skipped; no repair or simplification",
        },
        "stats": stats,
        "tiles": output_tiles,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("region_manifest", type=Path)
    parser.add_argument("--tiles", required=True, type=Path, help="GeoJSON exported by vegetation_tile_grid.py")
    parser.add_argument("--resolve", required=True, type=Path, help="RESOLVE terrestrial ecoregion GeoJSON")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        result = build_join(args.region_manifest, args.tiles, args.resolve)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        temporary = args.output.with_name(args.output.name + ".tmp")
        temporary.write_text(json.dumps(result, ensure_ascii=False, sort_keys=True,
                                        separators=(",", ":"), allow_nan=False) + "\n",
                             encoding="utf-8", newline="\n")
        temporary.replace(args.output)
        print(json.dumps({"region": result["region"]["id"], "tileCount": len(result["tiles"]),
                          "intersectionCount": result["stats"]["intersectionCount"],
                          "output": str(args.output)}, sort_keys=True))
        return 0
    except (OSError, ValueError, TypeError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
