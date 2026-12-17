#!/usr/bin/env python3
"""Benchmark the coarse RESOLVE ecoregion candidate index on a real GeoJSON source.

This is build-time tooling. It measures source JSON load, index construction,
serialized size, tile memberships, and candidate counts at the Phase 4 anchors.
It does not perform exact point-in-polygon checks or modify source geometry.
"""
from __future__ import annotations

import argparse
import gc
import json
import platform
try:
    import resource
except ImportError:  # Windows
    resource = None
import sys
import time
from pathlib import Path

from build_ecoregion_index import build_index, candidates_at, write_index

ANCHORS = (
    ("Sacramento", -121.4944, 38.5816, 385),
    ("Santiago", -70.6483, -33.4569, 596),
    ("Reno", -119.8138, 39.5296, 430),
    ("Las Vegas", -115.1372, 36.1750, 433),
    ("Seattle", -122.3321, 47.6062, 364),
    ("Vancouver", -123.1193, 49.2497, 364),
    ("Spokane", -117.4291, 47.6597, 361),
    ("Cape Town", 18.4232, -33.9258, 90),
    ("Perth", 115.8614, -31.9522, 206),
    ("Riyadh", 46.6753, 24.7136, 809),
    ("Denpasar", 115.2167, -8.6500, 230),
    ("Manaus", -60.0200, -3.1200, 473),
)


def peak_rss_bytes() -> int | None:
    if resource is None:
        return None
    try:
        value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    except (AttributeError, OSError):
        return None
    # Linux reports KiB; macOS reports bytes.
    return int(value if platform.system() == "Darwin" else value * 1024)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--tile-sizes", default="1,2,5,10",
                        help="comma-separated tile widths in degrees")
    args = parser.parse_args()
    sizes = [float(item) for item in args.tile_sizes.split(",")]
    args.output_dir.mkdir(parents=True, exist_ok=True)

    started = time.perf_counter()
    with args.source.open(encoding="utf-8") as stream:
        collection = json.load(stream)
    load_seconds = time.perf_counter() - started
    print(json.dumps({
        "event": "source_loaded",
        "source_bytes": args.source.stat().st_size,
        "feature_count": len(collection.get("features", [])),
        "load_seconds": round(load_seconds, 3),
        "peak_rss_bytes": peak_rss_bytes(),
    }), flush=True)

    for size in sizes:
        started = time.perf_counter()
        index = build_index(collection, tile_degrees=size)
        build_seconds = time.perf_counter() - started

        output = args.output_dir / f"ecoregion_index_{size:g}deg.json"
        started = time.perf_counter()
        digest = write_index(index, output)
        write_seconds = time.perf_counter() - started

        feature_eco = {row["i"]: row["eco"] for row in index["features"]}
        anchor_results = []
        missing = []
        for name, longitude, latitude, expected_eco in ANCHORS:
            candidates = candidates_at(index, longitude, latitude)
            present = any(feature_eco[item] == expected_eco for item in candidates)
            if not present:
                missing.append(name)
            anchor_results.append({
                "site": name,
                "candidate_count": len(candidates),
                "expected_eco_id": expected_eco,
                "expected_eco_is_candidate": present,
            })

        result = {
            "tile_degrees": size,
            "build_seconds": round(build_seconds, 3),
            "write_seconds": round(write_seconds, 3),
            "output_bytes": output.stat().st_size,
            "sha256": digest,
            **index["stats"],
            "anchor_results": anchor_results,
            "missing_expected_anchors": missing,
            "peak_rss_bytes": peak_rss_bytes(),
        }
        print(json.dumps(result, separators=(",", ":")), flush=True)
        if missing:
            print(f"ERROR: expected ECO_ID absent from candidates: {missing}",
                  file=sys.stderr)
            return 2
        del index
        gc.collect()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
