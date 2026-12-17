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


## Targeted repair diagnostics for invalid anchor features

A second, streaming read of the preserved source decoded only the five distinct invalid features intersecting the six invalid anchor hits (Seattle and Vancouver share one feature). GEOS `make_valid` produced valid MultiPolygons for all five; no non-polygon remnants were present in these five outputs.

| ECO_ID | Ecoregion | Invalidity | Polygon components after repair | Source vertices | Repaired vertices | Planar area delta (degrees²) |
|---:|---|---|---:|---:|---:|---:|
| 230 | Eastern Java-Bali rain forests | Nested shells | 25 | 2,380 | 2,380 | -2.113912 |
| 473 | Japurá-Solimões-Negro moist forests | Ring self-intersection | 4 | 3,752 | 3,753 | -6.076943 |
| 364 | Puget lowland forests | Nested shells | 76 | 73,574 | 73,574 | -0.003775 |
| 90 | Renosterveld shrubland | Ring self-intersection | 492 | 206,354 | 206,357 | -0.268572 |
| 809 | Arabian desert | Ring self-intersection | 173 | 96,351 | 96,366 | -5.761787 |

The reported area is Shapely's planar area in longitude/latitude coordinate units (degrees²), **not** geodesic surface area. It is a diagnostic comparison only. The changes are not uniformly negligible: the Java-Bali, Amazon and Arabian features show substantial planar-area reductions, while the Puget feature changes very little. Therefore, a blanket assumption that `make_valid` is a harmless cleanup is rejected. This targeted sample does not establish the behavior of all 281 invalid features.

**Policy gate:** do not silently repair source geometries during runtime or overwrite the source artifact. Before producing any runtime geometry, audit all invalid features for output geometry types, polygon component counts, area deltas, vertex changes and validity. Keep non-polygon remnants and discarded components explicitly accounted for. A normalized derivative must carry the source SHA256, GEOS/Shapely version, deterministic build parameters and per-feature diagnostics. Features whose repair materially changes coverage need an explicit accept/reject policy; unresolved features must fail closed rather than receive guessed ecoregions.


## Full invalid-geometry repair audit — terrestrial features

A streaming feature-by-feature pass was performed against the preserved source. It did not load the 555 MB FeatureCollection into one Python object and did not write or modify the source GeoJSON. The source audit reports 281 invalid features total: 211 nested-shell cases and 70 ring self-intersections. One of these is the non-terrestrial **Rock and Ice** sentinel (feature index 205, ECO_ID 0); it is deliberately not treated as a vegetation ecoregion and its expensive repair was not completed. The results below cover all **280 terrestrial ecoregion features** (211 nested shells and 69 ring self-intersections).

| Metric | Result for 280 terrestrial invalid features |
|---|---:|
| Valid after GEOS `make_valid` | 280 / 280 |
| Output type | 275 MultiPolygon; 5 Polygon |
| Polygon components after repair | 47,474 total |
| Maximum components in one feature | 5,311 (ECO_ID 127, Northwest Antarctic Peninsula tundra) |
| Features with more than 100 components | 61 |
| Features with more than 1,000 components | 11 |
| Non-polygon remnants | 0 |
| Source vertices / repaired vertices | 10,714,089 / 10,715,446 |
| Net vertex change | +1,357 |
| Features with planar area delta below -1 degree² | 79 |
| Features with planar area delta below -10 degree² | 12 |
| Largest planar area reduction | -110.219970 degree² (ECO_ID 714, Northeast Siberian taiga) |

All 280 terrestrial outputs were valid polygonal geometries. However, that does **not** make them semantically safe replacements for the source: 79 features lost more than 1 degree² of planar lon/lat area and 12 lost more than 10 degree². The median per-feature area delta was -0.301465 degree². These are planar coordinate-space diagnostics, not geodesic surface-area measurements. Component explosion is also material: the largest repaired feature has 5,311 polygon components, and 11 features exceed 1,000 components.

The Rock and Ice sentinel (feature index 205) remains an explicit unresolved source-topology exception. It is not a terrestrial ecoregion and must be excluded from vegetation classification/index results by ECO_ID/type policy, rather than repaired and treated as a vegetation region. Its source geometry remains preserved.

**Decision:** GEOS `make_valid` is suitable as a diagnostic operation but is not approved as a blanket production normalization policy. Runtime must not repair polygons. Before a derived geometry artifact can be accepted, the build must preserve per-feature provenance and diagnostics, exclude the Rock and Ice sentinel from vegetation assignment, and define an explicit acceptance policy for large coverage changes and high component counts. A compact exact-query codec must also demonstrate that these multipart geometries can be represented and queried within the runtime memory/latency budget.
