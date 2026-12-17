# Phase 7 — RESOLVE source audit and coarse index benchmark

Date: 2026-12-17

## Source artifact

Audited the preserved artifact from RESOLVE source workflow run `49967388843`.

- 847 features (846 terrestrial ecoregions plus the Rock and Ice sentinel).
- 15,149,590 vertices.
- Original GeoJSON: 555,137,604 bytes.
- CRS: EPSG:4326.
- Source SHA256: `05911d6b9108354c5a25a8153bbacd77a3d852b16597148ebc5ba6580e62bbc3`.
- License and attribution are recorded in the source metadata manifest (CC BY 4.0).
- The original source geometry was not modified.

## Geometry diagnostics and anchor validation

Shapely reports 281 invalid source geometries:

| Validity reason | Features |
|---|---:|
| Nested shells | 211 |
| Ring self-intersection | 70 |
| Empty geometries | 0 |

These are source topology findings, not downloader failures. The audit uses `make_valid` in memory only for invalid candidate polygons needed by the 12 anchor queries; it does not rewrite or repair the GeoJSON.

All 12 Phase 4 anchors matched exactly one expected ECO_ID. No anchor was unmatched or ambiguous. Six matched features are marked invalid in the original source geometry (Seattle, Vancouver, Cape Town, Riyadh, Denpasar and Manaus); their expected ECO_ID was still recovered by the audit's in-memory validity handling.

## Coarse candidate-index benchmark

The committed builder was exercised against the exact 555,137,604-byte source. Environment: Linux, Python 3, Shapely 2.1.2. The source JSON was loaded once per benchmark process; each tile size was then built from that same parsed collection.

| Tile width | Index JSON | Tile memberships | Tiles | Candidates across 12 anchors |
|---:|---:|---:|---:|---:|
| 1° | 715,052 B | 81,882 | 29,858 | 10–15 |
| 2° | 234,059 B | 24,205 | 7,918 | 11–16 |
| 5° | 96,041 B | 6,110 | 1,481 | 13–22 |
| 10° | 73,103 B | 2,813 | 458 | 14–28 |

Measured index construction times were 12.885 s (1°), 10.357 s (2°), 12.374 s (5°), and 12.574 s (10°). Serialized writes took 0.003–0.011 s. All four indexes retained the expected ECO_ID as a candidate at all 12 anchors. No false-negative anchor candidate was observed.

The source JSON load took 5.164 s in the combined run and 5.6–5.75 s in isolated runs. Peak process RSS was approximately 3,158,556 KiB (about 3.0 GiB). This is build-time Python/GEOS peak memory, not the serialized index size and not a runtime memory measurement. It is a significant tooling constraint: do not ask the user to build this locally on a memory-constrained machine. A streaming or CI-side build should be evaluated before distributing the dataset.

## Preliminary decision

Use **1° tiles as the leading candidate** for the next exact-geometry/index prototype: the serialized candidate index is still under 0.7 MiB and the anchor candidate lists are the smallest observed. Keep 2° as the lower-membership-map alternative (about 0.23 MiB). This is not a final runtime format decision.

Important limitations:

- This index only narrows candidate features. It does not answer point-in-polygon.
- Candidate-count checks at the 12 anchors are not a global accuracy proof.
- The current benchmark does not measure LuaJIT decode cost, runtime lookup latency, or in-game memory.
- Eight broad/global candidates are included conservatively in every lookup.
- The 281 invalid geometries need a policy for exact runtime evaluation. Source geometry must remain preserved; any normalized geometry representation must be a separate, reproducible derived artifact with provenance.

## Next engineering step

Prototype a separate build-time geometry preparation path that preserves the source and produces a compact, versioned exact-query representation. Compare a streaming/CI build with the current in-memory Python path. Then test exact point-in-polygon results at the 12 anchors and additional boundary/antimeridian/island cases before any runtime provider is connected.
