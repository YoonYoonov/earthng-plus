#!/usr/bin/env python3
"""Query RESOLVE 2017 terrestrial ecoregions for the Phase 4 audit points.

Uses the public ArcGIS FeatureServer query endpoint. Read-only; no API key is
normally required. Results are geographic context, not a vegetation prescription.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

SERVICE = "https://services.arcgis.com/P3ePLMYs2RVChkJx/ArcGIS/rest/services/Resolve_Ecoregions/FeatureServer/0/query"
FIELDS = "ECO_ID,ECO_NAME,BIOME_NAME,REALM,LICENSE"
TEST_POINTS = (
    ("Sacramento_CA", -121.4944, 38.5816),
    ("Santiago_CL", -70.6483, -33.4569),
    ("Reno_NV", -119.8138, 39.5296),
    ("Las_Vegas_NV", -115.1372, 36.1750),
    ("Seattle_WA", -122.3321, 47.6062),
    ("Vancouver_BC", -123.1193, 49.2497),
    ("Spokane_WA", -117.4291, 47.6597),
    ("Cape_Town_ZA", 18.4232, -33.9258),
    ("Perth_AU", 115.8614, -31.9522),
    ("Riyadh_SA", 46.6753, 24.7136),
    ("Denpasar_ID", 115.2167, -8.6500),
    ("Manaus_BR", -60.0200, -3.1200),
)


def query_point(name: str, lon: float, lat: float, timeout: float = 30.0) -> dict:
    params = {
        "where": "1=1",
        "geometry": json.dumps({"x": lon, "y": lat}, separators=(",", ":")),
        "geometryType": "esriGeometryPoint",
        "inSR": "4326",
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": FIELDS,
        "returnGeometry": "false",
        "f": "json",
    }
    url = SERVICE + "?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, headers={"User-Agent": "EarthNG-Plus-vegetation-audit/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"{name}: RESOLVE service request failed: {exc}") from exc
    if "error" in payload:
        raise RuntimeError(f"{name}: RESOLVE service error: {payload['error']}")
    features = payload.get("features", [])
    attrs = [feature.get("attributes", {}) for feature in features]
    # A point on a shared polygon boundary can legitimately intersect >1 feature.
    return {
        "site": name,
        "longitude": lon,
        "latitude": lat,
        "feature_count": len(attrs),
        "matches": attrs,
        "eco_ids": ";".join(str(a.get("ECO_ID")) for a in attrs if a.get("ECO_ID") is not None),
        "eco_names": " | ".join(str(a.get("ECO_NAME")) for a in attrs if a.get("ECO_NAME")),
        "biomes": " | ".join(str(a.get("BIOME_NAME")) for a in attrs if a.get("BIOME_NAME")),
        "realms": " | ".join(str(a.get("REALM")) for a in attrs if a.get("REALM")),
        "licenses": ";".join(str(a.get("LICENSE")) for a in attrs if a.get("LICENSE")),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=("json", "csv"), default="csv")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--timeout", type=float, default=30.0)
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error("--timeout must be positive")
    rows = []
    for name, lon, lat in TEST_POINTS:
        rows.append(query_point(name, lon, lat, args.timeout))
    if args.format == "json":
        rendered = json.dumps(rows, indent=2, ensure_ascii=False)
    else:
        import io
        stream = io.StringIO()
        fields = ["site", "longitude", "latitude", "feature_count", "eco_ids", "eco_names", "biomes", "realms", "licenses", "matches"]
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
        rendered = stream.getvalue()
    if args.output:
        args.output.write_text(rendered + ("" if rendered.endswith("\n") else "\n"), encoding="utf-8")
    else:
        print(rendered, end="" if rendered.endswith("\n") else "\n")
    unmatched = sum(row["feature_count"] == 0 for row in rows)
    print(f"# points={len(rows)} without_terrestrial_polygon={unmatched}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
