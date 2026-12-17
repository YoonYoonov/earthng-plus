# Phase 7 — offline ecoregion index representation study

Date: 2026-12-17  
Status: design study; representation decision intentionally deferred until source audit artifact is inspected.

## Inputs and constraints

The authoritative input is the unmodified RESOLVE 2017 GeoJSON source and its metadata manifest. The current source extraction contains 847 features (846 terrestrial ecoregions plus the Rock and Ice sentinel), approximately 15.15 million vertices and about 555 MB of GeoJSON. The source audit reported 281 invalid geometries. These figures describe the raw source, not a proposed runtime payload.

The runtime must:
- work fully offline;
- avoid parsing source GeoJSON or repairing polygons at game startup;
- return an explicit ECO_ID or an unresolved/boundary-ambiguous result;
- preserve source attribution and version metadata;
- avoid false certainty at boundaries;
- fit a measured memory and startup budget;
- support deterministic rebuilds from the preserved source.

## Candidate A — tiled raster lookup

Build a global or land-focused raster with integer ECO_ID cells, then package it in independently loadable tiles.

Advantages:
- constant-time cell lookup after tile load;
- predictable and compact representation at suitable resolution;
- no runtime polygon parsing or point-in-polygon work;
- naturally bounded memory if tiles are loaded on demand.

Risks:
- boundary displacement is resolution-dependent;
- global high-resolution grids can become large;
- a single cell can hide narrow coastal/island features;
- tile seams and antimeridian wrapping need explicit tests;
- resampling categorical IDs must use nearest-neighbor semantics only;
- cells close to boundaries need an uncertainty representation, not a silently forced ID.

Potential mitigation:
- store categorical IDs in the narrowest safe integer encoding;
- use a separate boundary/uncertainty mask;
- retain source geometry for build-time validation only;
- use hierarchical resolution only if measurements show a clear size/performance benefit.

## Candidate B — simplified vector polygons with spatial index

Build a compact vector dataset using topology-aware simplification and a packed spatial index (for example, an STR/R-tree or a fixed-grid candidate table).

Advantages:
- boundary fidelity can be higher than a coarse raster;
- only candidate polygons need exact point-in-polygon testing;
- natural representation of irregular coastlines and islands.

Risks:
- topology-preserving simplification across independently processed features can still create gaps/overlaps;
- runtime geometry parsing and memory can be significant;
- a poor spatial index can return too many candidates;
- exact polygon tests cost more than an integer raster cell lookup;
- invalid source geometry requires a documented build-time policy.

Potential mitigation:
- repair only in a separate derived build product, never in the preserved source;
- validate shared boundaries, holes, multipolygons, antimeridian geometry and anchor points;
- use packed binary coordinates rather than JSON;
- store feature attributes once and reference them by compact integer ID;
- enforce candidate-count and memory limits.

## Candidate C — hybrid coarse raster plus local vector refinement

Use a compact raster for ordinary interior lookups and a boundary-focused vector representation only near uncertain cells.

Advantages:
- fast common-case lookup;
- high boundary fidelity where it matters;
- memory can be focused on boundary corridors rather than all polygon vertices.

Risks:
- more complicated build and runtime logic;
- boundary mask correctness becomes critical;
- two representations must agree everywhere;
- cache and seam bugs are harder to diagnose.

This is a candidate, not the assumed winner.

## Required source audit before choosing

Inspect the preserved audit report for:
- all 281 invalidity reasons and their spatial distribution;
- all 12 expected anchor matches;
- ambiguous and unmatched anchor points;
- geometry envelopes crossing the antimeridian;
- feature and vertex-count distribution, including the largest geometries;
- island and narrow-feature behavior around test points.

Do not infer that every invalid polygon can be safely repaired by one generic operation. Any repair is a derived-data transformation that must be recorded and validated.

## Benchmark matrix

Every candidate must be built from the same source checksum and report:

| Dimension | Required measurement |
|---|---|
| Build | Wall time and peak memory |
| Package | Raw and compressed bytes |
| Runtime memory | Decoded resident bytes, cold and warm |
| Lookup | Cold/warm median, p95 and worst case |
| Candidate work | Candidate polygons or raster reads per query |
| Accuracy | All 12 anchors, boundary displacement, ambiguity |
| Robustness | Antimeridian, islands, holes, coastlines, ocean |
| Determinism | Repeated-build checksum |
| Offline | Runtime lookup with network disabled |

Use representative query sets: dense continental interiors, sparse high latitudes, archipelagos, coastlines, shared borders, ocean, and random global coordinates. Measure under the LuaJIT version used by BeamNG, not only in Python.

## Decision rule

Do not choose based on theoretical lookup complexity alone. Select the smallest representation that:
1. passes anchor and topology/boundary validation;
2. returns unresolved rather than inventing certainty where source coverage is ambiguous;
3. meets the Phase 7 performance contract;
4. has bounded startup and resident memory;
5. is deterministic and fully offline.

If no candidate passes, keep the provider isolated and default-off. The current generator remains authoritative.
