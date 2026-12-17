#!/usr/bin/env python3
"""Package WorldCover tile observations beside RESOLVE tile intersections.

This deliberately does not distribute tile-wide land-cover fractions among
individual ecoregions. That requires intersection-clipped raster sampling.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any


def _read_json(path: Path, label: str) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read {label}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be a JSON object")
    return value


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _finite(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{label} must be a finite number")
    return float(value)


def _integer(value: Any, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{label} must be an integer")
    return value


def _tile_key(record: dict, label: str) -> tuple[int, int]:
    tile = record.get("tile")
    if not isinstance(tile, dict):
        raise ValueError(f"{label}.tile must be an object")
    return (_integer(tile.get("i"), f"{label}.tile.i"),
            _integer(tile.get("j"), f"{label}.tile.j"))


def _schema_one(doc: dict, provider_id: str, label: str):
    version = doc.get("schemaVersion")
    provider = doc.get("provider")
    if isinstance(version, bool) or version != 1 or not isinstance(provider, dict) or provider.get("id") != provider_id:
        raise ValueError(f"unsupported {label} schema/provider")


def _validate_worldcover(doc: dict) -> dict[tuple[int, int], dict]:
    _schema_one(doc, "esa-worldcover-tile-summary", "WorldCover tile summary")
    source = doc.get("source")
    if not isinstance(source, dict) or source.get("id") != "esa-worldcover-2021-v200":
        raise ValueError("WorldCover source identity must be ESA WorldCover 2021 v200")
    files = source.get("files")
    if not isinstance(files, list) or not files:
        raise ValueError("WorldCover source files must be a non-empty list")
    for index, item in enumerate(files):
        if not isinstance(item, dict):
            raise ValueError(f"WorldCover source file {index} must be an object")
        digest = item.get("sha256")
        if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise ValueError(f"WorldCover source file {index} has an invalid SHA-256")
    tiles = doc.get("tiles")
    if not isinstance(tiles, list) or not tiles:
        raise ValueError("WorldCover summary must contain at least one tile")
    result = {}
    for index, row in enumerate(tiles):
        if not isinstance(row, dict):
            raise ValueError(f"WorldCover tile {index} must be an object")
        key = _tile_key(row, f"WorldCover tile {index}")
        if key in result:
            raise ValueError(f"duplicate WorldCover tile {key}")
        tile_size = row["tile"].get("tileSizeM")
        if tile_size != 500:
            raise ValueError(f"WorldCover tile {key} must have tileSizeM=500")
        coverage = _finite(row.get("validCoverage"), f"WorldCover tile {key} validCoverage")
        uncovered = _finite(row.get("uncoveredOrNoDataCoverage"), f"WorldCover tile {key} uncovered coverage")
        if not 0 <= coverage <= 1 or not 0 <= uncovered <= 1 or coverage + uncovered > 1.000001:
            raise ValueError(f"WorldCover tile {key} has inconsistent coverage fractions")
        classes = row.get("classes")
        if not isinstance(classes, dict):
            raise ValueError(f"WorldCover tile {key} classes must be an object")
        for code, values in classes.items():
            if not isinstance(values, dict):
                raise ValueError(f"WorldCover tile {key} class {code} must be an object")
            for field in ("fractionOfTile", "fractionOfValid"):
                fraction = _finite(values.get(field), f"WorldCover tile {key} class {code} {field}")
                if not 0 <= fraction <= 1:
                    raise ValueError(f"WorldCover tile {key} class {code} {field} outside [0,1]")
        result[key] = row
    return result


def _validate_resolve_join(doc: dict) -> dict[tuple[int, int], dict]:
    _schema_one(doc, "earthng-resolve-tile-intersection-join", "RESOLVE tile join")
    source = doc.get("sources", {}).get("resolveGeoJSON")
    digest = source.get("sha256") if isinstance(source, dict) else None
    if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        raise ValueError("RESOLVE tile join has an invalid source fingerprint")
    region = doc.get("region")
    if not isinstance(region, dict) or region.get("tileSizeM") != 500:
        raise ValueError("RESOLVE tile join must describe 500 m tiles")
    tiles = doc.get("tiles")
    if not isinstance(tiles, list) or not tiles:
        raise ValueError("RESOLVE tile join must contain at least one tile")
    result = {}
    for index, row in enumerate(tiles):
        if not isinstance(row, dict):
            raise ValueError(f"RESOLVE tile {index} must be an object")
        key = _tile_key(row, f"RESOLVE tile {index}")
        if key in result:
            raise ValueError(f"duplicate RESOLVE tile {key}")
        if row["tile"].get("tileSizeM") != 500:
            raise ValueError(f"RESOLVE tile {key} must have tileSizeM=500")
        area = _finite(row.get("tileAreaM2"), f"RESOLVE tile {key} area")
        if area <= 0:
            raise ValueError(f"RESOLVE tile {key} area must be positive")
        intersections = row.get("intersections")
        if not isinstance(intersections, list):
            raise ValueError(f"RESOLVE tile {key} intersections must be a list")
        for hit_index, hit in enumerate(intersections):
            if not isinstance(hit, dict):
                raise ValueError(f"RESOLVE tile {key} intersection {hit_index} must be an object")
            eco_id = _integer(hit.get("ecoId"), "intersection ecoId")
            feature_index = _integer(hit.get("featureIndex"), "intersection featureIndex")
            if not 1 <= eco_id <= 65535 or feature_index < 0:
                raise ValueError(f"RESOLVE tile {key} intersection identity is invalid")
            intersection_area = _finite(hit.get("intersectionAreaM2"), "intersection area")
            fraction = _finite(hit.get("fractionOfTile"), "intersection fraction")
            if intersection_area <= 0 or not 0 < fraction <= 1.000001:
                raise ValueError(f"RESOLVE tile {key} intersection area/fraction is invalid")
            if not math.isclose(intersection_area / area, fraction, rel_tol=1e-6, abs_tol=1e-8):
                raise ValueError(f"RESOLVE tile {key} intersection fraction does not match area")
        result[key] = row
    return result


def build_bundle(worldcover_path: Path, resolve_join_path: Path) -> dict:
    worldcover = _read_json(worldcover_path, "WorldCover summary")
    resolve_join = _read_json(resolve_join_path, "RESOLVE tile join")
    wc_tiles = _validate_worldcover(worldcover)
    resolve_tiles = _validate_resolve_join(resolve_join)
    wc_region, re_region = worldcover.get("region"), resolve_join.get("region")
    if not isinstance(wc_region, dict) or not isinstance(re_region, dict):
        raise ValueError("both inputs must contain region metadata")
    for field in ("id", "crs", "origin", "tileSizeM"):
        if wc_region.get(field) != re_region.get(field):
            raise ValueError(f"WorldCover and RESOLVE region {field} mismatch")
    if set(wc_tiles) != set(resolve_tiles):
        missing_join = sorted(set(wc_tiles) - set(resolve_tiles))
        missing_wc = sorted(set(resolve_tiles) - set(wc_tiles))
        raise ValueError(f"tile sets differ; missing RESOLVE joins={missing_join[:8]}, missing WorldCover={missing_wc[:8]}")

    records = []
    for key in sorted(wc_tiles):
        wc = wc_tiles[key]
        resolve = resolve_tiles[key]
        records.append({
            "tile": {"i": key[0], "j": key[1], "tileSizeM": 500},
            "worldCoverObservation": wc,
            "resolveIntersections": resolve["intersections"],
            "resolveSummedEcoregionFraction": resolve["summedEcoregionFraction"],
            "semantics": {
                "worldCoverScope": "whole game tile",
                "resolveScope": "individual positive-area polygon intersections",
                "ecoregionSpecificLandCover": "not available; tile-wide WorldCover fractions are not apportioned to ecoregions",
                "habitatOrCommunity": "not classified",
            },
        })
    return {
        "schemaVersion": 1,
        "provider": {"id": "earthng-vegetation-tile-evidence-bundle", "version": "1.0.0"},
        "region": wc_region,
        "sources": {
            "worldCoverSummary": {"file": worldcover_path.name, "sha256": _sha256(worldcover_path),
                                  "provider": worldcover["provider"], "source": worldcover["source"]},
            "resolveTileJoin": {"file": resolve_join_path.name, "sha256": _sha256(resolve_join_path),
                                "resolveGeoJSON": resolve_join["sources"]["resolveGeoJSON"]},
        },
        "tileCount": len(records),
        "tiles": records,
        "limitations": [
            "This bundle is an intermediate evidence package, not the schema-v2 runtime habitat dataset.",
            "WorldCover observations describe the whole 500 m tile and are not spatially apportioned to individual ecoregion intersections.",
            "RESOLVE ECO_ID and biome labels are regional constraints, not local plant-community classifications.",
            "No communityKey, habitatKey, landUseKey, confidence score or species palette is assigned.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worldcover-summary", required=True, type=Path)
    parser.add_argument("--resolve-join", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        wc_digest = _sha256(args.worldcover_summary)
        resolve_digest = _sha256(args.resolve_join)
        result = build_bundle(args.worldcover_summary, args.resolve_join)
        if _sha256(args.worldcover_summary) != wc_digest or _sha256(args.resolve_join) != resolve_digest:
            raise ValueError("an input changed while the evidence bundle was being built")
        result["sources"]["worldCoverSummary"]["sha256"] = wc_digest
        result["sources"]["resolveTileJoin"]["sha256"] = resolve_digest
        args.output.parent.mkdir(parents=True, exist_ok=True)
        temporary = args.output.with_name(args.output.name + ".tmp")
        temporary.write_text(json.dumps(result, ensure_ascii=False, sort_keys=True,
                                        separators=(",", ":"), allow_nan=False) + "\n",
                             encoding="utf-8", newline="\n")
        temporary.replace(args.output)
        print(json.dumps({"region": result["region"]["id"], "tileCount": result["tileCount"],
                          "output": str(args.output)}, sort_keys=True))
        return 0
    except (OSError, ValueError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
