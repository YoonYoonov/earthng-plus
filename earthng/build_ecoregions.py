#!/usr/bin/env python3
"""Fetch and validate the official RESOLVE 2017 ecoregion polygons for offline builds.

    python earthng/build_ecoregions.py
    python earthng/build_ecoregions.py --output out/ecoregions/resolve_2017.geojson

This is an authoring/build tool. The game runtime must never query the online service.
The source GeoJSON is preserved without simplification; runtime tiling/encoding is a
separate, measured step.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import http.client
import json
import math
from pathlib import Path
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from shapely.geometry import shape as shape_geometry

ROOT = Path(__file__).resolve().parents[1]
SERVICE = (
    "https://services.arcgis.com/P3ePLMYs2RVChkJx/ArcGIS/rest/services/"
    "Resolve_Ecoregions/FeatureServer/0/query"
)
FIELDS = "*"
SOURCE_CATALOG = "https://developers.google.com/earth-engine/datasets/catalog/RESOLVE_ECOREGIONS_2017"
CITATION = (
    "Dinerstein, E. et al. (2017). An Ecoregion-Based Approach to Protecting Half "
    "the Terrestrial Realm. BioScience 67(6), 534-545. doi:10.1093/biosci/bix014."
)
ATTRIBUTION = "RESOLVE Ecoregions 2017 (c) RESOLVE; Dinerstein et al. (2017). CC BY 4.0."
USER_AGENT = "EarthNG-Plus-ecoregion-builder/1.0"
DEFAULT_OUTPUT = ROOT / "out/ecoregions/resolve_2017.geojson"
MAX_RETRIES = 5
RETRY_BASE_SECONDS = 65.0
INCOMPLETE_READ_RETRY_SECONDS = 5.0


def _retry_delay(headers, attempt: int) -> float:
    value = headers.get("Retry-After") if headers is not None else None
    if value:
        try:
            return max(1.0, float(value))
        except (TypeError, ValueError):
            pass
    return RETRY_BASE_SECONDS * (2 ** (attempt - 1))


class IncompleteResponseError(RuntimeError):
    """The remote server closed a response before its declared body was received."""


def request_json(params: dict, timeout: float = 60.0, max_retries: int = MAX_RETRIES,
                 opener=None, sleep=None) -> dict:
    """Issue one ArcGIS query with bounded retries for throttling and truncated bodies."""
    opener = opener or urllib.request.urlopen
    sleep = sleep or time.sleep
    url = SERVICE + "?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(max_retries + 1):
        headers = None
        try:
            with opener(request, timeout=timeout) as response:
                headers = getattr(response, "headers", None)
                payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and attempt < max_retries:
                sleep(_retry_delay(exc.headers, attempt + 1))
                continue
            raise RuntimeError(f"RESOLVE HTTP error {exc.code}: {exc.reason}") from exc
        except http.client.IncompleteRead as exc:
            if attempt < max_retries:
                sleep(INCOMPLETE_READ_RETRY_SECONDS * (attempt + 1))
                continue
            raise IncompleteResponseError(
                f"RESOLVE response body was truncated after {len(exc.partial)} bytes "
                f"({exc.expected} additional bytes expected); retry budget exhausted"
            ) from exc
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"RESOLVE request failed: {exc}") from exc

        error = payload.get("error")
        if error:
            if error.get("code") == 429 and attempt < max_retries:
                sleep(_retry_delay(headers, attempt + 1))
                continue
            raise RuntimeError(f"RESOLVE service error: {error}")
        return payload
    raise RuntimeError("RESOLVE request exhausted retry attempts")


def _object_ids(timeout: float, max_retries: int, opener, sleep) -> list[int]:
    payload = request_json(
        {"where": "1=1", "returnIdsOnly": "true", "returnGeometry": "false", "f": "json"},
        timeout, max_retries, opener, sleep,
    )
    ids = payload.get("objectIds")
    if not isinstance(ids, list) or not ids:
        raise RuntimeError("RESOLVE returned no objectIds")
    try:
        result = sorted({int(value) for value in ids})
    except (TypeError, ValueError) as exc:
        raise RuntimeError("RESOLVE returned a malformed objectIds list") from exc
    if len(result) != len(ids):
        raise RuntimeError("RESOLVE returned duplicate object IDs")
    return result


def _normalize_feature(feature: dict) -> dict:
    """Expose stable canonical attribute names across ArcGIS GeoJSON field casing."""
    if not isinstance(feature, dict) or not isinstance(feature.get("properties"), dict):
        raise RuntimeError("RESOLVE returned a malformed feature")
    aliases = {
        "ECO_ID": ("ECO_ID", "eco_id"),
        "ECO_NAME": ("ECO_NAME", "eco_name"),
        "BIOME_NAME": ("BIOME_NAME", "biome_name"),
        "REALM": ("REALM", "realm"),
        "LICENSE": ("LICENSE", "license"),
    }
    normalized = dict(feature)
    properties = dict(feature["properties"])
    for canonical, candidates in aliases.items():
        for candidate in candidates:
            if candidate in properties:
                properties[canonical] = properties[candidate]
                break
    normalized["properties"] = properties
    return normalized


def _fetch_batch(ids: list[int], timeout: float, max_retries: int, opener, sleep) -> list[dict]:
    try:
        payload = request_json(
            {
                "objectIds": ",".join(str(value) for value in ids),
            "outFields": FIELDS,
            "returnGeometry": "true",
            "outSR": "4326",
            "returnZ": "false",
            "returnM": "false",
            "f": "geojson",
        },
            timeout, max_retries, opener, sleep,
        )
    except IncompleteResponseError:
        if len(ids) == 1:
            raise
        middle = len(ids) // 2
        return (
            _fetch_batch(ids[:middle], timeout, max_retries, opener, sleep)
            + _fetch_batch(ids[middle:], timeout, max_retries, opener, sleep)
        )
    features = payload.get("features")
    if not isinstance(features, list):
        raise RuntimeError("RESOLVE GeoJSON response has no feature list")
    if payload.get("exceededTransferLimit") or len(features) != len(ids):
        if len(ids) == 1:
            raise RuntimeError(f"RESOLVE could not return complete geometry for object ID {ids[0]}")
        middle = len(ids) // 2
        return (
            _fetch_batch(ids[:middle], timeout, max_retries, opener, sleep)
            + _fetch_batch(ids[middle:], timeout, max_retries, opener, sleep)
        )
    return [_normalize_feature(feature) for feature in features]


def _coordinates_valid(value) -> bool:
    """Validate nested GeoJSON coordinate arrays without changing their precision."""
    if not isinstance(value, list) or not value:
        return False
    if isinstance(value[0], (int, float)):
        if len(value) < 2:
            return False
        lon, lat = value[0], value[1]
        return (
            isinstance(lon, (int, float)) and isinstance(lat, (int, float))
            and math.isfinite(lon) and math.isfinite(lat)
            and -180.001 <= lon <= 180.001 and -90.001 <= lat <= 90.001
        )
    return all(_coordinates_valid(child) for child in value)


def _vertex_count(value) -> int:
    if not isinstance(value, list) or not value:
        return 0
    if isinstance(value[0], (int, float)):
        return 1
    return sum(_vertex_count(child) for child in value)


def validate_feature_collection(collection: dict) -> dict:
    """Validate source fields and geometry; duplicate ECO_IDs are allowed for split features."""
    if not isinstance(collection, dict) or collection.get("type") != "FeatureCollection":
        raise ValueError("root must be a GeoJSON FeatureCollection")
    features = collection.get("features")
    if not isinstance(features, list) or not features:
        raise ValueError("FeatureCollection must contain features")

    eco_ids, geometry_types = set(), set()
    invalid_geometry_count = empty_geometry_count = total_vertices = max_vertices = 0
    bounds = [math.inf, math.inf, -math.inf, -math.inf]
    for index, feature in enumerate(features):
        if not isinstance(feature, dict) or feature.get("type") != "Feature":
            raise ValueError(f"feature {index} is not a GeoJSON Feature")
        props = feature.get("properties")
        if not isinstance(props, dict):
            raise ValueError(f"feature {index} has no properties")
        for field in ("ECO_ID", "ECO_NAME", "BIOME_NAME"):
            if props.get(field) in (None, ""):
                raise ValueError(f"feature {index} is missing {field}")
        try:
            eco_id = int(float(props["ECO_ID"]))
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError(f"feature {index} has invalid ECO_ID") from exc
        # RESOLVE reserves ECO_ID 0 for the unclassified Rock and Ice polygon.
        # It is not one of the 846 terrestrial ecoregions and may have no realm.
        rock_ice = eco_id == 0 and props.get("ECO_NAME") == "Rock and Ice" and props.get("BIOME_NAME") == "N/A"
        if eco_id < 0 or (eco_id == 0 and not rock_ice):
            raise ValueError(f"feature {index} has invalid reserved ECO_ID {eco_id}")
        if props.get("REALM") in (None, "") and not rock_ice:
            raise ValueError(f"feature {index} is missing REALM")
        eco_ids.add(eco_id)

        geometry = feature.get("geometry")
        if not isinstance(geometry, dict) or geometry.get("type") not in ("Polygon", "MultiPolygon"):
            raise ValueError(f"feature {index} has unsupported or missing polygon geometry")
        geometry_types.add(geometry["type"])
        if not _coordinates_valid(geometry.get("coordinates")):
            raise ValueError(f"feature {index} has invalid or out-of-range coordinates")
        vertices = _vertex_count(geometry["coordinates"])
        total_vertices += vertices
        max_vertices = max(max_vertices, vertices)
        try:
            polygon = shape_geometry(geometry)
        except Exception as exc:
            raise ValueError(f"feature {index} geometry cannot be parsed: {exc}") from exc
        if polygon.is_empty:
            empty_geometry_count += 1
        if not polygon.is_valid:
            invalid_geometry_count += 1
        min_x, min_y, max_x, max_y = polygon.bounds
        bounds[0] = min(bounds[0], min_x)
        bounds[1] = min(bounds[1], min_y)
        bounds[2] = max(bounds[2], max_x)
        bounds[3] = max(bounds[3], max_y)

    return {
        "feature_count": len(features),
        "unique_ecoregion_count": len(eco_ids),
        "eco_ids": sorted(eco_ids),
        "geometry_types": sorted(geometry_types),
        "invalid_geometry_count": invalid_geometry_count,
        "empty_geometry_count": empty_geometry_count,
        "total_vertices": total_vertices,
        "max_vertices_per_feature": max_vertices,
        "bounds_wgs84": bounds,
    }


def fetch_dataset(timeout: float = 60.0, max_retries: int = MAX_RETRIES,
                  batch_size: int = 25, opener=None, sleep=None) -> dict:
    opener = opener or urllib.request.urlopen
    sleep = sleep or time.sleep
    if timeout <= 0:
        raise ValueError("timeout must be positive")
    if max_retries < 0:
        raise ValueError("max_retries cannot be negative")
    if batch_size < 1 or batch_size > 2000:
        raise ValueError("batch_size must be between 1 and 2000")

    ids = _object_ids(timeout, max_retries, opener, sleep)
    features = []
    for start in range(0, len(ids), batch_size):
        features.extend(_fetch_batch(ids[start:start + batch_size], timeout, max_retries, opener, sleep))
    collection = {"type": "FeatureCollection", "features": features}
    validate_feature_collection(collection)
    return collection


def write_dataset(collection: dict, output: Path, retrieved_at: str | None = None) -> tuple[Path, Path]:
    summary = validate_feature_collection(collection)
    output.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(collection, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()
    temporary = output.with_name(output.name + ".tmp")
    temporary.write_bytes(raw)
    temporary.replace(output)

    metadata = {
        "dataset": "RESOLVE Ecoregions 2017",
        "source_service": SERVICE.rsplit("/query", 1)[0],
        "source_catalog": SOURCE_CATALOG,
        "source_version": "2017",
        "retrieved_at_utc": retrieved_at or datetime.now(timezone.utc).isoformat(),
        "license": "CC BY 4.0",
        "attribution": ATTRIBUTION,
        "citation": CITATION,
        "crs": "EPSG:4326",
        "fields": ["ECO_ID", "ECO_NAME", "BIOME_NAME", "REALM", "LICENSE"],
        **summary,
        "source_size_bytes": len(raw),
        "sha256": digest,
        "source_geometry_simplified": False,
    }
    manifest = output.with_suffix(output.suffix + ".metadata.json")
    temporary_manifest = manifest.with_name(manifest.name + ".tmp")
    temporary_manifest.write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary_manifest.replace(manifest)
    return output, manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--timeout", type=float, default=60.0)
    parser.add_argument("--max-retries", type=int, default=MAX_RETRIES)
    parser.add_argument("--batch-size", type=int, default=5)
    args = parser.parse_args()
    try:
        collection = fetch_dataset(args.timeout, args.max_retries, args.batch_size)
        output, manifest = write_dataset(collection, args.output)
    except (RuntimeError, ValueError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    summary = validate_feature_collection(collection)
    print(f"Source features: {summary['feature_count']}")
    print(f"Unique ECO_IDs (including Rock and Ice sentinel): {summary['unique_ecoregion_count']}")
    print(f"Polygon validity: {summary['invalid_geometry_count']} invalid, {summary['empty_geometry_count']} empty")
    print(f"Vertices: {summary['total_vertices']} total; max feature {summary['max_vertices_per_feature']}")
    print(f"Bounds WGS84: {summary['bounds_wgs84']}")
    print(f"Source bytes: {output.stat().st_size}")
    print(f"GeoJSON: {output}")
    print(f"Metadata: {manifest}")
    print("Source geometry preserved; no simplification or habitat inference performed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
