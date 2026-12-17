#!/usr/bin/env python3
"""Build a deterministic, compact coarse spatial index for RESOLVE polygons.

The index stores feature metadata and tile-to-feature candidate lists only.
Its CLI streams the source FeatureCollection and deliberately does not copy
polygon coordinates, repair topology, or infer vegetation. Exact geometry is
built separately by build_ecoregion_geometry.py.

Usage:
  python earthng/build_ecoregion_index.py source.geojson --output index.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

from shapely.geometry import shape

from ecoregion_geometry_codec import quantized_geometry_bounds


# Match the exact Lua/GEOS boundary and bbox tolerance.
BOUNDARY_EPSILON = 1e-12


def _parse_eco_id(value, feature_index: int) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"feature {feature_index} ECO_ID must be a numeric integer")
    if isinstance(value, int):
        if not 0 <= value <= 0xFFFF:
            raise ValueError(f"feature {feature_index} ECO_ID outside uint16 range")
        return value
    if not math.isfinite(value) or not value.is_integer():
        raise ValueError(f"feature {feature_index} ECO_ID must be a finite integer")
    eco_id = int(value)
    if not 0 <= eco_id <= 0xFFFF:
        raise ValueError(f"feature {feature_index} ECO_ID outside uint16 range")
    return eco_id


def _tile_axis(value: float, size: float, low: float, high: float) -> int:
    # Keep the upper world edge inside the final tile.
    value = min(math.nextafter(high, low), max(low, value))
    return math.floor((value - low) / size)


def _tile_key(x: int, y: int) -> str:
    return f"{x},{y}"


def build_index(collection, tile_degrees: float = 5.0,
                max_tiles_per_feature: int = 4096) -> dict:
    if (isinstance(tile_degrees, bool) or not isinstance(tile_degrees, (int, float))
            or not math.isfinite(tile_degrees) or not 0.25 <= tile_degrees <= 30):
        raise ValueError("tile_degrees must be a finite number between 0.25 and 30")
    if (isinstance(max_tiles_per_feature, bool)
            or not isinstance(max_tiles_per_feature, int) or max_tiles_per_feature < 1):
        raise ValueError("max_tiles_per_feature must be a positive integer")
    if isinstance(collection, dict):
        if collection.get("type") != "FeatureCollection" or not isinstance(collection.get("features"), list):
            raise ValueError("source must be a GeoJSON FeatureCollection")
        features = iter(collection["features"])
    else:
        try:
            features = iter(collection)
        except TypeError as exc:
            raise ValueError("source must be a FeatureCollection or feature iterable") from exc

    nx = math.ceil(360.0 / tile_degrees)
    ny = math.ceil(180.0 / tile_degrees)
    tiles: dict[str, list[int]] = {}
    global_features: list[int] = []
    feature_rows = []
    invalid = []

    for index, feature in enumerate(features):
        if not isinstance(feature, dict) or feature.get("type") != "Feature":
            raise ValueError(f"feature {index} is not a GeoJSON Feature object")
        props = feature.get("properties")
        if not isinstance(props, dict):
            raise ValueError(f"feature {index} properties must be an object")
        geometry_data = feature.get("geometry")
        if not geometry_data:
            raise ValueError(f"feature {index} has no geometry")
        geom = shape(geometry_data)
        if geom.is_empty:
            raise ValueError(f"feature {index} has empty geometry")
        if not geom.is_valid:
            invalid.append(index)
        min_lon, min_lat, max_lon, max_lat = quantized_geometry_bounds(geometry_data)
        if not all(math.isfinite(v) for v in (min_lon, min_lat, max_lon, max_lat)):
            raise ValueError(f"feature {index} has non-finite bounds")
        if min_lon < -180.001 or max_lon > 180.001 or min_lat < -90.001 or max_lat > 90.001:
            raise ValueError(f"feature {index} bounds outside WGS84")

        if "ECO_ID" not in props:
            raise ValueError(f"feature {index} has no ECO_ID")
        eco_id = _parse_eco_id(props["ECO_ID"], index)
        feature_rows.append({
            "i": index,
            "eco": eco_id,
            # Bounds are derived from the exact picodegree coordinates stored
            # in EGR1, so the coarse and exact filters cannot disagree due
            # to source-vs-quantized coordinate rounding.
            "b": [min_lon, min_lat, max_lon, max_lat],
        })
        # Rock and Ice is an unclassified sentinel, never a vegetation candidate.
        if eco_id == 0:
            continue

        # A polygon whose ordinary bbox spans most of the world is commonly
        # an antimeridian representation. Put it in a conservative global
        # fallback list rather than exploding the tile map or missing matches.
        if max_lon - min_lon > 180.0:
            global_features.append(index)
            continue

        # Candidate coverage must include points just outside the exact
        # bbox but still within the resolver's declared boundary epsilon.
        # Otherwise a query can be accepted by the exact reader's expanded
        # bounds while its adjacent tile has already omitted the feature.
        x0 = _tile_axis(min_lon - BOUNDARY_EPSILON, tile_degrees, -180.0, 180.0)
        x1 = _tile_axis(max_lon + BOUNDARY_EPSILON, tile_degrees, -180.0, 180.0)
        y0 = _tile_axis(min_lat - BOUNDARY_EPSILON, tile_degrees, -90.0, 90.0)
        y1 = _tile_axis(max_lat + BOUNDARY_EPSILON, tile_degrees, -90.0, 90.0)
        count = (x1 - x0 + 1) * (y1 - y0 + 1)
        if count > max_tiles_per_feature:
            global_features.append(index)
            continue
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                tiles.setdefault(_tile_key(x, y), []).append(index)

    # Stable order makes repeated builds byte-for-byte deterministic.
    tiles = {key: sorted(set(values)) for key, values in sorted(tiles.items())}
    return {
        "format": "earthng-ecoregion-tile-index",
        "version": 1,
        "crs": "EPSG:4326",
        "bounds_encoding": "earthng-picodegree-v1",
        "tile_degrees": tile_degrees,
        "grid": {"columns": nx, "rows": ny},
        "features": feature_rows,
        "tiles": tiles,
        "global_candidates": sorted(set(global_features)),
        "invalid_geometry_indices": invalid,
        "stats": {
            "feature_count": len(feature_rows),
            "tile_count": len(tiles),
            "tile_memberships": sum(len(v) for v in tiles.values()),
            "global_candidate_count": len(set(global_features)),
            "invalid_geometry_count": len(invalid),
        },
    }


def candidates_at(index: dict, longitude: float, latitude: float) -> list[int]:
    if not (-180.0 <= longitude <= 180.0 and -90.0 <= latitude <= 90.0):
        raise ValueError("query coordinate outside WGS84")
    size = float(index["tile_degrees"])
    x = _tile_axis(longitude, size, -180.0, 180.0)
    y = _tile_axis(latitude, size, -90.0, 90.0)
    key = _tile_key(x, y)
    return sorted(set(index["global_candidates"]) | set(index["tiles"].get(key, [])))


def write_index(index: dict, output: Path, source_digest: str) -> str:
    output.parent.mkdir(parents=True, exist_ok=True)
    index["source"] = {
        "name": "RESOLVE Ecoregions 2017",
        "version": "2017",
        "sha256": source_digest,
        "crs": "EPSG:4326",
    }
    payload = (json.dumps(index, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")
    digest = hashlib.sha256(payload).hexdigest()
    temporary = output.with_name(output.name + ".tmp")
    manifest_path = output.with_name(output.name + ".manifest.json")
    manifest_temporary = manifest_path.with_name(manifest_path.name + ".tmp")
    manifest = {
        "format": "earthng-ecoregion-tile-index-manifest",
        "version": 1,
        "boundsEncoding": "earthng-picodegree-v1",
        "indexFile": output.name,
        "indexBytes": len(payload),
        "indexSha256": digest,
        "sourceSha256": source_digest,
        "tileDegrees": index["tile_degrees"],
        "featureCount": len(index["features"]),
    }
    temporary.write_bytes(payload)
    manifest_temporary.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    temporary.replace(output)
    manifest_temporary.replace(manifest_path)
    return digest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--tile-degrees", type=float, default=5.0)
    parser.add_argument("--max-tiles-per-feature", type=int, default=4096)
    parser.add_argument("--chunk-size", type=int, default=1024 * 1024)
    args = parser.parse_args()
    try:
        if args.chunk_size < 1:
            parser.error("--chunk-size must be positive")
        from build_ecoregion_geometry import iter_feature_collection, source_sha256
        source_digest = source_sha256(args.source)
        with args.source.open("rb") as stream:
            index = build_index(iter_feature_collection(stream, args.chunk_size),
                                args.tile_degrees, args.max_tiles_per_feature)
        if source_sha256(args.source) != source_digest:
            raise ValueError("source GeoJSON changed while the index was being built")
        digest = write_index(index, args.output, source_digest)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({**index["stats"], "output_bytes": args.output.stat().st_size,
                      "sha256": digest, "invalid_geometry_indices": index["invalid_geometry_indices"]},
                     indent=2))
    print("Candidate index only: exact point-in-polygon checks still require source geometry.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
