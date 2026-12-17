#!/usr/bin/env python3
"""Stream-audit RESOLVE GeoJSON against the integer geometry codec.

This is a build-time diagnostic. It does not repair geometries or publish a
runtime payload. It retains at most one GeoJSON feature and its encoded record.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import struct
from collections import Counter
from json import JSONDecodeError, JSONDecoder
from pathlib import Path
from typing import BinaryIO, Iterator

from shapely.geometry import shape
from shapely.validation import explain_validity

from ecoregion_geometry_codec import decode_feature_record, encode_feature_record, quantized_geometry_bounds


class _JSONStream:
    def __init__(self, stream: BinaryIO, chunk_size: int = 1024 * 1024):
        self.stream = stream
        self.chunk_size = chunk_size
        self.decoder = JSONDecoder()
        self.buffer = ""
        self.position = 0
        self.eof = False

    def _fill(self) -> None:
        if self.position:
            self.buffer = self.buffer[self.position:]
            self.position = 0
        chunk = self.stream.read(self.chunk_size)
        if chunk:
            self.buffer += chunk.decode("utf-8")
        else:
            self.eof = True

    def _available(self) -> bool:
        if self.position < len(self.buffer):
            return True
        if not self.eof:
            self._fill()
        return self.position < len(self.buffer)

    def skip_whitespace(self) -> None:
        while self._available() and self.buffer[self.position].isspace():
            self.position += 1

    def consume(self, expected: str) -> None:
        self.skip_whitespace()
        if not self._available() or self.buffer[self.position] != expected:
            got = "EOF" if not self._available() else repr(self.buffer[self.position])
            raise ValueError(f"expected {expected!r}, got {got}")
        self.position += 1

    def value(self):
        self.skip_whitespace()
        while True:
            try:
                result, end = self.decoder.raw_decode(self.buffer, self.position)
                self.position = end
                return result
            except JSONDecodeError:
                if self.eof:
                    raise
                self._fill()


def iter_feature_collection(stream: BinaryIO, chunk_size: int = 1024 * 1024) -> Iterator[dict]:
    """Yield Feature objects from a top-level GeoJSON FeatureCollection."""
    reader = _JSONStream(stream, chunk_size)
    reader.consume("{")
    found_features = False
    while True:
        reader.skip_whitespace()
        if reader._available() and reader.buffer[reader.position] == "}":
            reader.position += 1
            break
        key = reader.value()
        if not isinstance(key, str):
            raise ValueError("FeatureCollection object key must be a string")
        reader.consume(":")
        if key == "features":
            if found_features:
                raise ValueError("duplicate top-level features member")
            found_features = True
            reader.consume("[")
            reader.skip_whitespace()
            if reader._available() and reader.buffer[reader.position] == "]":
                reader.position += 1
            else:
                while True:
                    feature = reader.value()
                    if not isinstance(feature, dict) or feature.get("type") != "Feature":
                        raise ValueError("features array contains a non-Feature value")
                    yield feature
                    reader.skip_whitespace()
                    if not reader._available():
                        raise ValueError("unterminated features array")
                    delimiter = reader.buffer[reader.position]
                    reader.position += 1
                    if delimiter == "]":
                        break
                    if delimiter != ",":
                        raise ValueError("expected comma or end of features array")
        else:
            reader.value()
        reader.skip_whitespace()
        if not reader._available():
            raise ValueError("unterminated FeatureCollection object")
        delimiter = reader.buffer[reader.position]
        reader.position += 1
        if delimiter == "}":
            break
        if delimiter != ",":
            raise ValueError("expected comma or end of FeatureCollection object")
    if not found_features:
        raise ValueError("top-level GeoJSON object has no features array")
    reader.skip_whitespace()
    if reader._available():
        raise ValueError("trailing data after FeatureCollection")


def has_antimeridian_edge(geometry) -> bool:
    """Return whether any encoded ring uses a longitude jump over 180 degrees."""
    polygons = list(geometry.geoms) if geometry.geom_type == "MultiPolygon" else [geometry]
    for polygon in polygons:
        rings = [polygon.exterior, *polygon.interiors]
        for ring in rings:
            coordinates = list(ring.coords)
            if any(abs(coordinates[i][0] - coordinates[i - 1][0]) > 180.0
                   for i in range(1, len(coordinates))):
                return True
    return False


def source_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def audit_source(path: Path, chunk_size: int = 1024 * 1024) -> dict:
    report = {
        "source": str(path),
        "source_sha256": source_sha256(path),
        "features": 0,
        "terrestrial_features": 0,
        "sentinel_features_excluded": 0,
        "source_valid": 0,
        "source_invalid": 0,
        "encoded_successfully": 0,
        "encoding_failures": 0,
        "encoded_record_bytes": 0,
        "largest_record_bytes": 0,
        "geometry_types": Counter(),
        "invalidity_reasons": Counter(),
        "quantized_topology_invalid_count": 0,
        "quantization_topology_regression_count": 0,
        "quantized_invalidity_reasons": Counter(),
        "failures": [],
    }
    with path.open("rb") as stream:
        for index, feature in enumerate(iter_feature_collection(stream, chunk_size)):
            report["features"] += 1
            if not isinstance(feature, dict) or feature.get("type") != "Feature":
                report["failures"].append({
                    "feature_index": index,
                    "eco_id": None,
                    "error": "feature entry is not a GeoJSON Feature object",
                })
                report["encoding_failures"] += 1
                continue
            properties = feature.get("properties")
            if not isinstance(properties, dict):
                report["failures"].append({
                    "feature_index": index,
                    "eco_id": None,
                    "error": "feature properties must be an object",
                })
                report["encoding_failures"] += 1
                continue
            try:
                eco_id = _parse_eco_id(properties.get("ECO_ID"), index)
            except (ValueError, TypeError, OverflowError) as exc:
                report["failures"].append({
                    "feature_index": index,
                    "eco_id": properties.get("ECO_ID"),
                    "error": str(exc),
                })
                report["encoding_failures"] += 1
                continue
            if eco_id == 0:
                report["sentinel_features_excluded"] += 1
                continue
            report["terrestrial_features"] += 1
            geometry_data = feature.get("geometry")
            if not isinstance(geometry_data, dict):
                report["failures"].append({
                    "feature_index": index,
                    "eco_id": eco_id,
                    "error": "missing or invalid geometry object",
                })
                report["encoding_failures"] += 1
                continue
            geometry_type = geometry_data.get("type", "missing")
            report["geometry_types"][geometry_type] += 1
            try:
                geom = shape(geometry_data)
                if geom.is_valid:
                    report["source_valid"] += 1
                else:
                    report["source_invalid"] += 1
                    reason = explain_validity(geom).split("[", 1)[0]
                    report["invalidity_reasons"][reason] += 1
                record = encode_feature_record(
                    index, eco_id, geometry_data,
                    allow_quantized_degeneracy=True,
                )
                quantized_geometry = shape(decode_feature_record(record)["geometry"])
                quantized_valid = bool(not quantized_geometry.is_empty and quantized_geometry.is_valid)
                if not quantized_valid:
                    report["quantized_topology_invalid_count"] += 1
                    if geom.is_valid:
                        report["quantization_topology_regression_count"] += 1
                    quantized_reason = (
                        "quantization_collapsed_to_empty_geometry"
                        if quantized_geometry.is_empty else explain_validity(quantized_geometry)
                    )
                    report["quantized_invalidity_reasons"][quantized_reason.split("[", 1)[0]] += 1
            except Exception as exc:
                report["encoding_failures"] += 1
                report["failures"].append({
                    "feature_index": index,
                    "eco_id": int(eco_id),
                    "error": f"{type(exc).__name__}: {exc}",
                })
                continue
            report["encoded_successfully"] += 1
            record_size = len(record)
            report["encoded_record_bytes"] += record_size
            report["largest_record_bytes"] = max(report["largest_record_bytes"], record_size)
    report["geometry_types"] = dict(sorted(report["geometry_types"].items()))
    report["invalidity_reasons"] = dict(sorted(report["invalidity_reasons"].items()))
    report["quantized_invalidity_reasons"] = dict(
        sorted(report["quantized_invalidity_reasons"].items())
    )
    report["failures"].sort(key=lambda row: row["feature_index"])
    return report


_ARTIFACT_HEADER = struct.Struct(">4sHI32s")
_ARTIFACT_MAGIC = b"EGR1"
_ARTIFACT_VERSION = 1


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


def build_artifact(source: Path, output_dir: Path, chunk_size: int = 1024 * 1024) -> dict:
    """Write a versioned stream of original terrestrial geometry records.

    Source-invalid, quantization-invalid, and antimeridian-crossing geometries
    are retained in the derived coordinate representation but explicitly marked
    non-queryable. No repair or simplification is performed. A runtime resolver
    must ignore non-queryable records.
    """
    if chunk_size < 1:
        raise ValueError("chunk_size must be positive")
    source_digest = source_sha256(source)
    output_dir.mkdir(parents=True, exist_ok=True)
    geometry_path = output_dir / "resolve_2017.geometry.bin"
    manifest_path = output_dir / "resolve_2017.geometry.json"
    geometry_tmp = geometry_path.with_name(geometry_path.name + ".tmp")
    manifest_tmp = manifest_path.with_name(manifest_path.name + ".tmp")
    records = []
    invalid_count = 0
    antimeridian_count = 0
    quantized_topology_invalid_count = 0
    quantization_topology_regression_count = 0
    topology_rejected_count = 0
    sentinel_count = 0
    feature_count = 0
    record_count = 0
    try:
        with source.open("rb") as input_stream, geometry_tmp.open("wb") as output_stream:
            output_stream.write(_ARTIFACT_HEADER.pack(
                _ARTIFACT_MAGIC, _ARTIFACT_VERSION, 0, bytes.fromhex(source_digest)
            ))
            for index, feature in enumerate(iter_feature_collection(input_stream, chunk_size)):
                feature_count += 1
                if not isinstance(feature, dict) or feature.get("type") != "Feature":
                    raise ValueError(f"feature {index} is not a GeoJSON Feature object")
                properties = feature.get("properties")
                if not isinstance(properties, dict):
                    raise ValueError(f"feature {index} properties must be an object")
                if "ECO_ID" not in properties:
                    raise ValueError(f"feature {index} has invalid ECO_ID")
                eco_id = _parse_eco_id(properties["ECO_ID"], index)
                if eco_id == 0:
                    sentinel_count += 1
                    continue
                geometry_data = feature.get("geometry")
                if not isinstance(geometry_data, dict):
                    raise ValueError(f"feature {index} has no geometry object")
                geom = shape(geometry_data)
                if geom.is_empty:
                    raise ValueError(f"feature {index} has empty geometry")
                valid = bool(geom.is_valid)
                reason = None
                if not valid:
                    invalid_count += 1
                    reason = explain_validity(geom)
                source_crosses_antimeridian = has_antimeridian_edge(geom)
                record = encode_feature_record(
                    index, eco_id, geometry_data,
                    allow_quantized_degeneracy=True,
                )
                quantized_geometry = shape(decode_feature_record(record)["geometry"])
                crosses_antimeridian = has_antimeridian_edge(quantized_geometry)
                if source_crosses_antimeridian or crosses_antimeridian:
                    antimeridian_count += 1
                quantized_valid = bool(
                    not quantized_geometry.is_empty and quantized_geometry.is_valid
                )
                quantized_reason = None
                if not quantized_valid:
                    quantized_topology_invalid_count += 1
                    if valid:
                        quantization_topology_regression_count += 1
                    quantized_reason = (
                        "quantization_collapsed_to_empty_geometry"
                        if quantized_geometry.is_empty else explain_validity(quantized_geometry)
                    )
                topology_accepted = (
                    valid and not source_crosses_antimeridian
                    and not crosses_antimeridian and quantized_valid
                )
                if not topology_accepted:
                    topology_rejected_count += 1
                topology_reason = reason
                if valid and (source_crosses_antimeridian or crosses_antimeridian):
                    topology_reason = "antimeridian_unwrap_required"
                elif valid and not quantized_valid:
                    topology_reason = "quantization_topology_invalid"
                offset = output_stream.tell()
                output_stream.write(record)
                records.append({
                    "featureIndex": index,
                    "ecoId": eco_id,
                    "ecoName": properties.get("ECO_NAME"),
                    "biomeName": properties.get("BIOME_NAME"),
                    "realm": properties.get("REALM"),
                    "offset": offset,
                    "length": len(record),
                    "bounds": list(quantized_geometry_bounds(geometry_data)),
                    "sourceValid": valid,
                    "quantizedTopologyValid": quantized_valid,
                    "quantizedTopologyReason": quantized_reason,
                    "sourceAntimeridianCrossing": source_crosses_antimeridian,
                    "antimeridianCrossing": crosses_antimeridian,
                    "topologyAccepted": topology_accepted,
                    "topologyReason": topology_reason,
                    "invalidityReason": reason,
                })
                record_count += 1
            output_stream.seek(0)
            output_stream.write(_ARTIFACT_HEADER.pack(
                _ARTIFACT_MAGIC, _ARTIFACT_VERSION, record_count, bytes.fromhex(source_digest)
            ))
            output_stream.flush()
            os.fsync(output_stream.fileno())

        if source_sha256(source) != source_digest:
            raise ValueError('source GeoJSON changed while the artifact was being built')

        artifact_digest = hashlib.sha256()
        with geometry_tmp.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                artifact_digest.update(chunk)
        artifact_size = geometry_tmp.stat().st_size
        try:
            import shapely
            geometry_engine_version = getattr(shapely, "__version__", "unknown")
        except Exception:
            geometry_engine_version = "unknown"
        manifest = {
            "format": "earthng-resolve-exact-geometry",
            "formatVersion": _ARTIFACT_VERSION,
            "geometryFile": geometry_path.name,
            "geometryFileBytes": artifact_size,
            "geometryFileSha256": artifact_digest.hexdigest(),
            "recordHeader": {
                "magic": _ARTIFACT_MAGIC.decode("ascii"),
                "version": _ARTIFACT_VERSION,
                "byteOrder": "big",
                "headerBytes": _ARTIFACT_HEADER.size,
                "fields": ["magic:4s", "version:uint16", "recordCount:uint32", "sourceSha256:bytes32"],
            },
            "recordEncoding": "earthng-ecoregion-feature-record-v1",
            "boundsEncoding": "earthng-picodegree-v1",
            "topologyPolicy": "source-and-quantized-valid-non-antimeridian-v1",
            "source": {
                "name": "RESOLVE Ecoregions 2017",
                "version": "2017",
                "sha256": source_digest,
                "license": "CC BY 4.0",
                "attribution": "RESOLVE Ecoregions 2017 (c) RESOLVE; Dinerstein et al. (2017). CC BY 4.0.",
                "citation": "Dinerstein, E. et al. (2017). An Ecoregion-Based Approach to Protecting Half the Terrestrial Realm. BioScience 67(6), 534-545. doi:10.1093/biosci/bix014.",
                "crs": "EPSG:4326",
                "geometryModified": True,
                "geometryTransformation": "2D longitude/latitude coordinates rounded to 1e-12 degrees for deterministic integer encoding",
                "geometrySimplified": False,
                "geometryRepaired": False,
            },
            "builder": {
                "name": "earthng/build_ecoregion_geometry.py",
                "version": 1,
                "geometryEngine": "Shapely",
                "geometryEngineVersion": geometry_engine_version,
                "coordinateScale": 1000000000000,
                "topologyPolicy": "picodegree-quantized coordinates; ring hierarchy retained; no simplification or repair; rejected topologies retained but non-queryable",
            },
            "stats": {
                "sourceFeatureCount": feature_count,
                "terrestrialRecordCount": record_count,
                "sentinelFeatureCountExcluded": sentinel_count,
                "invalidSourceGeometryCount": invalid_count,
                "quantizedTopologyInvalidCount": quantized_topology_invalid_count,
                "quantizationTopologyRegressionCount": quantization_topology_regression_count,
                "topologyAcceptedRecordCount": record_count - topology_rejected_count,
                "topologyRejectedRecordCount": topology_rejected_count,
                "antimeridianGeometryCount": antimeridian_count,
            },
            "records": records,
        }
        manifest_tmp.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(geometry_tmp, geometry_path)
        os.replace(manifest_tmp, manifest_path)
    except Exception:
        for temporary in (geometry_tmp, manifest_tmp):
            try:
                temporary.unlink()
            except FileNotFoundError:
                pass
        raise
    return {
        "geometry_file": str(geometry_path),
        "manifest_file": str(manifest_path),
        "geometry_file_bytes": artifact_size,
        "geometry_file_sha256": artifact_digest.hexdigest(),
        **manifest["stats"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="RESOLVE FeatureCollection GeoJSON")
    parser.add_argument("--report", type=Path, help="optional JSON audit report output")
    parser.add_argument("--output-dir", type=Path,
                        help="optional directory for versioned geometry binary and manifest")
    parser.add_argument("--chunk-size", type=int, default=1024 * 1024)
    args = parser.parse_args()
    if args.chunk_size < 1:
        parser.error("--chunk-size must be positive")
    try:
        if args.output_dir:
            result = build_artifact(args.source, args.output_dir, args.chunk_size)
            rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
            print(rendered, end="")
            return 0
        report = audit_source(args.source, args.chunk_size)
        rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
        if args.report:
            args.report.write_text(rendered, encoding="utf-8")
        print(rendered, end="")
        return 0 if report["encoding_failures"] == 0 else 2
    except (OSError, ValueError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
