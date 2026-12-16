#!/usr/bin/env python3
"""Query RESOLVE 2017 terrestrial ecoregions for the Phase 4 audit points.

Uses the public ArcGIS FeatureServer query endpoint. Read-only; no API key is
normally required. Results are geographic context, not a vegetation prescription.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

SERVICE = "https://services.arcgis.com/P3ePLMYs2RVChkJx/ArcGIS/rest/services/Resolve_Ecoregions/FeatureServer/0/query"
FIELDS = "ECO_ID,ECO_NAME,BIOME_NAME,REALM,LICENSE"
CSV_FIELDS = ["site", "longitude", "latitude", "feature_count", "eco_ids", "eco_names", "biomes", "realms", "licenses", "matches"]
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
MAX_RETRIES = 5
RETRY_BASE_SECONDS = 65.0


def _retry_delay(headers, attempt: int) -> float:
    """Honor Retry-After when supplied; otherwise use exponential backoff."""
    value = headers.get("Retry-After") if headers is not None else None
    if value:
        try:
            return max(1.0, float(value))
        except ValueError:
            pass
    return RETRY_BASE_SECONDS * (2 ** (attempt - 1))


def query_point(name: str, lon: float, lat: float, timeout: float = 30.0,
                max_retries: int = MAX_RETRIES, sleep=time.sleep) -> dict:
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
    for attempt in range(max_retries + 1):
        headers = None
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                headers = response.headers
                payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and attempt < max_retries:
                delay = _retry_delay(exc.headers, attempt + 1)
                print(f"# {name}: RESOLVE rate limit (HTTP 429); retry {attempt + 1}/{max_retries} in {delay:g}s", file=sys.stderr)
                sleep(delay)
                continue
            raise RuntimeError(f"{name}: RESOLVE HTTP error {exc.code}: {exc.reason}") from exc
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"{name}: RESOLVE service request failed: {exc}") from exc

        error = payload.get("error")
        if error:
            if error.get("code") == 429 and attempt < max_retries:
                delay = _retry_delay(headers, attempt + 1)
                print(f"# {name}: RESOLVE rate limit (ArcGIS 429); retry {attempt + 1}/{max_retries} in {delay:g}s", file=sys.stderr)
                sleep(delay)
                continue
            raise RuntimeError(f"{name}: RESOLVE service error: {error}")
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
    raise RuntimeError(f"{name}: exhausted RESOLVE retry attempts")


def render_rows(rows: list[dict], output_format: str) -> str:
    if output_format == "json":
        return json.dumps(rows, indent=2, ensure_ascii=False) + "\n"
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=CSV_FIELDS)
    writer.writeheader()
    for row in rows:
        item = dict(row)
        item["matches"] = json.dumps(item.get("matches", []), ensure_ascii=False)
        writer.writerow(item)
    return stream.getvalue()


def load_existing(path: Path, output_format: str) -> list[dict]:
    if not path.exists():
        return []
    try:
        if output_format == "json":
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, list):
                raise ValueError("JSON root must be a list")
            return data
        rows = []
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            for item in csv.DictReader(stream):
                item["longitude"] = float(item["longitude"])
                item["latitude"] = float(item["latitude"])
                item["feature_count"] = int(item["feature_count"])
                item["matches"] = json.loads(item.get("matches") or "[]")
                rows.append(item)
        return rows
    except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Cannot resume from {path}: {exc}") from exc


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=("json", "csv"), default="csv")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--max-retries", type=int, default=MAX_RETRIES,
                        help=f"retries after HTTP/ArcGIS 429 (default: {MAX_RETRIES})")
    parser.add_argument("--resume", action="store_true",
                        help="reuse completed sites from an existing output file")
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error("--timeout must be positive")
    if args.max_retries < 0:
        parser.error("--max-retries cannot be negative")

    rows = load_existing(args.output, args.format) if args.resume and args.output else []
    completed = {row["site"] for row in rows}
    if rows:
        print(f"# resuming: {len(completed)} existing site(s) loaded from {args.output}", file=sys.stderr)

    try:
        for name, lon, lat in TEST_POINTS:
            if name in completed:
                continue
            row = query_point(name, lon, lat, args.timeout, args.max_retries)
            rows.append(row)
            completed.add(name)
            # Checkpoint after every successful point so later failures lose no work.
            if args.output:
                args.output.parent.mkdir(parents=True, exist_ok=True)
                args.output.write_text(render_rows(rows, args.format), encoding="utf-8")
            print(f"# completed {len(completed)}/{len(TEST_POINTS)}: {name}", file=sys.stderr)
    except RuntimeError as exc:
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(render_rows(rows, args.format), encoding="utf-8")
            print(f"# checkpoint saved: {args.output} ({len(rows)} completed site(s))", file=sys.stderr)
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    rendered = render_rows(rows, args.format)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    unmatched = sum(row["feature_count"] == 0 for row in rows)
    print(f"# points={len(rows)} without_terrestrial_polygon={unmatched}", file=sys.stderr)
    return 0


if __s not in globals()) {}
