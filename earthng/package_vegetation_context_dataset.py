#!/usr/bin/env python3
"""Validate and package preclassified evidence-gated vegetation context tiles.

This tool does not read coordinates, perform GIS operations, classify habitat,
infer ecological context, repair data, or download source datasets. It accepts
already-derived tile records and checks that every value is backed by explicit
provenance before writing a deterministic compact JSON shard and sidecar hash.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sys
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 1
MANIFEST_FORMAT = "earthng-vegetation-context-dataset-manifest"
MAX_SAFE_INTEGER = 2**53 - 1
REQUIRED_VALUE_KEYS = {"communityKey", "habitatKey", "landUseKey"}
OPTIONAL_VALUE_TO_EVIDENCE = {
    "hydrologyKey": "hydrology",
    "substrateKey": "substrate",
    "elevationBand": "elevation",
    "wetnessClass": "wetness",
}
BASE_EVIDENCE = {"community", "habitat", "landUse"}
EVIDENCE_FIELDS = {
    "value", "sourceId", "dataset", "version", "featureId", "confidence", "resolutionM"
}
ROOT_FIELDS = {"schemaVersion", "dataset", "provider", "tileSizeM", "tiles"}
TILE_FIELDS = {"values", "evidence"}
DATASET_IDENTITY_FIELDS = {"id", "version"}
TILE_KEY_PATTERN = re.compile(
    r"^(0|[1-9][0-9]*|-[1-9][0-9]*)_(0|[1-9][0-9]*|-[1-9][0-9]*)$"
)

HYDROLOGY_HABITATS = {
    "white_water_varzea", "black_water_igapo", "wetland", "seasonal_wetland",
    "riparian", "riparian_woodland", "wadi_corridor", "vernal_pool",
}
SUBSTRATE_HABITATS = {
    "white_sand_campina", "limestone_forest", "salt_desert_shrub",
    "gravel_rock_desert", "sand_desert", "saline_basin", "fynbos_heath",
    "renosterveld", "strandveld", "succulent_karoo_transition", "kwongan_heath",
    "saline_woodland_transition", "sclerophyllous_woodland", "matorral_scrub",
}
ELEVATION_HABITATS = {
    "montane_transition", "southwest_montane_transition",
    "montane_volcanic_transition", "subalpine_conifer_forest",
    "montane_shrub_woodland", "coastal_mountain_transition", "andean_transition",
}


def _object_without_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON object key: {key!r}")
        result[key] = value
    return result


def _reject_json_constant(value: str) -> None:
    raise ValueError(f"non-standard JSON numeric constant is not allowed: {value}")


def _non_empty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _finite_number(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    if isinstance(value, int):
        return abs(value) <= MAX_SAFE_INTEGER
    return math.isfinite(value)


def _strict_object(value: Any, expected_fields: set[str], label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be a JSON object")
    missing = expected_fields - value.keys()
    extra = value.keys() - expected_fields
    if missing:
        raise ValueError(f"{label} is missing fields: {', '.join(sorted(missing))}")
    if extra:
        raise ValueError(f"{label} has unsupported fields: {', '.join(sorted(extra))}")
    return value


def _parse_tile_key(value: Any) -> tuple[int, int]:
    if not isinstance(value, str) or not TILE_KEY_PATTERN.fullmatch(value):
        raise ValueError(f"tile key is not canonical i_j integer syntax: {value!r}")
    i_text, j_text = value.split("_", 1)
    i, j = int(i_text), int(j_text)
    if abs(i) > MAX_SAFE_INTEGER or abs(j) > MAX_SAFE_INTEGER:
        raise ValueError(f"tile key exceeds exact Lua integer range: {value!r}")
    if str(i) != i_text or str(j) != j_text:
        raise ValueError(f"tile key is not canonical: {value!r}")
    return i, j


def _required_dimensions(habitat_key: str) -> set[str]:
    required = set(BASE_EVIDENCE)
    if habitat_key in HYDROLOGY_HABITATS:
        required.add("hydrology")
    if habitat_key in SUBSTRATE_HABITATS:
        required.add("substrate")
    if habitat_key in ELEVATION_HABITATS:
        required.add("elevation")
    return required


def _validate_evidence(record: Any, expected_value: str, label: str) -> dict[str, Any]:
    item = _strict_object(record, EVIDENCE_FIELDS, label)
    if not _non_empty_string(item["value"]) or item["value"] != expected_value:
        raise ValueError(f"{label}.value does not exactly match its context value")
    for field in ("sourceId", "dataset", "version", "featureId"):
        if not _non_empty_string(item[field]):
            raise ValueError(f"{label}.{field} must be a non-empty string")
    confidence = item["confidence"]
    if (not _finite_number(confidence) or confidence < 0.80 or confidence > 1.0):
        raise ValueError(f"{label}.confidence must be a finite number in [0.80, 1.0]")
    resolution = item["resolutionM"]
    if not _finite_number(resolution) or resolution <= 0:
        raise ValueError(f"{label}.resolutionM must be a finite positive number")
    return item


def validate_dataset(dataset: Any) -> dict[str, Any]:
    root = _strict_object(dataset, ROOT_FIELDS, "dataset")
    if isinstance(root["schemaVersion"], bool) or root["schemaVersion"] != SCHEMA_VERSION:
        raise ValueError(f"schemaVersion must equal {SCHEMA_VERSION}")
    identity = _strict_object(root["dataset"], DATASET_IDENTITY_FIELDS, "dataset.dataset")
    provider = _strict_object(root["provider"], DATASET_IDENTITY_FIELDS, "dataset.provider")
    for label, item in (("dataset.dataset", identity), ("dataset.provider", provider)):
        for field in ("id", "version"):
            if not _non_empty_string(item[field]):
                raise ValueError(f"{label}.{field} must be a non-empty string")

    tile_size = root["tileSizeM"]
    if not _finite_number(tile_size) or tile_size <= 0:
        raise ValueError("tileSizeM must be a finite positive number")
    tiles = root["tiles"]
    if not isinstance(tiles, dict):
        raise ValueError("tiles must be a JSON object")

    normalized_tiles: dict[str, Any] = {}
    for tile_key in sorted(tiles):
        _parse_tile_key(tile_key)
        tile = _strict_object(tiles[tile_key], TILE_FIELDS, f"tiles[{tile_key!r}]")
        values = tile["values"]
        if not isinstance(values, dict):
            raise ValueError(f"tiles[{tile_key!r}].values must be an object")
        allowed_value_keys = REQUIRED_VALUE_KEYS | set(OPTIONAL_VALUE_TO_EVIDENCE)
        extra_values = values.keys() - allowed_value_keys
        if extra_values:
            raise ValueError(
                f"tiles[{tile_key!r}].values has unsupported fields: {', '.join(sorted(extra_values))}"
            )
        for field in REQUIRED_VALUE_KEYS:
            if not _non_empty_string(values.get(field)):
                raise ValueError(f"tiles[{tile_key!r}].values.{field} is required")
        for field in OPTIONAL_VALUE_TO_EVIDENCE:
            if field in values and not _non_empty_string(values[field]):
                raise ValueError(f"tiles[{tile_key!r}].values.{field} must be non-empty when supplied")

        habitat = values["habitatKey"]
        required = _required_dimensions(habitat)
        expected_values = {
            "community": values["communityKey"],
            "habitat": values["habitatKey"],
            "landUse": values["landUseKey"],
        }
        for value_field, evidence_field in OPTIONAL_VALUE_TO_EVIDENCE.items():
            if value_field in values:
                expected_values[evidence_field] = values[value_field]

        evidence = tile["evidence"]
        if not isinstance(evidence, dict):
            raise ValueError(f"tiles[{tile_key!r}].evidence must be an object")
        extra_evidence = evidence.keys() - set(expected_values)
        if extra_evidence:
            raise ValueError(
                f"tiles[{tile_key!r}].evidence has unsupported or unpaired dimensions: "
                f"{', '.join(sorted(extra_evidence))}"
            )
        for dimension in sorted(required | set(expected_values)):
            expected_value = expected_values.get(dimension)
            record = evidence.get(dimension)
            if expected_value is None:
                raise ValueError(f"tiles[{tile_key!r}] evidence {dimension!r} has no matching value")
            if record is None:
                raise ValueError(f"tiles[{tile_key!r}] is missing required evidence {dimension!r}")
            _validate_evidence(record, expected_value, f"tiles[{tile_key!r}].evidence.{dimension}")

        if not required.issubset(evidence.keys()):
            missing = required - evidence.keys()
            raise ValueError(
                f"tiles[{tile_key!r}] is missing required evidence: {', '.join(sorted(missing))}"
            )

        normalized_tiles[tile_key] = {
            "values": {key: values[key] for key in sorted(values)},
            "evidence": {key: evidence[key] for key in sorted(evidence)},
        }

    return {
        "schemaVersion": SCHEMA_VERSION,
        "dataset": {"id": identity["id"], "version": identity["version"]},
        "provider": {"id": provider["id"], "version": provider["version"]},
        "tileSizeM": tile_size,
        "tiles": normalized_tiles,
    }


def package_dataset(source_path: Path, output_path: Path) -> dict[str, Any]:
    raw = source_path.read_bytes()
    source_digest = hashlib.sha256(raw).hexdigest()
    parsed = json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=_object_without_duplicate_keys,
        parse_constant=_reject_json_constant,
    )
    normalized = validate_dataset(parsed)
    payload = (json.dumps(
        normalized, sort_keys=True, separators=(",", ":"),
        ensure_ascii=False, allow_nan=False,
    ) + "\n").encode("utf-8")
    artifact_digest = hashlib.sha256(payload).hexdigest()
    manifest = {
        "format": MANIFEST_FORMAT,
        "version": 1,
        "artifactFile": output_path.name,
        "artifactBytes": len(payload),
        "artifactSha256": artifact_digest,
        "sourceSha256": source_digest,
        "schemaVersion": SCHEMA_VERSION,
        "dataset": normalized["dataset"],
        "provider": normalized["provider"],
        "tileSizeM": normalized["tileSizeM"],
        "tileCount": len(normalized["tiles"]),
    }
    manifest_path = output_path.with_name(output_path.name + ".manifest.json")
    artifact_tmp = output_path.with_name(output_path.name + ".tmp")
    manifest_tmp = manifest_path.with_name(manifest_path.name + ".tmp")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with artifact_tmp.open("wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        with manifest_tmp.open("w", encoding="utf-8", newline="\n") as stream:
            json.dump(manifest, stream, indent=2, ensure_ascii=False, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(artifact_tmp, output_path)
        os.replace(manifest_tmp, manifest_path)
    except Exception:
        for temporary in (artifact_tmp, manifest_tmp):
            try:
                temporary.unlink()
            except FileNotFoundError:
                pass
        raise
    return {
        "artifact_file": str(output_path),
        "manifest_file": str(manifest_path),
        "artifact_bytes": len(payload),
        "artifact_sha256": artifact_digest,
        "source_sha256": source_digest,
        "tile_count": len(normalized["tiles"]),
        "dataset_id": normalized["dataset"]["id"],
        "dataset_version": normalized["dataset"]["version"],
        "provider_id": normalized["provider"]["id"],
        "provider_version": normalized["provider"]["version"],
        "tile_size_m": normalized["tileSizeM"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="preclassified JSON tile dataset")
    parser.add_argument("--output", type=Path, required=True, help="compact JSON shard output")
    args = parser.parse_args()
    try:
        result = package_dataset(args.source, args.output)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
