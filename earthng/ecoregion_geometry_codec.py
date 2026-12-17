"""Deterministic integer-coordinate codec for offline RESOLVE geometry artifacts.

This module is a build-time prototype. It does not repair or simplify geometry.
"""
from __future__ import annotations

import math
import struct
from typing import Any

# Picodegree scale (1e-12 degree); absolute coordinates and deltas stay below LuaJIT's exact 2**53 integer limit.
COORDINATE_SCALE = 1_000_000_000_000
MAX_EXACT_INTEGER = 2**53
_RECORD_HEADER = struct.Struct(">I H d d d d I")


def _varuint(value: int) -> bytes:
    if value < 0:
        raise ValueError("varuint cannot encode negative values")
    out = bytearray()
    while value >= 0x80:
        out.append((value & 0x7F) | 0x80)
        value >>= 7
    out.append(value)
    return bytes(out)


def _read_varuint(data: memoryview, offset: int) -> tuple[int, int]:
    value = 0
    shift = 0
    while True:
        if offset >= len(data) or shift > 63:
            raise ValueError("truncated or oversized varuint")
        byte = data[offset]
        offset += 1
        if shift == 63 and byte > 1:
            raise ValueError("oversized varuint")
        value |= (byte & 0x7F) << shift
        if byte < 0x80:
            return value, offset
        shift += 7


def _zigzag(value: int) -> int:
    return value * 2 if value >= 0 else (-value * 2) - 1


def _unzigzag(value: int) -> int:
    return value // 2 if value % 2 == 0 else -(value // 2) - 1


def _quantize(value: Any, low: float, high: float) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("coordinate must be a finite JSON number")
    if isinstance(value, int):
        if not low <= value <= high:
            raise ValueError(f"coordinate {value} outside [{low}, {high}]")
        number = float(value)
    else:
        if not math.isfinite(value):
            raise ValueError("coordinate must be finite")
        number = value
        if not low <= number <= high:
            raise ValueError(f"coordinate {number} outside [{low}, {high}]")
    result = int(round(number * COORDINATE_SCALE))
    if not -MAX_EXACT_INTEGER <= result <= MAX_EXACT_INTEGER:
        raise ValueError("quantized coordinate outside exact integer range")
    return result


def _encode_ring(ring: list[list[float]], allow_quantized_degeneracy: bool = False) -> bytes:
    if not isinstance(ring, list) or len(ring) < 4:
        raise ValueError("a linear ring must contain at least four coordinates")
    if tuple(ring[0][:2]) != tuple(ring[-1][:2]):
        raise ValueError("source linear ring is not closed")
    coords: list[tuple[int, int]] = []
    for pair in ring:
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise ValueError("only 2D longitude/latitude coordinates are supported")
        coords.append((
            _quantize(pair[0], -180.0, 180.0),
            _quantize(pair[1], -90.0, 90.0),
        ))
    if coords[0] != coords[-1]:
        raise ValueError("linear ring is not closed after coordinate quantization")
    if not allow_quantized_degeneracy:
        if any(coords[i] == coords[i - 1] for i in range(1, len(coords))):
            raise ValueError("coordinate quantization collapses a ring edge")
        if len(set(coords[:-1])) < 3:
            raise ValueError("coordinate quantization collapses a ring")
        signed_area = sum(
            coords[i - 1][0] * coords[i][1] - coords[i][0] * coords[i - 1][1]
            for i in range(1, len(coords))
        )
        if signed_area == 0:
            raise ValueError("coordinate quantization collapses ring area")
    out = bytearray(_varuint(len(coords)))
    previous_x = previous_y = 0
    for x, y in coords:
        out.extend(_varuint(_zigzag(x - previous_x)))
        out.extend(_varuint(_zigzag(y - previous_y)))
        previous_x, previous_y = x, y
    return bytes(out)


def encode_geometry(geometry: dict[str, Any], allow_quantized_degeneracy: bool = False) -> bytes:
    """Encode polygon/ring hierarchy using picodegree-rounded coordinates.

    This codec does not repair or simplify geometry. Coordinate quantization can
    still change topology, so callers must validate the decoded encoded geometry
    before treating it as queryable. The degeneracy opt-in is for audit-preserving
    artifact builds only; ordinary encoding remains strict by default.
    """
    kind = geometry.get("type")
    coordinates = geometry.get("coordinates")
    if kind == "Polygon":
        polygons = [coordinates]
    elif kind == "MultiPolygon":
        polygons = coordinates
    else:
        raise ValueError("only Polygon and MultiPolygon geometries are supported")
    if not isinstance(polygons, list) or not polygons:
        raise ValueError("geometry must contain at least one polygon")
    out = bytearray((1 if kind == "Polygon" else 2,))
    out.extend(_varuint(len(polygons)))
    for polygon in polygons:
        if not isinstance(polygon, list) or not polygon:
            raise ValueError("polygon must contain an exterior ring")
        out.extend(_varuint(len(polygon)))
        for ring in polygon:
            out.extend(_encode_ring(ring, allow_quantized_degeneracy))
    return bytes(out)


def decode_geometry(payload: bytes) -> dict[str, Any]:
    """Decode a payload to a GeoJSON-like geometry object."""
    data = memoryview(payload)
    if not data:
        raise ValueError("empty geometry payload")
    kind_code = data[0]
    if kind_code not in (1, 2):
        raise ValueError("unknown geometry type code")
    offset = 1
    polygon_count, offset = _read_varuint(data, offset)
    if polygon_count < 1 or polygon_count > 10_000_000:
        raise ValueError("invalid polygon count")
    polygons = []
    for _ in range(polygon_count):
        ring_count, offset = _read_varuint(data, offset)
        if ring_count < 1 or ring_count > 10_000_000:
            raise ValueError("invalid ring count")
        rings = []
        for _ in range(ring_count):
            point_count, offset = _read_varuint(data, offset)
            if point_count < 4 or point_count > 100_000_000:
                raise ValueError("invalid point count")
            points = []
            x = y = 0
            for _ in range(point_count):
                dx, offset = _read_varuint(data, offset)
                dy, offset = _read_varuint(data, offset)
                x += _unzigzag(dx)
                y += _unzigzag(dy)
                if not -MAX_EXACT_INTEGER <= x <= MAX_EXACT_INTEGER or not -MAX_EXACT_INTEGER <= y <= MAX_EXACT_INTEGER:
                    raise ValueError("decoded coordinate outside exact integer range")
                points.append([x / COORDINATE_SCALE, y / COORDINATE_SCALE])
            if points[0] != points[-1]:
                raise ValueError("decoded ring is not closed")
            rings.append(points)
        polygons.append(rings)
    if offset != len(data):
        raise ValueError("trailing bytes in geometry payload")
    if kind_code == 1:
        if len(polygons) != 1:
            raise ValueError("Polygon payload contains multiple polygons")
        return {"type": "Polygon", "coordinates": polygons[0]}
    return {"type": "MultiPolygon", "coordinates": polygons}


def quantized_geometry_bounds(geometry: dict[str, Any]) -> tuple[float, float, float, float]:
    """Return bounds of the exact integer coordinates that the codec stores."""
    kind = geometry.get("type")
    coordinates = geometry.get("coordinates")
    if kind == "Polygon":
        polygons = [coordinates]
    elif kind == "MultiPolygon":
        polygons = coordinates
    else:
        raise ValueError("only Polygon and MultiPolygon geometries are supported")
    if not isinstance(polygons, list) or not polygons:
        raise ValueError("geometry must contain at least one polygon")
    min_x = min_y = MAX_EXACT_INTEGER
    max_x = max_y = -MAX_EXACT_INTEGER
    for polygon in polygons:
        if not isinstance(polygon, list) or not polygon:
            raise ValueError("polygon must contain an exterior ring")
        for ring in polygon:
            if not isinstance(ring, list) or not ring:
                raise ValueError("ring must contain coordinates")
            for pair in ring:
                if not isinstance(pair, (list, tuple)) or len(pair) != 2:
                    raise ValueError("only 2D longitude/latitude coordinates are supported")
                x = _quantize(pair[0], -180.0, 180.0)
                y = _quantize(pair[1], -90.0, 90.0)
                min_x, min_y = min(min_x, x), min(min_y, y)
                max_x, max_y = max(max_x, x), max(max_y, y)
    return (min_x / COORDINATE_SCALE, min_y / COORDINATE_SCALE,
            max_x / COORDINATE_SCALE, max_y / COORDINATE_SCALE)


def encode_feature_record(feature_index: int, eco_id: int,
                          geometry: dict[str, Any],
                          allow_quantized_degeneracy: bool = False) -> bytes:
    if not 0 <= feature_index <= 0xFFFFFFFF:
        raise ValueError("feature index outside uint32 range")
    if not 0 <= eco_id <= 0xFFFF:
        raise ValueError("ECO_ID outside uint16 range")
    payload = encode_geometry(geometry, allow_quantized_degeneracy)
    bounds = quantized_geometry_bounds(geometry)
    return _RECORD_HEADER.pack(feature_index, eco_id, *bounds, len(payload)) + payload


def decode_feature_record(record: bytes) -> dict[str, Any]:
    if len(record) < _RECORD_HEADER.size:
        raise ValueError("truncated feature record header")
    feature_index, eco_id, min_lon, min_lat, max_lon, max_lat, payload_len = (
        _RECORD_HEADER.unpack_from(record)
    )
    payload = record[_RECORD_HEADER.size:]
    if payload_len != len(payload):
        raise ValueError("feature record payload length mismatch")
    return {
        "feature_index": feature_index,
        "eco_id": eco_id,
        "bounds": [min_lon, min_lat, max_lon, max_lat],
        "geometry": decode_geometry(payload),
    }
