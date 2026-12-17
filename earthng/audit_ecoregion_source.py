#!/usr/bin/env python3
"""Audit the downloaded RESOLVE source against the 12 Phase 4 anchor points.

Invalid source polygons are repaired in memory with GEOS make_valid only for
point-in-polygon diagnostics. The original GeoJSON is never modified.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path

from shapely import make_valid
from shapely.geometry import Point, shape
from shapely.validation import explain_validity
from shapely.strtree import STRtree

TEST_POINTS = (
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


def audit(source: Path) -> dict:
    collection = json.loads(source.read_text(encoding="utf-8"))
    features = collection["features"]
    geometries = []
    invalid_reasons = Counter()
    invalid_features = []

    for index, feature in enumerate(features):
        geom = shape(feature["geometry"])
        geometries.append(geom)
        if not geom.is_valid:
            reason = explain_validity(geom)
            invalid_reasons[reason.split("[", 1)[0]] += 1
            invalid_features.append({
                "feature_index": index,
                "object_id": feature.get("id"),
                "eco_id": feature["properties"].get("ECO_ID"),
                "eco_name": feature["properties"].get("ECO_NAME"),
                "reason": reason,
            })
    # Index the original source geometries. Repair only a candidate geometry
    # when one of the 12 points actually intersects its envelope.
    tree = STRtree(geometries)
    point_results = []
    for name, lon, lat, expected in TEST_POINTS:
        point = Point(lon, lat)
        candidate_indices = tree.query(point)
        matches = []
        for raw_index in candidate_indices:
            index = int(raw_index)
            geom = geometries[index]
            source_valid = geom.is_valid
            if not source_valid:
                geom = make_valid(geom)
            if geom.covers(point):
                props = features[index]["properties"]
                matches.append({
                    "eco_id": int(float(props["ECO_ID"])),
                    "eco_name": props["ECO_NAME"],
                    "feature_index": index,
                    "source_geometry_valid": source_valid,
                })
        matched_ids = sorted({item["eco_id"] for item in matches})
        point_results.append({
            "site": name,
            "longitude": lon,
            "latitude": lat,
            "expected_eco_id": expected,
            "matched_eco_ids": matched_ids,
            "match_count": len(matches),
            "expected_match": expected in matched_ids,
            "ambiguous": len(matched_ids) > 1,
            "matches": matches,
        })

    return {
        "source_file": source.name,
        "feature_count": len(features),
        "invalid_geometry_count": len(invalid_features),
        "invalid_reason_counts": dict(invalid_reasons.most_common()),
        "invalid_features": invalid_features,
        "anchor_count": len(point_results),
        "anchor_expected_matches": sum(row["expected_match"] for row in point_results),
        "anchor_unmatched": [row["site"] for row in point_results if not row["expected_match"]],
        "anchor_ambiguous": [row["site"] for row in point_results if row["ambiguous"]],
        "anchors": point_results,
        "repair_policy": "GEOS make_valid is applied only to invalid candidate polygons intersecting anchor-point envelopes; source GeoJSON is unchanged",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = audit(args.source)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Invalid geometries: {report['invalid_geometry_count']}/{report['feature_count']}")
    print(f"Invalidity reasons: {json.dumps(report['invalid_reason_counts'], ensure_ascii=False, sort_keys=True)}")
    print(f"Anchor expected ECO_ID matches: {report['anchor_expected_matches']}/{report['anchor_count']}")
    print(f"Unmatched anchors: {report['anchor_unmatched']}")
    print(f"Ambiguous anchors: {report['anchor_ambiguous']}")
    print(f"Report: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
