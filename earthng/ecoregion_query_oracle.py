#!/usr/bin/env python3
"""Build a deterministic GEOS reference corpus for the Lua RESOLVE point resolver.

This is an offline oracle/corpus exporter. It does not execute Lua or BeamNG.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
from pathlib import Path
from typing import Any

from shapely.geometry import Point, Polygon, shape

from build_ecoregion_index import candidates_at
from ecoregion_geometry_codec import decode_feature_record


ANCHOR_POINTS = (
    ("Sacramento_CA", -121.4944, 38.5816, 385),
    ("Santiago_CL", -70.6483, -33.4569, 596),
    ("Reno_NV", -119.8138, 39.5296, 430),
    ("Las_Vegas_NV", -115.1372, 36.1750, 433),
    ("Seattle_WA", -122.3321, 47.6062, 364),
    ("Vancouver_BC", -123.1193, 49.2497, 364),
    ("Spokane_WA", -117.4291, 47.6597, 361),
    ("Cape_Town_ZA", 18.4232, -33.9258, 90),
    ("Perth_AU", 115.8614, -31.9522, 206),
    ("Riyadh_SA", 46.6753, 24.7136, 809),
    ("Denpasar_ID", 115.2167, -8.6500, 230),
    ("Manaus_BR", -60.0200, -3.1200, 473),
)


def _is_json_integer(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_finite_json_number(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    # Python integers are arbitrary-precision and always finite; converting an
    # adversarially large int through math.isfinite() can itself raise OverflowError.
    return True if isinstance(value, int) else math.isfinite(value)


def _validate_candidate_indices(
    values: Any, feature_count: int, label: str, eligible_indices: set[int] | None = None
) -> None:
    if not isinstance(values, list):
        raise ValueError(f"{label} must be an array")
    previous = -1
    for value in values:
        if not _is_json_integer(value) or value < 0 or value >= feature_count or value <= previous:
            raise ValueError(f"{label} must contain sorted unique in-range integer feature indices")
        if eligible_indices is not None and value not in eligible_indices:
            raise ValueError(f"{label} contains a sentinel or otherwise ineligible feature")
        previous = value


def _validate_coarse_index(index: Any, sidecar: Any = None) -> None:
    if (not isinstance(index, dict)
            or index.get("format") != "earthng-ecoregion-tile-index"
            or not _is_json_integer(index.get("version"))
            or index.get("version") != 1
            or index.get("crs") != "EPSG:4326"
            or index.get("bounds_encoding") != "earthng-picodegree-v1"):
        raise ValueError("unsupported coarse-index format")
    tile_degrees = index.get("tile_degrees")
    if not _is_finite_json_number(tile_degrees) or not 0.25 <= tile_degrees <= 30:
        raise ValueError("invalid coarse-index tile size")
    expected_columns = math.ceil(360 / tile_degrees)
    expected_rows = math.ceil(180 / tile_degrees)
    grid = index.get("grid")
    if (not isinstance(grid, dict)
            or not _is_json_integer(grid.get("columns"))
            or not _is_json_integer(grid.get("rows"))
            or grid.get("columns") != expected_columns
            or grid.get("rows") != expected_rows):
        raise ValueError("coarse-index grid dimensions do not match tile size")
    source = index.get("source")
    source_digest = source.get("sha256") if isinstance(source, dict) else None
    if not isinstance(source_digest, str) or len(source_digest) != 64:
        raise ValueError("coarse index has no valid source fingerprint")
    try:
        if len(bytes.fromhex(source_digest)) != 32:
            raise ValueError
    except ValueError as exc:
        raise ValueError("coarse-index source fingerprint is malformed") from exc

    features = index.get("features")
    if not isinstance(features, list):
        raise ValueError("coarse-index features must be an array")
    feature_count = len(features)
    eligible_feature_indices: set[int] = set()
    for position, row in enumerate(features):
        if (not isinstance(row, dict)
                or not _is_json_integer(row.get("i"))
                or row.get("i") != position
                or not _is_json_integer(row.get("eco"))
                or not 0 <= row["eco"] <= 0xFFFF):
            raise ValueError("coarse-index feature rows must be contiguous and have valid ECO_IDs")
        bounds = row.get("b")
        if (not isinstance(bounds, list) or len(bounds) != 4
                or any(not _is_finite_json_number(value) for value in bounds)):
            raise ValueError("coarse-index feature bounds are malformed")
        min_lon, min_lat, max_lon, max_lat = bounds
        if (min_lon < -180 or max_lon > 180 or min_lat < -90 or max_lat > 90
                or min_lon > max_lon or min_lat > max_lat):
            raise ValueError("coarse-index feature bounds are outside WGS84")
        if row["eco"] != 0:
            eligible_feature_indices.add(position)

    _validate_candidate_indices(
        index.get("global_candidates"), feature_count, "global candidates", eligible_feature_indices
    )
    tiles = index.get("tiles")
    if not isinstance(tiles, dict):
        raise ValueError("coarse-index tile map must be an object")
    for tile_key, candidates in tiles.items():
        if not isinstance(tile_key, str) or "," not in tile_key:
            raise ValueError("coarse-index tile key is malformed")
        x_text, y_text = tile_key.split(",", 1)
        try:
            x, y = int(x_text), int(y_text)
        except ValueError as exc:
            raise ValueError("coarse-index tile key is malformed") from exc
        if (str(x) != x_text or str(y) != y_text
                or x < 0 or y < 0 or x >= expected_columns or y >= expected_rows):
            raise ValueError("coarse-index tile key is outside its grid")
        _validate_candidate_indices(
            candidates, feature_count, f"tile {tile_key} candidates", eligible_feature_indices
        )

    if sidecar is not None:
        if (not isinstance(sidecar, dict)
                or sidecar.get("format") != "earthng-ecoregion-tile-index-manifest"
                or not _is_json_integer(sidecar.get("version"))
                or sidecar.get("version") != 1
                or sidecar.get("boundsEncoding") != "earthng-picodegree-v1"
                or not _is_json_integer(sidecar.get("indexBytes"))
                or not _is_json_integer(sidecar.get("featureCount"))
                or sidecar.get("featureCount") != feature_count
                or not _is_finite_json_number(sidecar.get("tileDegrees"))
                or sidecar.get("tileDegrees") != tile_degrees
                or sidecar.get("sourceSha256") != source_digest):
            raise ValueError("coarse-index sidecar metadata is inconsistent")
        sidecar_digest = sidecar.get("indexSha256")
        if (not isinstance(sidecar_digest, str) or len(sidecar_digest) != 64
                or any(ch not in "0123456789abcdefABCDEF" for ch in sidecar_digest)):
            raise ValueError("coarse-index sidecar fingerprint is malformed")


def _geometry_metrics(geometry) -> tuple[int, bool]:
    polygons = list(geometry.geoms) if geometry.geom_type == "MultiPolygon" else [geometry]
    point_count = 0
    antimeridian = False
    for polygon in polygons:
        rings = [polygon.exterior, *polygon.interiors]
        for ring in rings:
            coords = list(ring.coords)
            point_count += len(coords)
            if any(abs(coords[i][0] - coords[i - 1][0]) > 180.0
                   for i in range(1, len(coords))):
                antimeridian = True
    return point_count, antimeridian


def _load_records(binary_path: Path, manifest: dict[str, Any]) -> dict[int, dict[str, Any]]:
    if (not isinstance(manifest, dict)
            or manifest.get("format") != "earthng-resolve-exact-geometry"
            or not _is_json_integer(manifest.get("formatVersion"))
            or manifest.get("formatVersion") != 1
            or manifest.get("recordEncoding") != "earthng-ecoregion-feature-record-v1"):
        raise ValueError("unsupported geometry manifest format")
    file_size = binary_path.stat().st_size
    digest = hashlib.sha256()
    with binary_path.open("rb") as hash_stream:
        for chunk in iter(lambda: hash_stream.read(1024 * 1024), b""):
            digest.update(chunk)
    geometry_digest = manifest.get("geometryFileSha256")
    if (not isinstance(geometry_digest, str) or len(geometry_digest) != 64
            or any(ch not in "0123456789abcdefABCDEF" for ch in geometry_digest)):
        raise ValueError("geometry manifest artifact SHA-256 is malformed")
    if digest.hexdigest() != geometry_digest.lower():
        raise ValueError("geometry artifact SHA-256 does not match manifest")
    geometry_file_bytes = manifest.get("geometryFileBytes")
    if not _is_json_integer(geometry_file_bytes) or file_size != geometry_file_bytes:
        raise ValueError("geometry artifact byte length does not match manifest")
    if manifest.get("boundsEncoding") != "earthng-picodegree-v1":
        raise ValueError("unsupported geometry bounds encoding")
    if manifest.get("topologyPolicy") != "source-and-quantized-valid-non-antimeridian-v1":
        raise ValueError("unsupported geometry topology policy")
    source_meta = manifest.get("source")
    if (not isinstance(source_meta, dict)
            or source_meta.get("crs") != "EPSG:4326"
            or source_meta.get("geometryModified") is not True
            or source_meta.get("geometryTransformation")
                != "2D longitude/latitude coordinates rounded to 1e-12 degrees for deterministic integer encoding"
            or source_meta.get("geometrySimplified") is not False
            or source_meta.get("geometryRepaired") is not False):
        raise ValueError("geometry source transformation provenance is missing or inconsistent")
    source_digest = source_meta.get("sha256")
    if not isinstance(source_digest, str) or len(source_digest) != 64:
        raise ValueError("geometry manifest has no valid source SHA-256")
    try:
        source_digest_bytes = bytes.fromhex(source_digest)
    except ValueError as exc:
        raise ValueError("geometry manifest source SHA-256 is malformed") from exc
    if len(source_digest_bytes) != 32:
        raise ValueError("geometry manifest source SHA-256 is malformed")

    manifest_rows = manifest.get("records")
    if not isinstance(manifest_rows, list):
        raise ValueError("geometry manifest records must be an array")

    records: dict[int, dict[str, Any]] = {}
    expected_offset = 42
    previous_feature_index = None
    with binary_path.open("rb") as stream:
        header = stream.read(42)
        if len(header) != 42 or header[:4] != b"EGR1":
            raise ValueError("invalid EGR1 geometry header")
        header_version = int.from_bytes(header[4:6], "big")
        header_count = int.from_bytes(header[6:10], "big")
        if header_version != 1:
            raise ValueError("unsupported EGR1 geometry version")
        if header_count != len(manifest_rows):
            raise ValueError("EGR1 record count does not match geometry manifest")
        if header[10:42] != source_digest_bytes:
            raise ValueError("EGR1 source fingerprint does not match geometry manifest")

        for row in manifest_rows:
            if not isinstance(row, dict):
                raise ValueError("geometry manifest contains a malformed record")
            offset, length = row.get("offset"), row.get("length")
            if not _is_json_integer(offset) or not _is_json_integer(length):
                raise ValueError("manifest contains invalid record range")
            if (not _is_json_integer(row.get("featureIndex"))
                    or not _is_json_integer(row.get("ecoId"))):
                raise ValueError("manifest contains invalid record identity")
            if offset != expected_offset or length < 42 or offset + length > file_size:
                raise ValueError("manifest record directory is non-contiguous or outside geometry artifact")
            expected_offset += length
            stream.seek(offset)
            record_bytes = stream.read(length)
            if len(record_bytes) != length:
                raise ValueError("truncated geometry record")
            decoded = decode_feature_record(record_bytes)
            feature_index = decoded["feature_index"]
            if feature_index != row.get("featureIndex") or decoded["eco_id"] != row.get("ecoId"):
                raise ValueError("manifest and binary record identity mismatch")
            if previous_feature_index is not None and feature_index <= previous_feature_index:
                raise ValueError("geometry manifest feature records are not in source order")
            previous_feature_index = feature_index
            if feature_index in records:
                raise ValueError("geometry manifest contains a duplicate feature index")
            manifest_bounds = row.get("bounds")
            if (not isinstance(manifest_bounds, list) or len(manifest_bounds) != 4
                    or any(isinstance(value, bool) or not isinstance(value, (int, float))
                           or not math.isfinite(value) for value in manifest_bounds)):
                raise ValueError("manifest contains invalid geometry bounds")
            if decoded["bounds"] != manifest_bounds:
                raise ValueError("manifest and binary record bounds mismatch")
            if type(row.get("topologyAccepted")) is not bool:
                raise ValueError("geometry manifest has no explicit topology decision")
            geometry = shape(decoded["geometry"])
            point_count, antimeridian = _geometry_metrics(geometry)
            source_valid = row.get("sourceValid")
            quantized_topology_valid = row.get("quantizedTopologyValid")
            source_antimeridian = row.get("sourceAntimeridianCrossing")
            if (type(source_valid) is not bool
                    or type(quantized_topology_valid) is not bool
                    or type(source_antimeridian) is not bool):
                raise ValueError(
                    "geometry manifest has no explicit source/quantized topology decisions"
                )
            actual_quantized_valid = bool(not geometry.is_empty and geometry.is_valid)
            if quantized_topology_valid is not actual_quantized_valid:
                raise ValueError("manifest quantized-topology flag does not match decoded geometry")
            if row.get("antimeridianCrossing") is not antimeridian:
                raise ValueError("manifest antimeridian flag does not match encoded geometry")
            expected_topology_acceptance = (
                source_valid and quantized_topology_valid
                and not source_antimeridian and not antimeridian
            )
            if row["topologyAccepted"] is not expected_topology_acceptance:
                raise ValueError(
                    "manifest topology decision contradicts source validity, quantization, or antimeridian status"
                )

            quantized_reason = row.get("quantizedTopologyReason")
            if actual_quantized_valid:
                if quantized_reason is not None:
                    raise ValueError("valid quantized geometry has a spurious rejection reason")
            elif not isinstance(quantized_reason, str) or not quantized_reason:
                raise ValueError("invalid quantized geometry has no explicit rejection reason")

            source_reason = row.get("invalidityReason")
            topology_reason = row.get("topologyReason")
            if not source_valid:
                if not isinstance(source_reason, str) or not source_reason:
                    raise ValueError("source-invalid geometry has no validity reason")
                expected_topology_reason = source_reason
            elif source_antimeridian or antimeridian:
                expected_topology_reason = "antimeridian_unwrap_required"
            elif not actual_quantized_valid:
                expected_topology_reason = "quantization_topology_invalid"
            else:
                expected_topology_reason = None
            if topology_reason != expected_topology_reason:
                raise ValueError("manifest topology rejection reason is inconsistent")
            if source_valid and source_reason is not None:
                raise ValueError("source-valid geometry has a spurious source-invalidity reason")
            if row["topologyAccepted"] and not actual_quantized_valid:
                raise ValueError("quantized geometry is topologically invalid despite being marked accepted")
            records[feature_index] = {
                "ecoId": decoded["eco_id"],
                "geometry": geometry,
                "topologyAccepted": row.get("topologyAccepted") is True,
                "bounds": decoded["bounds"],
                "recordBytes": length,
                "pointCount": point_count,
                "antimeridian": antimeridian,
            }
        if expected_offset != file_size:
            raise ValueError("geometry artifact has unreferenced trailing bytes")
    return records


def _add_point(points: list[tuple[str, float, float]], label: str, point: Point) -> None:
    if point.is_empty:
        return
    x, y = float(point.x), float(point.y)
    if -180 <= x <= 180 and -90 <= y <= 90:
        points.append((label, x, y))


def _feature_points(feature_index: int, geometry, vertex_limit: int) -> list[tuple[str, float, float]]:
    points: list[tuple[str, float, float]] = []
    polygons = list(geometry.geoms) if geometry.geom_type == "MultiPolygon" else [geometry]
    for part_index, polygon in enumerate(polygons):
        prefix = f"feature-{feature_index}-part-{part_index}"
        _add_point(points, prefix + "-interior", polygon.representative_point())

        exterior = list(polygon.exterior.coords)
        stride = max(1, (len(exterior) - 1 + vertex_limit - 1) // vertex_limit)
        for vertex_index in range(0, len(exterior) - 1, stride):
            vertex = Point(exterior[vertex_index])
            _add_point(points, f"{prefix}-outer-vertex-{vertex_index}", vertex)
            next_point = exterior[(vertex_index + 1) % (len(exterior) - 1)]
            midpoint = Point((vertex.x + next_point[0]) / 2, (vertex.y + next_point[1]) / 2)
            _add_point(points, f"{prefix}-outer-edge-midpoint-{vertex_index}", midpoint)

            dx, dy = next_point[0] - vertex.x, next_point[1] - vertex.y
            length = (dx * dx + dy * dy) ** 0.5
            if length:
                nx, ny = -dy / length, dx / length
                # 1e-9 degrees is deliberately outside the Lua boundary epsilon.
                for side, sign in (("normal-a", 1), ("normal-b", -1)):
                    for distance in (0.5e-12, 2e-12, 1e-9):
                        _add_point(
                            points,
                            f"{prefix}-edge-offset-{vertex_index}-{side}-{distance:g}",
                            Point(midpoint.x + sign * nx * distance,
                                  midpoint.y + sign * ny * distance),
                        )

        for hole_index, interior in enumerate(polygon.interiors):
            hole_polygon = Polygon(interior)
            _add_point(points, f"{prefix}-hole-{hole_index}-interior", hole_polygon.representative_point())
            hole_coords = list(interior.coords)
            if len(hole_coords) >= 2:
                hole_stride = max(1, (len(hole_coords) - 1 + vertex_limit - 1) // vertex_limit)
                for hole_vertex_index in range(0, len(hole_coords) - 1, hole_stride):
                    a = hole_coords[hole_vertex_index]
                    b = hole_coords[(hole_vertex_index + 1) % (len(hole_coords) - 1)]
                    _add_point(points, f"{prefix}-hole-{hole_index}-vertex-{hole_vertex_index}", Point(a))
                    midpoint = Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                    _add_point(points, f"{prefix}-hole-{hole_index}-edge-{hole_vertex_index}", midpoint)
                    dx, dy = b[0] - a[0], b[1] - a[1]
                    length = (dx * dx + dy * dy) ** 0.5
                    if length:
                        nx, ny = -dy / length, dx / length
                        for side, sign in (("normal-a", 1), ("normal-b", -1)):
                            for distance in (0.5e-12, 2e-12, 1e-9):
                                _add_point(
                                    points,
                                    f"{prefix}-hole-{hole_index}-offset-{hole_vertex_index}-{side}-{distance:g}",
                                    Point(midpoint.x + sign * nx * distance,
                                          midpoint.y + sign * ny * distance),
                                )
    return points


def _geos_hits(records: dict[int, dict[str, Any]], feature_ids: list[int],
               point: Point) -> tuple[list[tuple[int, int]], list[int]]:
    matches: list[tuple[int, int]] = []
    boundaries: list[int] = []
    for feature_index in feature_ids:
        row = records.get(feature_index)
        if not row or not row["topologyAccepted"]:
            continue
        geometry = row["geometry"]
        if not geometry.bounds[0] - 1e-12 <= point.x <= geometry.bounds[2] + 1e-12 \
                or not geometry.bounds[1] - 1e-12 <= point.y <= geometry.bounds[3] + 1e-12:
            continue
        if geometry.boundary.distance(point) <= 1e-12:
            boundaries.append(feature_index)
        elif geometry.contains(point):
            matches.append((feature_index, row["ecoId"]))
    return matches, boundaries


def _expected(records: dict[int, dict[str, Any]], candidates: list[int],
              point: Point) -> dict[str, Any]:
    for feature_index in candidates:
        row = records.get(feature_index)
        if not row or not row["topologyAccepted"]:
            continue
        bounds = row["bounds"]
        if not bounds[0] - 1e-12 <= point.x <= bounds[2] + 1e-12 \
                or not bounds[1] - 1e-12 <= point.y <= bounds[3] + 1e-12:
            continue
        if row["antimeridian"]:
            return {"status": "unresolved", "reason": "antimeridian_geometry_requires_unwrap"}
        if row["recordBytes"] > 134217728:
            return {"status": "unresolved", "reason": "geometry_record_byte_budget_exceeded"}
        if row["pointCount"] > 2000000:
            return {"status": "unresolved", "reason": "geometry_decoded_point_budget_exceeded"}
    matches, boundaries = _geos_hits(records, candidates, point)
    if boundaries or len(matches) > 1:
        return {"status": "ambiguous", "reason": "point_on_ecoregion_boundary" if boundaries
                else "multiple_ecoregion_matches"}
    if not matches:
        return {"status": "no_match"}
    return {"status": "resolved", "featureIndex": matches[0][0], "ecoId": matches[0][1]}


def build_corpus(index: dict[str, Any], records: dict[int, dict[str, Any]],
                 random_count: int = 256, seed: int = 20261217,
                 vertex_limit: int = 32) -> dict[str, Any]:
    _validate_coarse_index(index)
    feature_ids = sorted(i for i, row in records.items() if row["topologyAccepted"])

    raw_points: list[tuple[str, float, float, int | None]] = [
        (label, longitude, latitude, expected_eco_id)
        for label, longitude, latitude, expected_eco_id in ANCHOR_POINTS
    ]
    for feature_index in feature_ids:
        raw_points.extend(
            (label, longitude, latitude, None)
            for label, longitude, latitude in _feature_points(
                feature_index, records[feature_index]["geometry"], vertex_limit
            )
        )

    rng = random.Random(seed)
    for sample_index in range(random_count):
        if sample_index % 2 == 0 or not feature_ids:
            raw_points.append((
                f"deterministic-random-world-{sample_index}",
                rng.uniform(-180.0, 180.0),
                rng.uniform(-90.0, 90.0),
                None,
            ))
            continue
        feature_index = feature_ids[(sample_index // 2) % len(feature_ids)]
        bounds = records[feature_index]["bounds"]
        min_x, min_y, max_x, max_y = bounds
        if min_x == max_x or min_y == max_y:
            continue
        raw_points.append((
            f"deterministic-random-near-feature-{sample_index}-{feature_index}",
            rng.uniform(min_x, max_x),
            rng.uniform(min_y, max_y),
            None,
        ))

    seen: set[tuple[float, float]] = set()
    cases = []
    candidate_misses = []
    anchor_mismatches = []
    for label, longitude, latitude, anchor_expected_eco_id in raw_points:
        key = (round(longitude, 12), round(latitude, 12))
        if key in seen:
            continue
        seen.add(key)
        candidate_ids = candidates_at(index, longitude, latitude)
        expected = _expected(records, candidate_ids, Point(longitude, latitude))
        # Also evaluate the full GEOS set so a missing coarse candidate is visible.
        full_point = Point(longitude, latitude)
        full_expected = _expected(records, feature_ids, full_point)
        full_matches, full_boundaries = _geos_hits(records, feature_ids, full_point)
        candidate_matches, candidate_boundaries = _geos_hits(records, candidate_ids, full_point)
        candidate_hit_ids = {feature_index for feature_index, _ in candidate_matches} \
            | set(candidate_boundaries)
        full_hit_ids = {feature_index for feature_index, _ in full_matches} | set(full_boundaries)
        missing_hits = sorted(full_hit_ids - candidate_hit_ids)
        # A coarse-index omission can also hide a fail-closed condition (for
        # example, an oversized record whose bbox covers the query) without
        # producing a geometric hit. Compare the complete expected outcomes.
        candidate_divergence = expected != full_expected
        if missing_hits or candidate_divergence:
            candidate_misses.append({
                "label": label, "longitude": longitude, "latitude": latitude,
                "missingFeatureIndices": missing_hits,
                "candidateExpected": expected,
                "fullGeosExpected": full_expected,
            })
        case = {
            "label": label,
            "longitude": longitude,
            "latitude": latitude,
            "candidateFeatureIndices": candidate_ids,
            "expected": expected,
            "fullGeosExpected": full_expected,
        }
        if anchor_expected_eco_id is not None:
            case["anchorExpectedEcoId"] = anchor_expected_eco_id
            if expected.get("status") != "resolved" or expected.get("ecoId") != anchor_expected_eco_id:
                anchor_mismatches.append({
                    "label": label,
                    "expectedEcoId": anchor_expected_eco_id,
                    "geosExpected": expected,
                })
        cases.append(case)

    return {
        "format": "earthng-ecoregion-geos-query-corpus",
        "version": 1,
        "seed": seed,
        "sourceSha256": index["source"]["sha256"],
        "boundsEncoding": "earthng-picodegree-v1",
        "geometryCases": len(cases),
        "candidateMisses": candidate_misses,
        "anchorMismatches": anchor_mismatches,
        "cases": cases,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", type=Path, required=True)
    parser.add_argument("--index-manifest", type=Path, required=True)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--geometry-manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--random-count", type=int, default=256)
    parser.add_argument("--seed", type=int, default=20261217)
    parser.add_argument("--vertex-limit", type=int, default=32)
    args = parser.parse_args()
    if args.random_count < 0 or args.vertex_limit < 1:
        parser.error("--random-count must be nonnegative and --vertex-limit positive")
    try:
        index_raw = args.index.read_bytes()
        index_manifest = json.loads(args.index_manifest.read_text(encoding="utf-8"))
        index = json.loads(index_raw)
        _validate_coarse_index(index, index_manifest)
        if (len(index_raw) != index_manifest["indexBytes"]
                or hashlib.sha256(index_raw).hexdigest() != index_manifest.get("indexSha256")):
            raise ValueError("coarse index bytes do not match index sidecar manifest")
        manifest = json.loads(args.geometry_manifest.read_text(encoding="utf-8"))
        if index.get("source", {}).get("sha256") != manifest.get("source", {}).get("sha256") \
                or index_manifest.get("sourceSha256") != manifest.get("source", {}).get("sha256"):
            raise ValueError("index and geometry source fingerprints differ")
        records = _load_records(args.geometry, manifest)
        # Index and geometry are separate files but one source snapshot. Verify
        # their per-feature identity and exact quantized bounds before any query
        # corpus is assembled; the matching source SHA alone is not enough.
        for feature in index["features"]:
            feature_index = feature["i"]
            eco_id = feature["eco"]
            geometry_record = records.get(feature_index)
            if eco_id == 0:
                if geometry_record is not None:
                    raise ValueError("sentinel ECO_ID 0 unexpectedly has a geometry record")
                continue
            if geometry_record is None:
                raise ValueError("non-sentinel index feature is missing from geometry artifact")
            if geometry_record["ecoId"] != eco_id:
                raise ValueError("index and geometry ECO_ID values differ for a feature")
            if list(geometry_record["bounds"]) != feature["b"]:
                raise ValueError("index and geometry quantized bounds differ for a feature")
        if len(records) != sum(1 for feature in index["features"] if feature["eco"] != 0):
            raise ValueError("index and geometry feature directories have different coverage")
        corpus = build_corpus(index, records, args.random_count, args.seed,
                              args.vertex_limit)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(corpus, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({
            "output": str(args.output),
            "cases": corpus["geometryCases"],
            "candidate_misses": len(corpus["candidateMisses"]),
            "anchor_mismatches": len(corpus["anchorMismatches"]),
            "source_sha256": corpus["sourceSha256"],
        }, indent=2))
        return 0 if not corpus["candidateMisses"] and not corpus["anchorMismatches"] else 2
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
