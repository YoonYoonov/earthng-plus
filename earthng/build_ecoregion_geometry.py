#!/usr/bin/env python3
"""Stream-audit RESOLVE GeoJSON against the integer geometry codec.

This is a build-time diagnostic. It does not repair geometries or publish a
runtime payload. It retains at most one GeoJSON feature and its encoded record.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from json import JSONDecodeError, JSONDecoder
from pathlib import Path
from typing import BinaryIO, Iterator

from shapely.geometry import shape
from shapely.validation import explain_validity

from ecoregion_geometry_codec import encode_feature_record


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
        "failures": [],
    }
    with path.open("rb") as stream:
        for index, feature in enumerate(iter_feature_collection(stream, chunk_size)):
            report["features"] += 1
            properties = feature.get("properties") or {}
            eco_id = properties.get("ECO_ID")
            if eco_id is None:
                report["failures"].append({
                    "feature_index": index,
                    "eco_id": None,
                    "error": "missing ECO_ID",
                })
                report["encoding_failures"] += 1
                continue
            if int(eco_id) == 0:
                report["sentinel_features_excluded"] += 1
                continue
            report["terrestrial_features"] += 1
            geometry_data = feature.get("geometry")
            if not isinstance(geometry_data, dict):
                report["failures"].append({
                    "feature_index": index,
                    "eco_id": int(eco_id),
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
                record = encode_feature_record(index, int(eco_id), geometry_data)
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
    report["failures"].sort(key=lambda row: row["feature_index"])
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="RESOLVE FeatureCollection GeoJSON")
    parser.add_argument("--report", type=Path, help="optional JSON report output")
    parser.add_argument("--chunk-size", type=int, default=1024 * 1024)
    args = parser.parse_args()
    if args.chunk_size < 1:
        parser.error("--chunk-size must be positive")
    report = audit_source(args.source, args.chunk_size)
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.report:
        args.report.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0 if report["encoding_failures"] == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
